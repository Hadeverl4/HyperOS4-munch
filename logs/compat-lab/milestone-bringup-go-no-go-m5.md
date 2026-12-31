# M5 milestone — Android17 first-stage source trace and K40S hardware GO/NO-GO

Date 2026-11-22, Vietnam UTC+07.
**M5 MAJOR SOURCE MILESTONE DONE; ROM NOT FLASHABLE, DEVICE BOOT NO GO.**

## 1. Exact Android17.0.0_r1 sources

AOSP system/core/init annotated tag f1f2be8ce0571547f72f2565a7c90001fa189ad0 peeled commit 545d2487e38192a2ce25040897ced877cf6b4f53.

AOSP system/fs/fs_mgr annotated tag fb6b312d6ad542b146e6c52a2a5c7a5ab7677908 peeled commit 157112fcbaa00b6e84c63146cfde249c56cd652c.

Both Git trees checked clean. fs_mgr.cpp SHA256: 8d90479395d43fac3023ad049123b98cdabb6e490254015506e9825d0bc92420. Sources under research/aosp-a17-system-core-r1 and research/aosp-a17-fs_mgr-r1. Official AOSP reference is not proof of identical Xiaomi proprietary modifications.

## 2. Source-proven Android17 first stage

The AOSP tag supplies six verified source call-chain anchors (exact line numbers in the JSON report):

1. FirstStageMain calls DoFirstStageMount before selinux_setup.
2. MountPartitions first calls TrySwitchSystemAsRoot.
3. TrySwitchSystemAsRoot preloads AVB keys, mounts /system and SwitchRoot(/system) before remaining partitions.
4. MountPartition delegates to fs_mgr_do_mount_one.
5. fs_mgr_do_mount_one calls prepare_fs_for_mount before __mount, with the check flag requesting check_fs.
6. check_fs tries /system/bin/e2fsck, can log and skip an inaccessible executable, and still allows mount attempt. That is not a guarantee of filesystem integrity or boot success.

Verified original vendor_boot K40S first-stage fstab: /system has two first_stage_mount filesystem alternatives (erofs, ext4). /metadata is ext4 with wait,check,formattable,wrappedkey,first_stage_mount. AOSP's source order therefore mounts /system ahead of /metadata on this config, but successful runtime mounting remains UNKNOWN.

## 3. Verified EROFS symlinks and ext4 checker dependencies

Independently re-hashed the source-only test system v1 EROFS SHA256 68b5a27a0fb3412eac58009f12745c5e50002223a9982c4d57717537754c90a7.

Read directly the three original compact EROFS inline inodes after independently finding NIDs via dump.erofs. Source symlink targets:

- /system/lib64/libc.so -> /apex/com.android.runtime/lib64/bionic/libc.so
- /system/lib64/libdl.so -> /apex/com.android.runtime/lib64/bionic/libdl.so
- /system/bin/linker64 -> /apex/com.android.runtime/bin/linker64

Donor Android17 /system/bin/e2fsck is an ARM64 ELF with nine needed dynamic libraries. Original K40S ramdisk has an ARM64 e2fsck binary with zero DT_NEEDED; M3 boot has not copied this old binary. APEX linker availability when first-stage fs_mgr checks /metadata has NOT been established. No e2fsck was run, no filesystem was modified.

A slow full system EROFS extraction attempt and a Docker path lookup timeout were documented and abandoned without changing sources. Final exact inode evidence came from a fast host Windows read of verified EROFS raw bytes (NID*32), not an unverified extract.

## 4. Hard hardware safety NO GO

Original stock vs trial DTBO analysis confirms 24 stock-only property names; 15 are related to target K40S battery step charging, JEITA current/voltage tables, or TI BQ2597x protection flags. Trial kernel DTBO has no demonstrated equivalent values, and guessing values is prohibited.

44 original K40S vendor modules have 4.19.157 ABI vermagic, not compatible with the experimental 4.19.325 kernel. The 26 audio early-init module requests have source candidates, but are not runtime verified. Original OEM vbmeta also does not authenticate research M1/M2/M3 boots.

**Decision: NO_GO_HARDWARE_BOOT_WITH_PRESENT_TRIAL_IMAGES.** Do not try booting/flashing these images.

## 5. QA and evidence

84 offline QA gates executed; all eight hard release blockers remain. Overall BLOCKED.

M5 gate results:
- Pinned AOSP Android17 source first-stage chain: PASS_SOURCE_ONLY.
- Original Android17 Runtime APEX / e2fsck linking: RUNTIME_UNVERIFIED.
- K40S JEITA/BQ2597x, 44 stock modules and OEM AVB boot trust: HARDWARE_NO_GO.

Evidence:
- logs/compat-lab/m5-firststage-source-and-hardware-safety-v1.json and .md
- logs/compat-lab/m5-system-elf-symlink-v1.json and .md
- logs/compat-lab/qa-gates.json and .md
- logs/compat-lab/m4-firststage-fsck-provenance-v1.json
- logs/compat-lab/kernel/dtbo-stock-vs-built.json
- logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json

No phone, ADB, USB, fastboot, vbmeta, DTBO, bootloader, firmware source or userdata operation occurred. No device runtime verified.

## 6. M6 engineering priorities

1. P0 charging safety: reconstruct and compare exact original K40S JEITA / step charge / BQ2597x property types and values across target DTBO variants. No donor hardware firmware or made-up thresholds.
2. P0 module ABI: reconcile all 44 vendor KOs and 28 init insmod/modprobe commands with trial 4.19.325 built-ins/modules; validate audio DSP, touch, display and network modules and never assume source candidate implies binary compatibility.
3. P1 first-stage fsck: trace runtime APEX availability before /metadata, resolve exact A17 linker path safely; no blind Android14 e2fsck transplant.
4. P1 SELinux / VINTF: source neverallow/treble tests, vendor API30 mapping, live HAL/SELinux AVC validation, not merely policy -N link.
5. P0 secure boot and recovery: OEM AVB trust, backup/restore, device variant checks and explicit separate user authorization before any hardware experiment.

This milestone is a comprehensive source-based boot GO/NO-GO decision with explicit hardware vetoes, NOT a bootable or flashable HyperOS4 ROM.
