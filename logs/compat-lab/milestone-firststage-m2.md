# M2 — Android 17 generic first-stage init in munch boot v3 (PC-only)

2026-11-21, Vietnam (UTC+07).
**M2 structural milestone complete. ROM release BLOCKED. Boot image NOT FLASHABLE.**

## What M2 achieved

M1 combined the experimental Linux kernel 4.19.325 with the original Android 14 munch boot ramdisk. M2 advances by adding the **Android 17 generic init userspace** from the original verified Xiaomi17 HyperOS4 CNXM source **without changing the original Redmi K40S vendor_boot, target fstab, DTBO, stock vbmeta or any phone hardware**.

The M2 output is an unsigned research image. This is source and packaging evidence, NOT a boot success, runtime compatibility proof, or installation guide.

## Source comparison

| Original image | Header | Ramdisk and evidence |
|---|---|---|
| munch boot | Android boot v3 | 18,670,984-byte gzip ramdisk, 842 CPIO paths |
| munch vendor_boot | Vendor boot v3 | 2 CPIO paths, including target first_stage_ramdisk/fstab.qcom |
| pudding boot | Android boot v4 | kernel 41,511,424 bytes, no ramdisk |
| pudding init_boot | Android boot v4 | 2,588,339-byte legacy LZ4 compressed general CPIO, 24 paths including true ARM64 init executable |
| pudding vendor_boot | Vendor boot v4 | 22,206,747-byte legacy LZ4 vendor ramdisk, 476 CPIO paths in unnamed PLATFORM fragment |

Source donor SHA256 (verified payload extraction):
- pudding boot: ce82db197a3c6ef233c86401fc479ae3ca1af7fe906808ad589ff72b30b024f9
- pudding init_boot: f98792f1e95354e81528a6a51d8195762cb8336ea14991e22a82b375260a5749
- pudding vendor_boot: c2b4129e36d4ae6a2b45d31a6f23fa580c2a052d7175216cf06963ed03ded309

Target munch fstab has **13 first-stage mount rows** including **12 AVB rows**; donor has 22 first-stage mount rows. Its seven donor-only mountpoints are /boot, /dtbo, /init_boot, /recovery, /system_dlkm, /vendor_boot, /vendor_dlkm. AVB policy also differs for /vendor and /odm.

**Do not transplant Xiaomi17 donor vendor_boot, DTB, hardware fstab or signing keys.** Donor-only mounts in firmware do not conclusively prove physical target partitions are absent.

## PC-only research image

Path on connected Windows PC:

    work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img

- Android boot header **v3 from original munch** (kernel size and ramdisk size fields changed only).
- Kernel trial v2, 53,534,736 bytes, SHA256 3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5.
- Donor Android 17 init_boot raw 24-entry CPIO SHA256 d8961a2960a50ac593f7ad2f3ed844a4a4af8d8430e986f1c4fcf6ec4f273875, re-encoded losslessly as deterministic 2,254,819-byte gzip ramdisk.
- Total image **55,799,808 bytes**, SHA256 **2ef6deef13f0ce67a2a21173b3901c5081938beef866c058ad47fed8e582436e**.
- Independent existing Android boot parser: header v3, kernel SHA/size and ramdisk size matched.
- Independent Python verifier: CPIO 24 paths hash exactly matches original, init genuine AArch64 ELF machine 183, original OEM stock boot AVB salted SHA matches descriptor, laboratory image has no matching OEM signature.
- Retained original munch vendor_boot SHA256 a5d0bafe80d6beaf95fcf8b30d05ef845e06349ed437aaad27e7b23b8d0abeb4.
- Donor generic build.prop contains ro.product.bootimage.* values naming missi; **not yet adapted or approved for munch**.

## Evidence files

- logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json
- logs/compat-lab/m2-firststage-mount-compat-v1.json
- work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-lab-report.json
- logs/compat-lab/m2-boot-independent-v3.json
- logs/compat-lab/m2-hybrid-ramdisk-avb-independent-v1.json
- logs/compat-lab/qa-gates.json

## Release blockers and next step M3

**75 QA gates executed; 8 hard release blockers; overall BLOCKED.**

1. Android17 init executable is correctly packaged structurally, but first-stage mounts, SELinux enforcement, Android17 APEX and runtime remain untested.
2. 26 original munch audio early-init .ko were built against 4.19.157 and cannot be assumed compatible with new kernel 4.19.325, even where source equivalents are linked.
3. The stock vbmeta (flags 0) authenticates ONLY the original signed boot. The changed unsigned research boot is **NOT OEM trusted**, so it must not be flashed.
4. DTBO panel, charger safety thresholds, battery JEITA and related firmware are not reconciled. No guessing or copying different-device settings.
5. The whole ROM remains unvalidated: localization, Google Play services runtime, Global app signature compatibility and removal of CN bloat still require work.
6. Any risky device bootloader/flash/unlock/relock/erase action requires separate specific consent and backup/restore plan. None was performed during M2.

**Milestone acceptance:** verified genuine donor Android17 init CPIO and stock mount table, created the first Android17 init research boot-v3 image, independently parsed kernel and ramdisk, explicitly demonstrated OEM AVB rejection, and retained all eight release blockers.
