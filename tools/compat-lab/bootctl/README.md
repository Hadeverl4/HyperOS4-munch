# munch-bootctl: AIDL boot control HAL for the munch port

## Why

Android 17 boot-control clients only accept the AIDL `android.hardware.boot.IBootControl/default` HAL (or HIDL newer than 1.1). This affects `vold`, `update_verifier` and `update_engine`. vold logs:

> IBootControl HIDL versions 1.1 and earlier are no longer supported … not marking slot as successful

Both vendors only ship HIDL `android.hardware.boot@1.1`: the KiProject vendor (M4) and the stock munch vendor (M3Base). So slot a is never marked successful, and every boot from flash uses one ABL retry. At 0 retries, the ABL gives up on slot a.

See `HANDOFF.md`, CP-0779.

## What

`munch_bootctl.cpp` is a hand-written libbinder_ndk server for the frozen V1 interface. Its interface hash is `2400346954240a5de495a1debc81429dd012d7b7`.

Every call goes to the vendor's own QTI GPT library, `/vendor/lib64/libboot_control_qti.so`. It uses the same functions and return conventions as `android.hardware.boot@1.0-impl-1.1-qti.so`; these were checked by disassembly. So the ABL sees exactly the attribute bits the stock HAL writes.

### Port guard

- `setActiveBootSlot(other slot)` is refused, so an OTA can never switch to the empty slot b.
- `setSlotAsUnbootable(current slot)` is refused.
- `getActiveBootSlot` returns the current slot.

### Registration

The service registers even if the QTI library fails to load. The HAL is declared in VINTF, so clients block in `waitForService` until it exists. A registered HAL that returns `COMMAND_FAILED` cannot hang the boot.

### CLI modes

- `status` prints the slot state.
- `mark-successful` marks the current slot successful.

Both modes run in TWRP. With the KiProject kernel, run them through `twrp cmd` (helper `twrp-ors-run.sh`), not directly from `adb shell`.

The reason is that kernel's `baseband_guard` LSM. It marks every process exec'd from `u:r:su:s0`, `magisk` or `ksu` as untrusted and denies its writes to whole-disk GPT devices (`/dev/block/sdb`, EPERM). The TWRP adb shell is `u:r:su:s0`.

`twrp cmd` runs the command from the recovery process (`u:r:recovery:s0`), which is trusted. An init-started HAL in `hal_bootctl_default` is trusted too.

```
adb push android.hardware.boot-service.munch /tmp/munch-bootctl
adb push twrp-ors-run.sh /tmp/twrp-ors-run.sh
adb shell "chmod 755 /tmp/munch-bootctl; twrp cmd 'sh /tmp/twrp-ors-run.sh status'; cat /tmp/munch-bootctl.out"
adb shell "twrp cmd 'sh /tmp/twrp-ors-run.sh mark-successful'; cat /tmp/munch-bootctl.out"
```

Each recovery boot uses one ABL retry while the slot is not yet successful.

The QTI library counts every partition whose name starts with `boot` (`boot`, `boot_a`, `boot_b`), so it reports 3 slots. Slot 2 has no suffix and its query functions return -1. The stock HIDL HAL behaves the same way. v2 should report only the slots that have a suffix.

## v2 changes (CP-0790)

- `getNumberSlots`, `ValidSlot` and `status` count only the leading slots that have a suffix. That is 2 on munch; the raw QTI count was 3.
- The rc declares `interface aidl android.hardware.boot.IBootControl/default`, so servicemanager can ask init to start the HAL on demand.

## Vendor images (CP-0791..0796)

`mk-overlay.py <hal> <base vendor_file_contexts> <expected sha256> <out>` lays out the overlay and prints the builder arguments. It refuses to run if the base file does not match the expected sha256.

| Image | Source | Use |
|---|---|---|
| `work/compat-lab/bootctl/vendor-ki-bootctl-v1/out/vendor-ki-bootctl-v1.img` (1,113,579,520 B, `330bd97f…`) | KiProject vendor (`work/reference-ki/partitions/vendor_a.img`, byte-identical to the phone) + HAL v2 | M4 test on the phone (kit target `M4Hal`, rollback `M4Vendor`) |
| `work/compat-lab/bootctl/vendor-q3-v2/out/vendor-q3-v2.img` (1,093,296,128 B, `011ae45d…`) | `vendor-q3-v1.img` + HAL v2 | M3Base (the kit now flashes it instead of vendor-q3-v1) |

