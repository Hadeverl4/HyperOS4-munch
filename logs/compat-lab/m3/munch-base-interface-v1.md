# munch base — interface for upper-ROM ports (v1, 2026-11-26)

Machine-readable source: `munch-base-interface-v1.json` (`tools/compat-lab/m3/base-interface.py`, read-only).
Base described here: kernel v4 (Lineage style) + `vendor-m3-v1` (KiProject vendor V816.0.8.0.ULMIDXM without module loads)
+ KiProject odm/vendor_boot ramdisk. **Not yet boot-tested.**

## What an upper ROM (system / system_ext / product / mi_ext) must accept

| Item | Base value | Consequence for a port |
|---|---|---|
| Vendor VINTF target level | 5 (Android 11 FCM) | The ROM's framework compatibility matrix must still accept level 5 (Android 17 does with deprecations; check with checkvintf) |
| VNDK version | 30 | The ROM must provide the VNDK 30 APEX (`com.android.vndk.v30`), as done in M2.x |
| Vendor SELinux platform version | 30.0 | The ROM must ship the 30.0 mapping CIL (`system/etc/selinux/mapping/30.0.cil`) and compat files |
| Vendor HALs | 123 entries (117 HIDL, 6 AIDL) | HIDL audio 6.0, camera.provider 2.4, keymaster 4.0, gatekeeper 1.0, graphics composer 2.4 / mapper+allocator 3.0/4.0, health 2.1, thermal 2.0, usb 1.2, wifi 1.4, sensors 1.0, bluetooth 1.0, radio (qti), fingerprint 2.1, boot 1.1, media.c2 1.0, drm 1.3; AIDL light, power, vibrator (default + vibratorfeature) |
| Framework HALs the vendor requires | 9 (sensorservice 1.0, hidl allocator/manager/memory/token 1.0, system wifi keystore 1.0, qccsyshal 1.0, sigma_miracast 1.0, qti wifi keystore 1.0) | The ROM's system manifest must provide them (or the vendor matrix entries are optional) |
| Kernel | 4.19.325 with BPF uname override (reports 5.10.199 to netbpfload/bpfloader only), binderfs, BPF JIT, PSI, fs-verity, FBE, F2FS compression, userfaultfd, memfd ashmem shim | ROMs whose netbpfload/kernel requirements exceed what 4.19 backports provide will need kernel work |
| Board props | ro.board.platform=kona, ro.product.vendor.device=munch, first_api_level 31 (board 30), Adreno EGL/Vulkan, WLAN 639x | Upper ROM device overlays must target munch hardware (brightness `_hyper`=4095, MiuiFrameworkResOverlay values, display cutout, island) |

## Standard port check list (port kit, to be scripted)

1. Upper partitions only: system, system_ext, product, mi_ext of the new ROM (donor). Never take donor vendor/odm/boot/firmware.
2. VINTF: run the compat-lab checkvintf (`tools/compat-lab/checkvintf-a17`) with the base vendor manifest + ROM framework matrix.
3. SELinux: compile with `tools/compat-lab/compile-selinux.sh` / secilc against vendor 30.0 policy (`stage-patchset-selinux-v4.py` pattern).
4. APEX / VNDK 30 present; linker namespaces (m15/m16 audits) for vendor libs used by the ROM.
5. munch overlays re-applied (`build-munch-overlays*.py`, v5/v6/v7 lessons: fixed-path MiuiFrameworkResOverlay, `config_screenBrightnessSettingMaximum_hyper`).
6. Internationalisation layer (Global apps list, region folders, RSA props) as in M2.2–M2.6.
7. Build images with `rebuild-remove.py`, verify by re-extraction, then flash only with the owner's consent; rollback images kept.
