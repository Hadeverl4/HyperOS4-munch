# M2 - read-only Android 17 first-stage boot layout comparison

**NOT FLASHABLE; no ramdisk replacement or device action.**

| Source | Boot header | Kernel bytes | Ramdisk compressed | Ramdisk fragments |
|---|---:|---:|---:|---:|
| stock_boot | 3 | 50628624 | 18670984 | 1 |
| stock_vendor_boot | 3 | N/A | 2347 | 1 |
| donor_boot | 4 | 41511424 | 0 | 0 |
| donor_init_boot | 4 | 0 | 2588339 | 1 |
| donor_vendor_boot | 4 | N/A | 22206747 | 1 |

- Stock vendor fstab: 46 usable entries; 13 first_stage_mount; 12 with AVB.

## stock_boot
- Fragment default: gzip, 842 entries, 35146752 bytes expanded, SHA256 cc9156ae2fc52133c84de5ed5d4a587cec4a34519e8754521995b38b44f4a86f
- Significant ramdisk paths: first_stage_ramdisk, first_stage_ramdisk/avb, first_stage_ramdisk/avb/q-gsi.avbpubkey, first_stage_ramdisk/avb/r-gsi.avbpubkey, first_stage_ramdisk/avb/s-gsi.avbpubkey, first_stage_ramdisk/system, first_stage_ramdisk/system/bin, first_stage_ramdisk/system/bin/e2fsck, init, init.recovery.hardware.rc, init.recovery.qcom.rc, system/bin/init
- Fstab/init property evidence: init.recovery.hardware.rc, init.recovery.qcom.rc, miui.factoryreset.fstab, system/etc/recovery.fstab
## stock_vendor_boot
- Fragment default: gzip, 2 entries, 10240 bytes expanded, SHA256 b4b2d6f282cf90784b367308622499b004084f57754d126c1ee3d0310e5480c7
- Significant ramdisk paths: first_stage_ramdisk, first_stage_ramdisk/fstab.qcom
- Fstab/init property evidence: first_stage_ramdisk/fstab.qcom
## donor_init_boot
- Fragment default: lz4-legacy, 24 entries, 4891904 bytes expanded, SHA256 d8961a2960a50ac593f7ad2f3ed844a4a4af8d8430e986f1c4fcf6ec4f273875
- Significant ramdisk paths: init
- Fstab/init property evidence: 
## donor_vendor_boot
- Fragment unnamed_platform_0: lz4-legacy, 476 entries, 55343872 bytes expanded, SHA256 9896a1b101c575dfebb6c29c046e60cdb4eec711de8b3a70961304d9552cfec4
- Significant ramdisk paths: first_stage_ramdisk, first_stage_ramdisk/fstab.qcom
- Fstab/init property evidence: first_stage_ramdisk/fstab.qcom

## Remaining mismatches
- Donor Android17 vendor_boot includes hardware-specific device-tree and firmware; must NOT be transplanted to munch.
- Donor has a distinct init_boot v4 general ramdisk partition, whereas munch stock boot v3 has a ramdisk inside boot; cannot simply reuse donor boot directly.
- Kernel 4.19.325 and original vendor 4.19.157 module mismatches persist; audio init and first-stage mounts require valid source adaptation.
- The stock fstab uses AVB and logical first-stage mounts. No OEM keys or safe signed boot chain have been produced.
- No Android17 first-stage init or kernel/DTBO/charging runtime has been tested.

This report is source-only. Do NOT copy pudding DTB, fstab, ramdisk or hardware drivers to munch without adapting and independently testing.
