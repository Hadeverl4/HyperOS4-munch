// munch-bootctl: AIDL boot control HAL (android.hardware.boot.IBootControl/default, frozen V1) for the
// Redmi K40S / POCO F4 (munch) port: Android 17 system on an Android 11-era (VNDK 30) vendor that only ships
// the QTI HIDL boot HAL 1.1. Android 17 clients (vold, update_verifier, update_engine) no longer accept HIDL
// 1.1, so slot a is never marked successful and every boot uses one ABL retry.
//
// Every call is forwarded to the vendor's own QTI GPT library /vendor/lib64/libboot_control_qti.so with the
// same functions and the same return conventions as android.hardware.boot@1.0-impl-1.1-qti.so (checked by
// disassembly, 2026-12-08): bool bootcontrol_init(); int mark_boot_successful() (0 = ok, -errno);
// int is_slot_bootable/is_slot_marked_successful(unsigned) (<0 invalid, 0 no, >0 yes); const char*
// get_suffix(unsigned); bool set_snapshot_merge_status(MergeStatus); MergeStatus get_snapshot_merge_status().
// So the ABL sees exactly the GPT attribute bits the stock HAL would write.
//
// Port safety guard: making another slot active and marking the CURRENT slot unbootable are refused (slot b
// of this port holds no bootable system; an OTA switch would leave the phone in fastboot).
//
// Binder: hand-written NDK server (no AIDL compiler). All libbinder_ndk functions are resolved with dlsym, so
// the binary only needs libc/libdl/libm/liblog and the CLI modes also run in TWRP.
// Modes: "service" (default): register and serve.  "status": print slot state.  "mark-successful": mark the
// current slot successful (CLI, for recovery use).
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/binder_status.h>
#include <android/log.h>
#include <dlfcn.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include <mutex>

