# M5 — Verified AOSP Android17 first-stage source-to-K40S bringup gate

**MAJOR SOURCE MILESTONE: fs_mgr + init trace completed. Hardware flash/boot: NO GO.**

- Exact AOSP Android17.0.0_r1 fs_mgr commit: 157112fcbaa00b6e84c63146cfde249c56cd652c
- Exact AOSP Android17.0.0_r1 system/core commit: 545d2487e38192a2ce25040897ced877cf6b4f53
- True stock K40S fstab: system first_stage_mount (2 erofs/ext4 alternatives); metadata ext4 check + first_stage_mount
- AOSP source mounts /system then SwitchRoot(/system) before processing /metadata; ext4 check accesses /system/bin/e2fsck and contains a skip branch if binary not accessible
- But original A17 ELF libc/libdl/linker64 all point into /apex/com.android.runtime; APEX early availability NOT verified. E2fsck has 9 needed libraries.
- Trial DTBO lacks 15 target charger/JEITA/BQ2597x property names, and original 44 KO are ABI-incompatible with Linux4.19.325. Device boot remains unsafe.

| Gate | Status |
|---|---|
|AOSP first-stage source mount ordering|PASS_SOURCE_ONLY|
|metadata ext4 check execution/linker path|RUNTIME_UNVERIFIED|
|K40S battery charger JEITA/DTBO safety|NO_GO_HARDWARE|
|44 stock vendor .ko versus trial kernel|ABI_INCOMPATIBLE|
|OEM AVB signature chain for lab boot|NOT_TRUSTED|

## AOSP source locations and key lines
- research/aosp-a17-system-core-r1/init/first_stage_init.cpp:551 — Boot first stage initializes devices then calls DoFirstStageMount before selinux_setup
- research/aosp-a17-system-core-r1/init/first_stage_mount.cpp:339 — TrySwitchSystemAsRoot mounts /system and switches root before remaining first-stage entries
- research/aosp-a17-system-core-r1/init/first_stage_mount.cpp:210 — FirstStageMount::MountPartition invokes fs_mgr_do_mount_one
- research/aosp-a17-fs_mgr-r1/fs_mgr.cpp:1851 — fs_mgr_do_mount_one calls prepare_fs_for_mount before __mount
- research/aosp-a17-fs_mgr-r1/fs_mgr.cpp:836 — ext4 check flag runs check_fs and attempts /system/bin/e2fsck
- research/aosp-a17-fs_mgr-r1/fs_mgr.cpp:285 — check_fs logs skip if e2fsck executable is inaccessible; otherwise attempts exec

No flash, boot, erase, formatting, e2fsck execution, SELinux/AVB bypass or phone action has been performed.
