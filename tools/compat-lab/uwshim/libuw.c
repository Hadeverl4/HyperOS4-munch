// SPDX-License-Identifier: Apache-2.0
/*
 * libuw.so - unwinder context compatibility shim for the VNDK v30 libc++ on the HyperOS4-munch port (Android 17 framework,
 * Android 11-era vendor).
 *
 * Problem (CP-0685/0686): vendor camera libraries (libanc_dc_base.so, libwa_*.so) carry a private, statically linked libgcc
 * (GCC 4.9) unwinder. When they throw, that unwinder walks into frames of libraries linked against the shared VNDK v30
 * libc++ (e.g. libmialgoengine.so) and calls libc++'s __gxx_personality_v0 with a *libgcc* _Unwind_Context. The personality
 * then calls _Unwind_GetLanguageSpecificData & co., which resolve to the Android 17 bionic libc (LLVM libunwind, where the
 * context is an unw_cursor_t object with a vtable) -> SIGSEGV / failed search -> std::terminate.
 *
 * Fix: the patched VNDK libc++ imports the five accessors it uses under renamed symbols (_Umunch_*), provided here.
 * Each accessor detects a libgcc context (GCC 4.9 aarch64 layout, 960 bytes, see below) and handles it directly;
 * every other context is forwarded unchanged to the bionic libc implementation.
 *
 * GCC 4.9 aarch64 struct _Unwind_Context (DWARF_FRAME_REGISTERS = 97, verified in libanc_dc_base.so: memcpy of 0x3c0 bytes,
 * accessors "ldr x0,[x0,#800/824/792/784]; ret"):
 *   void *reg[98]      @0      (pointers to saved registers, or values when by_value[i])
 *   void *cfa          @784
 *   void *ra           @792
 *   void *lsda         @800
 *   bases {tbase @808, dbase @816, func @824}
 *   uint64 flags       @832    bit63 SIGNAL_FRAME, bit62 EXTENDED_CONTEXT
 *   uint64 version     @840    (1 for contexts built by uw_init_context)
 *   uint64 args_size   @848
 *   char by_value[98]  @856
 */
#include <stddef.h>
#include <stdint.h>

typedef uint64_t uw_word;
struct _Unwind_Context;

/* bionic libc (LLVM libunwind) implementations */
extern uintptr_t _Unwind_GetIP(struct _Unwind_Context *);
extern uintptr_t _Unwind_GetLanguageSpecificData(struct _Unwind_Context *);
extern uintptr_t _Unwind_GetRegionStart(struct _Unwind_Context *);
extern void _Unwind_SetGR(struct _Unwind_Context *, int, uw_word);
extern void _Unwind_SetIP(struct _Unwind_Context *, uintptr_t);

struct dl_phdr_info_min {
    uintptr_t dlpi_addr;
    const char *dlpi_name;
    const void *dlpi_phdr;   /* Elf64_Phdr* */
    uint16_t dlpi_phnum;
};
typedef struct { uint32_t p_type, p_flags; uint64_t p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align; } phdr64;
typedef struct { const char *dli_fname; void *dli_fbase; const char *dli_sname; void *dli_saddr; } dlinfo_min;
extern int dl_iterate_phdr(int (*cb)(struct dl_phdr_info_min *, size_t, void *), void *data);
extern int dladdr(const void *addr, dlinfo_min *info);

#define OFF_RA      792
#define OFF_LSDA    800
#define OFF_FUNC    824
#define OFF_FLAGS   832
#define OFF_VERSION 840
#define OFF_BYVALUE 856
#define NREGS       98
#define EXTENDED_BIT (1ULL << 62)

static uintptr_t libc_lo, libc_hi;   /* address range of bionic libc's PT_LOAD segments */

static int find_libc(struct dl_phdr_info_min *info, size_t size, void *data)
{
    uintptr_t base = (uintptr_t)data, lo = UINTPTR_MAX, hi = 0;
    const phdr64 *ph = (const phdr64 *)info->dlpi_phdr;
    (void)size;
    if (info->dlpi_addr != base) return 0;
    for (int i = 0; i < info->dlpi_phnum; i++) {
        if (ph[i].p_type != 1) continue;   /* PT_LOAD */
        uintptr_t s = base + ph[i].p_vaddr, e = s + ph[i].p_memsz;
        if (s < lo) lo = s;
        if (e > hi) hi = e;
    }
    if (hi > lo) { libc_lo = lo; libc_hi = hi; }
    return 1;
}

__attribute__((constructor)) static void uw_init(void)
{
    dlinfo_min di;
    if (dladdr((const void *)&_Unwind_GetIP, &di) && di.dli_fbase)
        dl_iterate_phdr(find_libc, di.dli_fbase);
}

/* A libgcc context: first word is not a libc vtable pointer, version == 1 and the extended-context bit is set.
 * If libc's range is unknown we never claim a context (original behaviour). */
static int is_libgcc(const struct _Unwind_Context *c)
{
    const uint8_t *p = (const uint8_t *)c;
    uintptr_t w0 = *(const uintptr_t *)p;
    if (!libc_hi) return 0;
    if (w0 >= libc_lo && w0 < libc_hi) return 0;
    return *(const uw_word *)(p + OFF_VERSION) == 1 && (*(const uw_word *)(p + OFF_FLAGS) & EXTENDED_BIT);
}

#define FIELD(c, off) (*(uintptr_t *)((uint8_t *)(c) + (off)))

uintptr_t _Umunch_GetIP(struct _Unwind_Context *c)
{
    return is_libgcc(c) ? FIELD(c, OFF_RA) : _Unwind_GetIP(c);
}

uintptr_t _Umunch_GetLanguageSpecificData(struct _Unwind_Context *c)
{
    return is_libgcc(c) ? FIELD(c, OFF_LSDA) : _Unwind_GetLanguageSpecificData(c);
}

uintptr_t _Umunch_GetRegionStart(struct _Unwind_Context *c)
{
    return is_libgcc(c) ? FIELD(c, OFF_FUNC) : _Unwind_GetRegionStart(c);
}

void _Umunch_SetIP(struct _Unwind_Context *c, uintptr_t v)
{
    if (is_libgcc(c)) FIELD(c, OFF_RA) = v;
    else _Unwind_SetIP(c, v);
}

void _Umunch_SetGR(struct _Unwind_Context *c, int index, uw_word v)
{
    if (!is_libgcc(c)) { _Unwind_SetGR(c, index, v); return; }
    if (index < 0 || index >= NREGS) return;
    uint8_t *p = (uint8_t *)c;
    if (p[OFF_BYVALUE + index]) {
        ((uw_word *)p)[index] = v;              /* register value stored in the context */
    } else {
        uw_word *slot = ((uw_word **)p)[index]; /* pointer to the saved register */
        if (slot) *slot = v;
    }
}
