# M4 first-stage ext4 /metadata fsck and e2fsck ELF source audit

**Source inspection ONLY. No fsck executed, no device or partition changed.**

- Actual K40S vendor_boot first-stage fstab SHA256: c132ed1cdfbbe72f0ccbce9fd29ac0ef039e410c09bbcfeb27a64f6f413a4cff
- Original vendor_boot and vendor partition fstab byte-identical: True
- /metadata: wait,check,formattable,wrappedkey,first_stage_mount
- Stock ramdisk e2fsck: 1102712 bytes, SHA256 f8d904521f8e0941dd76520eff57943166ad2c9b500be25951283fa11a62d739
- Donor Android17 generic init_boot and M3 ramdisk: NO first_stage_ramdisk/system/bin/e2fsck
- Donor Android17 system/bin/e2fsck: 284336 bytes, needs 9 shared libraries.
- Dynamic libraries in donor ELF: libext2fs.so, libext2_blkid.so, libext2_com_err.so, libext2_uuid.so, libext2_quota.so, libext2_e2p.so, libc++.so, libc.so, libdl.so

## Why this remains unverified
- The actual stock vendor_boot first_stage_ramdisk/fstab.qcom has /metadata ext4 wait,check,formattable,wrappedkey,first_stage_mount and is the first-stage source of truth.
- Stock boot generic ramdisk embeds first_stage_ramdisk/system/bin/e2fsck. M3 A17 generic CPIO does not embed it.
- Donor Android17 system/bin/e2fsck exists but has dynamic linker dependencies, may require mounted /system/APEX before use. CPIO absence does NOT establish boot failure.
- Do not transplant stock A14 e2fsck or donor dynamic binary into M3 generic ramdisk before verifying Android17 init/fs_mgr executable path and actual linker namespaces.
- No filesystem check was actually run; running e2fsck on userdata or metadata is not authorized.

A17 first-stage filesystem behavior and mounting order must be confirmed before any restoration; old e2fsck should not be injected into ROM from Android14 blindly.
