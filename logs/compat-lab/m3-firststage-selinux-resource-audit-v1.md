# M3 SELinux version mapping + original first-stage resource evidence

**SOURCE ONLY / BLOCKED / NOT FLASHABLE. No boot or phone action.**

- Target vendor SELinux platform version: 30.0
- Android17 donor system mapping/30.0.cil: MISSING; original Android14 system mapping: PRESENT.
- Original stock boot SELinux/context resources absent from donor generic init: 12
- Stock fstab AVB public keys missing from donor generic ramdisk: 3
- Stock first-stage e2fsck source absent in M2 ramdisk: yes
- Donor hardware vendor_boot modules incompatible with automatic transplant: 466

| Source resource missing from M2 | bytes | SHA256 |
|---|---:|---|
| odm_file_contexts | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| odm_property_contexts | 0 | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| plat_file_contexts | 40789 | 06b9f92719490303c81bdef847de5355521a34d89b0d36fd2d2ccb1a7e859fd7 |
| plat_property_contexts | 49383 | e6c615fa985e4094c2d162ea541cf847f65ac15189866e857a93407b214cee6c |
| product_file_contexts | 107 | 16b6ccd6047eeb6a0214a281b991eae16ed96dc704cb2f6757a90160eaa3396f |
| product_property_contexts | 3349 | 764b5ecf864a1efa6b00107ebe36b606cc1859e2234625b3d65c699a780d18c6 |
| sepolicy | 1010736 | 0cf26447b90073fd5c3e03aa1d3d5946a43719460c4de7d3b04a471932ac8011 |
| system/lib64/libselinux.so | 102064 | 1cfcef9d9a72eaf053760a7ed9a500a475aec6f9ca0603a4ea9cf3f6bce78451 |
| system_ext_file_contexts | 3349 | 000ec2d83602c4fb197140b18762bddec79fce11e82a42a2b9c42945eb021449 |
| system_ext_property_contexts | 7315 | 52c0b68afe5e0b76c4eb3b035b8302c777cc900c8fa7c8e1ebe2cb758683aa6d |
| vendor_file_contexts | 104172 | 4a7bfa20d2b3d1059d3811df5d8cfe49ad28042bb23c83c99e64d81036587c75 |
| vendor_property_contexts | 29514 | efa81b433b88bf23b56ddfc1381d636b0cf87090bbbe716e887699e4d74e0acd |
| first_stage_ramdisk/avb/q-gsi.avbpubkey | 1032 | 07b37325316fd483765d474aafcaca908b4de4773e16ed87aed415c15f71fb98 |
| first_stage_ramdisk/avb/r-gsi.avbpubkey | 1032 | 4706b8d2ffd46c5759d9431b8bf95f5c0544f4f6c87bbe35ff591325eb1783f5 |
| first_stage_ramdisk/avb/s-gsi.avbpubkey | 1032 | ec60e13d92331e2c2d5d1372a5d7f2131861dc602815fd87c0637d14790b4538 |
| first_stage_ramdisk/system/bin/e2fsck | 1102712 | f8d904521f8e0941dd76520eff57943166ad2c9b500be25951283fa11a62d739 |

## Limits and safe path
- Stock vendor says platform SELinux version 30.0 but A17 donor system mapping lacks 30.0.cil; original Android14 system has it. Proper platform-vendor mapping assembly is unresolved.
- Missing older ramdisk sepolicy files do not prove boot failure: modern first-stage init can load split policies from mounted system/vendor. Verify actual code/policy version before any attempt.
- Stock fstab points to three original GSI AVB public keys not in M2 generic ramdisk; this may affect fallback key lookup and requires analysis.
- Original first-stage e2fsck is absent from M2 generic ramdisk; first-stage fs_mgr tool needs require validation.
- Donor vendor_boot has 466 hardware modules from another SoC and cannot be transplanted blindly.
- No compiled policy, trusted AVB or running K40S first-stage has been established.

Do not copy stock Android14 binary sepolicy, version mapping or e2fsck blindly into Android17. Do not disable SELinux/AVB; static audit cannot certify boot.