namespace {

constexpr const char* kTag = "munch-bootctl";
constexpr const char* kDescriptor = "android.hardware.boot.IBootControl";
constexpr const char* kInstance = "android.hardware.boot.IBootControl/default";
constexpr const char* kInterfaceHash = "2400346954240a5de495a1debc81429dd012d7b7";  // aidl_api/.../1/.hash
constexpr int32_t kInterfaceVersion = 1;
constexpr int32_t kInvalidSlot = -1;    // IBootControl.INVALID_SLOT
constexpr int32_t kCommandFailed = -2;  // IBootControl.COMMAND_FAILED

// Transaction codes: FIRST_CALL_TRANSACTION + declaration index in the frozen V1 IBootControl.aidl.
enum : transaction_code_t {
    kGetActiveBootSlot = FIRST_CALL_TRANSACTION + 0,
    kGetCurrentSlot = FIRST_CALL_TRANSACTION + 1,
    kGetNumberSlots = FIRST_CALL_TRANSACTION + 2,
    kGetSnapshotMergeStatus = FIRST_CALL_TRANSACTION + 3,
    kGetSuffix = FIRST_CALL_TRANSACTION + 4,
    kIsSlotBootable = FIRST_CALL_TRANSACTION + 5,
    kIsSlotMarkedSuccessful = FIRST_CALL_TRANSACTION + 6,
    kMarkBootSuccessful = FIRST_CALL_TRANSACTION + 7,
    kSetActiveBootSlot = FIRST_CALL_TRANSACTION + 8,
    kSetSlotAsUnbootable = FIRST_CALL_TRANSACTION + 9,
    kSetSnapshotMergeStatus = FIRST_CALL_TRANSACTION + 10,
    kGetInterfaceHash = FIRST_CALL_TRANSACTION + 16777213,     // 0x00fffffe
    kGetInterfaceVersion = FIRST_CALL_TRANSACTION + 16777214,  // 0x00ffffff
};

bool g_cli = false;
std::mutex g_mu;

void Log(int prio, const char* fmt, ...) __attribute__((format(printf, 2, 3)));
void Log(int prio, const char* fmt, ...) {
    char buf[512];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    __android_log_write(prio, kTag, buf);
    if (g_cli) fprintf(stderr, "%s\n", buf);
}

// ---- vendor QTI library -------------------------------------------------------------------------------
struct Qti {
    bool (*init)() = nullptr;
    unsigned (*number_slots)() = nullptr;
    unsigned (*current_slot)() = nullptr;
    int (*mark_successful)() = nullptr;
    int (*set_active)(unsigned) = nullptr;
    int (*set_unbootable)(unsigned) = nullptr;
    int (*is_bootable)(unsigned) = nullptr;
    const char* (*suffix)(unsigned) = nullptr;
    int (*is_successful)(unsigned) = nullptr;
    int (*get_merge)() = nullptr;      // returns V1_1::MergeStatus (int32 enum)
    bool (*set_merge)(int) = nullptr;  // takes V1_1::MergeStatus (int32 enum)
    bool ok = false;
} q;

template <typename T>
bool Sym(void* h, T* out, const char* name) {
    *out = reinterpret_cast<T>(dlsym(h, name));
    if (!*out) Log(ANDROID_LOG_ERROR, "libboot_control_qti.so: missing %s", name);
    return *out != nullptr;
}

bool LoadQti() {
    void* h = dlopen("libboot_control_qti.so", RTLD_NOW);
    if (!h) {
        Log(ANDROID_LOG_ERROR, "dlopen libboot_control_qti.so failed: %s", dlerror());
        return false;
    }
    bool all = Sym(h, &q.init, "_Z16bootcontrol_initv") &&
               Sym(h, &q.number_slots, "_Z16get_number_slotsv") &&
               Sym(h, &q.current_slot, "_Z16get_current_slotv") &&
               Sym(h, &q.mark_successful, "_Z20mark_boot_successfulv") &&
               Sym(h, &q.set_active, "_Z20set_active_boot_slotj") &&
               Sym(h, &q.set_unbootable, "_Z22set_slot_as_unbootablej") &&
               Sym(h, &q.is_bootable, "_Z16is_slot_bootablej") &&
               Sym(h, &q.suffix, "_Z10get_suffixj") &&
               Sym(h, &q.is_successful, "_Z25is_slot_marked_successfulj") &&
               Sym(h, &q.get_merge, "_Z25get_snapshot_merge_statusv") &&
               Sym(h, &q.set_merge, "_Z25set_snapshot_merge_statusN7android8hardware4boot4V1_111MergeStatusE");
    if (!all) return false;
    if (!q.init()) {
        Log(ANDROID_LOG_ERROR, "bootcontrol_init() failed");
        return false;
    }
    q.ok = true;
    return true;
}

// The QTI library counts every partition whose name starts with "boot" (boot, boot_a, boot_b on munch), so
// get_number_slots() returns 3 and slot 2 has no suffix (v1 TWRP test, CP-0787). Report only the leading slots
// that have a suffix.
unsigned NumSlots() {
    const unsigned raw = q.number_slots();
    unsigned n = 0;
    while (n < raw && q.suffix(n) != nullptr) ++n;
    return n;
}

bool ValidSlot(int32_t slot) {
    return slot >= 0 && static_cast<unsigned>(slot) < NumSlots();
}

// ---- libbinder_ndk (resolved at run time) -------------------------------------------------------------
struct Ndk {
    decltype(&AIBinder_Class_define) classDefine = nullptr;
    decltype(&AIBinder_new) binderNew = nullptr;
    decltype(&AIBinder_getCallingPid) callingPid = nullptr;
    decltype(&AParcel_readInt32) readInt32 = nullptr;
    decltype(&AParcel_writeInt32) writeInt32 = nullptr;
    decltype(&AParcel_writeBool) writeBool = nullptr;
    decltype(&AParcel_writeString) writeString = nullptr;
    decltype(&AParcel_writeStatusHeader) writeStatusHeader = nullptr;
    decltype(&AStatus_newOk) statusOk = nullptr;
    decltype(&AStatus_fromServiceSpecificErrorWithMessage) statusError = nullptr;
    decltype(&AStatus_delete) statusDelete = nullptr;
    // LL-NDK (not in the public NDK headers)
    void (*markVintf)(AIBinder*) = nullptr;
    int32_t (*addService)(AIBinder*, const char*) = nullptr;  // returns binder_exception_t
    bool (*setMaxThreads)(uint32_t) = nullptr;
    void (*joinThreadPool)() = nullptr;
} b;

template <typename T>
bool NdkSym(void* h, T* out, const char* name) {
    *out = reinterpret_cast<T>(dlsym(h, name));
    if (!*out) Log(ANDROID_LOG_ERROR, "libbinder_ndk.so: missing %s", name);
    return *out != nullptr;
}

bool LoadNdk() {
    void* h = dlopen("libbinder_ndk.so", RTLD_NOW);
    if (!h) {
        Log(ANDROID_LOG_ERROR, "dlopen libbinder_ndk.so failed: %s", dlerror());
        return false;
    }
    return NdkSym(h, &b.classDefine, "AIBinder_Class_define") && NdkSym(h, &b.binderNew, "AIBinder_new") &&
           NdkSym(h, &b.callingPid, "AIBinder_getCallingPid") && NdkSym(h, &b.readInt32, "AParcel_readInt32") &&
           NdkSym(h, &b.writeInt32, "AParcel_writeInt32") && NdkSym(h, &b.writeBool, "AParcel_writeBool") &&
           NdkSym(h, &b.writeString, "AParcel_writeString") &&
           NdkSym(h, &b.writeStatusHeader, "AParcel_writeStatusHeader") &&
           NdkSym(h, &b.statusOk, "AStatus_newOk") &&
           NdkSym(h, &b.statusError, "AStatus_fromServiceSpecificErrorWithMessage") &&
           NdkSym(h, &b.statusDelete, "AStatus_delete") &&
           NdkSym(h, &b.markVintf, "AIBinder_markVintfStability") &&
           NdkSym(h, &b.addService, "AServiceManager_addService") &&
           NdkSym(h, &b.setMaxThreads, "ABinderProcess_setThreadPoolMaxThreadCount") &&
           NdkSym(h, &b.joinThreadPool, "ABinderProcess_joinThreadPool");
}

binder_status_t ReplyOk(AParcel* out) {
    AStatus* s = b.statusOk();
    binder_status_t r = b.writeStatusHeader(out, s);
    b.statusDelete(s);
    return r;
}

binder_status_t ReplyError(AParcel* out, int32_t code, const char* msg) {
    AStatus* s = b.statusError(code, msg);
    binder_status_t r = b.writeStatusHeader(out, s);
    b.statusDelete(s);
    return r;
}

binder_status_t ReplyInt(AParcel* out, int32_t v) {
    binder_status_t r = ReplyOk(out);
    return r != STATUS_OK ? r : b.writeInt32(out, v);
}

binder_status_t ReplyBool(AParcel* out, bool v) {
    binder_status_t r = ReplyOk(out);
    return r != STATUS_OK ? r : b.writeBool(out, v);
}

binder_status_t ReplyString(AParcel* out, const char* v) {
    binder_status_t r = ReplyOk(out);
    return r != STATUS_OK ? r : b.writeString(out, v, static_cast<int32_t>(strlen(v)));
}

binder_status_t OnTransact(AIBinder*, transaction_code_t code, const AParcel* in, AParcel* out) {
    std::lock_guard<std::mutex> lock(g_mu);
    if (code == kGetInterfaceVersion) return ReplyInt(out, kInterfaceVersion);
    if (code == kGetInterfaceHash) return ReplyString(out, kInterfaceHash);
    if (code < kGetActiveBootSlot || code > kSetSnapshotMergeStatus) return STATUS_UNKNOWN_TRANSACTION;

    int32_t arg = 0;
    if (code == kGetSuffix || code == kIsSlotBootable || code == kIsSlotMarkedSuccessful ||
        code == kSetActiveBootSlot || code == kSetSlotAsUnbootable || code == kSetSnapshotMergeStatus) {
        binder_status_t r = b.readInt32(in, &arg);
        if (r != STATUS_OK) return r;
    }
    if (!q.ok) return ReplyError(out, kCommandFailed, "libboot_control_qti not available");

    const unsigned cur = q.current_slot();
    switch (code) {
        case kGetActiveBootSlot:  // slot switching is refused below, so the active slot is the current one
        case kGetCurrentSlot:
            if (!ValidSlot(static_cast<int32_t>(cur))) return ReplyError(out, kCommandFailed, "bad current slot");
            return ReplyInt(out, static_cast<int32_t>(cur));
        case kGetNumberSlots:
            return ReplyInt(out, static_cast<int32_t>(NumSlots()));
        case kGetSnapshotMergeStatus:
            return ReplyInt(out, q.get_merge());
        case kGetSuffix: {
            if (!ValidSlot(arg)) return ReplyError(out, kInvalidSlot, "invalid slot");
            const char* s = q.suffix(static_cast<unsigned>(arg));
            return ReplyString(out, s ? s : "");
        }
        case kIsSlotBootable:
        case kIsSlotMarkedSuccessful: {
            if (!ValidSlot(arg)) return ReplyError(out, kInvalidSlot, "invalid slot");
            int v = code == kIsSlotBootable ? q.is_bootable(static_cast<unsigned>(arg))
                                            : q.is_successful(static_cast<unsigned>(arg));
            if (v < 0) return ReplyError(out, kInvalidSlot, "invalid slot");
            return ReplyBool(out, v > 0);
        }
        case kMarkBootSuccessful: {
            int rc = q.mark_successful();
            Log(rc == 0 ? ANDROID_LOG_INFO : ANDROID_LOG_ERROR, "markBootSuccessful (slot %u) from pid %d: %d",
                cur, b.callingPid(), rc);
            return rc == 0 ? ReplyOk(out) : ReplyError(out, kCommandFailed, strerror(-rc));
        }
        case kSetActiveBootSlot:
            if (!ValidSlot(arg)) return ReplyError(out, kInvalidSlot, "invalid slot");
            if (static_cast<unsigned>(arg) != cur) {
                Log(ANDROID_LOG_WARN, "REFUSED setActiveBootSlot(%d) from pid %d (current %u, port guard)", arg,
                    b.callingPid(), cur);
                return ReplyError(out, kCommandFailed, "switching slots is disabled on this port");
            }
            Log(ANDROID_LOG_INFO, "setActiveBootSlot(%d) = current slot, no-op", arg);
            return ReplyOk(out);
        case kSetSlotAsUnbootable: {
            if (!ValidSlot(arg)) return ReplyError(out, kInvalidSlot, "invalid slot");
            if (static_cast<unsigned>(arg) == cur) {
                Log(ANDROID_LOG_WARN, "REFUSED setSlotAsUnbootable(current %d) from pid %d (port guard)", arg,
                    b.callingPid());
                return ReplyError(out, kCommandFailed, "refusing to mark the running slot unbootable");
            }
            int rc = q.set_unbootable(static_cast<unsigned>(arg));
            Log(ANDROID_LOG_INFO, "setSlotAsUnbootable(%d) from pid %d: %d", arg, b.callingPid(), rc);
            return rc == 0 ? ReplyOk(out) : ReplyError(out, kCommandFailed, strerror(-rc));
        }
        case kSetSnapshotMergeStatus: {
            if (arg < 0 || arg > 4) return ReplyError(out, kCommandFailed, "invalid MergeStatus");
            bool okm = q.set_merge(arg);
            Log(ANDROID_LOG_INFO, "setSnapshotMergeStatus(%d) from pid %d: %d", arg, b.callingPid(), okm);
            return okm ? ReplyOk(out) : ReplyError(out, kCommandFailed, "set_snapshot_merge_status failed");
        }
    }
    return STATUS_UNKNOWN_TRANSACTION;
}

void* OnCreate(void* args) { return args; }
void OnDestroy(void*) {}

int RunService() {
    if (LoadQti()) {
        Log(ANDROID_LOG_INFO, "libboot_control_qti ready: %u slots (qti raw %u), current %u", NumSlots(),
            q.number_slots(), q.current_slot());
    }
    // Register even when the QTI library failed: the HAL is declared in VINTF, so clients block in
    // waitForService until it exists. A registered HAL that returns COMMAND_FAILED never hangs boot.
    if (!LoadNdk()) return 1;
    b.setMaxThreads(0);
    AIBinder_Class* cls = b.classDefine(kDescriptor, OnCreate, OnDestroy, OnTransact);
    if (!cls) {
        Log(ANDROID_LOG_ERROR, "AIBinder_Class_define failed");
        return 1;
    }
    AIBinder* binder = b.binderNew(cls, nullptr);
    if (!binder) {
        Log(ANDROID_LOG_ERROR, "AIBinder_new failed");
        return 1;
    }
    b.markVintf(binder);
    int32_t ex = b.addService(binder, kInstance);
    if (ex != 0) {
        Log(ANDROID_LOG_ERROR, "AServiceManager_addService(%s) failed: exception %d", kInstance, ex);
        return 1;
    }
    Log(ANDROID_LOG_INFO, "registered %s (V%d, qti %s)", kInstance, kInterfaceVersion, q.ok ? "ok" : "FAILED");
    b.joinThreadPool();
    Log(ANDROID_LOG_ERROR, "thread pool exited");
    return 1;
}

int PrintStatus() {
    unsigned n = NumSlots(), cur = q.current_slot();
    printf("slots %u (qti raw %u) current %u (%s)\n", n, q.number_slots(), cur, cur < n ? q.suffix(cur) : "?");
    for (unsigned s = 0; s < n; ++s) {
        const char* sfx = q.suffix(s);
        printf("slot %u suffix %s bootable %d successful %d\n", s, sfx ? sfx : "?", q.is_bootable(s),
               q.is_successful(s));
    }
    printf("snapshot-merge-status %d\n", q.get_merge());
    return 0;
}

}  // namespace

int main(int argc, char** argv) {
    const char* mode = argc > 1 ? argv[1] : "service";
    if (!strcmp(mode, "service")) return RunService();
    g_cli = true;
    if (strcmp(mode, "status") != 0 && strcmp(mode, "mark-successful") != 0) {
        fprintf(stderr, "usage: %s [service|status|mark-successful]\n", argv[0]);
        return 2;
    }
    if (!LoadQti()) return 1;
    if (!strcmp(mode, "mark-successful")) {
        int rc = q.mark_successful();
        printf("mark_boot_successful (slot %u): %d%s%s\n", q.current_slot(), rc, rc ? " " : "",
               rc ? strerror(-rc) : "");
        if (rc != 0) return 1;
    }
    return PrintStatus();
}