Both builds report 0 unexpected differences. The HAL is mode 0755 root:shell, labelled `hal_bootctl_default_exec` like `bin/hw/android.hardware.boot@1.1-service`. Each output dir has a `SHA256SUMS`.

checkvintf (A17 host) returned COMPATIBLE for three trees: Ki without the HAL, Ki with the HAL, and vendor-q3 with the HAL. Logs: `logs/compat-lab/bootctl/checkvintf-*.txt`.

## Files to add to a vendor image

Use the `tools/compat-lab/m3/q3-build-vendor.py` `<path>=<sibling>` syntax, so each new file copies the owner, mode and SELinux label of the existing file:

| Path in vendor | Source | Label taken from |
|---|---|---|
| `bin/hw/android.hardware.boot-service.munch` | `work/compat-lab/bootctl/out-vN/` | `bin/hw/android.hardware.boot@1.1-service` (`hal_bootctl_default_exec`) |
| `etc/init/android.hardware.boot-service.munch.rc` | `vendor/etc/init/` here | `etc/init/android.hardware.boot@1.1-service.rc` |
| `etc/vintf/manifest/android.hardware.boot-service.munch.xml` | `vendor/etc/vintf/manifest/` here | `etc/vintf/manifest/android.hardware.boot@1.1.xml` |

Also replace `etc/selinux/vendor_file_contexts`, appending this line:

```
/(vendor|system/vendor)/bin/hw/android\.hardware\.boot-service\.munch    u:object_r:hal_bootctl_default_exec:s0
```

This keeps the on-device file contexts consistent with the label baked into the image.

The HIDL 1.1 service is kept as it is. Nothing in Android 17 uses it, and TWRP has its own copy.

## SELinux (checked against the A17 plat policy and the vendor 30.0 policy)

- `hal_bootctl_default` is `hal_bootctl_server` and a `domain`. Every domain except hw/vndservicemanager may open `/dev/binder`.
- The A17 plat policy allows `hal_bootctl_server` to `add`/`find` `hal_bootctl_service` and `binder call` servicemanager. It also allows the clients (system_server, update_engine, update_verifier, vold, snapshotctl) to call `hal_bootctl_server`.
- `plat_service_contexts` maps `android.hardware.boot.IBootControl/default` to `hal_bootctl_service`.
- GPT and misc block access already exists for `hal_bootctl` / `hal_bootctl_default` in the vendor policy, because the HIDL HAL uses it.

## Build

```
bash tools/compat-lab/bootctl/build.sh v1
```

This uses NDK r28 on the host and `-static-libstdc++`. `NEEDED` is only `liblog`, `libdl`, `libm` and `libc`. `libbinder_ndk` and the QTI library are loaded with `dlopen`/`dlsym`.

## Status

- **v1 CLI in TWRP on the phone (2026-12-08, CP-0787/0788):**
  - `status` matches `fastboot getvar`.
  - `mark-successful` from the adb shell was denied by `baseband_guard`. GPT unchanged.
  - Through `twrp cmd`: rc 0.
  - ABL then reports `slot-successful:a: yes`.
  - The next Android boot kept `slot-retry-count:a` at 5, so a successful slot no longer uses retries.
  - Log: `logs/compat-lab/bootctl/twrp-cli-test-20261208.log`.
- **Service mode in Android (2026-12-08 07:03, M4Hal, CP-0798/0799): works.**
  - The HAL runs as `hal_bootctl_default` and is registered as `IBootControl/default`.
  - vold and update_engine log "Using AIDL version of IBootControl". vold called `markBootSuccessful` (rc 0) and logged "Marked slot as booted successfully".
  - update_engine's `setSnapshotMergeStatus(NONE)` returned true.
  - Only SELinux denial: `search` on `/metadata/gsi` (`gsi_metadata_file`), which the stock HIDL service hits too. It is harmless.
  - The early "registered" log line is missing from logcat (written before logd was ready); `service list` shows the service.
  - Not yet shown: the ABL flag set from Android (it was already yes). Test: `fastboot set_active a`, boot, `fastboot getvar slot-successful:a`.
  - Log: `logs/compat-lab/bootctl/m4hal-android-test-20261208.log`.
