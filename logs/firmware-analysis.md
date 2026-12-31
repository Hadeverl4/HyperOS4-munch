# Firmware validation and early compatibility analysis
Local timestamp: 2026-11-20 (Asia/Ho_Chi_Minh)
Status: SOURCE IMAGES VERIFIED; ROM PORT NOT BUILT.

## Sources (untouched original firmware)
- Xiaomi 17 / pudding, HyperOS 4.0.6.0.XPCCNXM, Android 17:
  - ZIP bytes: 8,499,174,063
  - MD5 verified: 5d79a7942cbaa8b7a9ce0ed188823286
  - OTA metadata: pre-device pudding, post-sdk-level 37, post-security-patch-level 2026-10-01, OTA type A/B.
- Redmi K40S / munch, HyperOS 1.0.15.0.ULMCNXM, Android 14:
  - TGZ bytes: 6,236,143,171
  - MD5 verified: 2f6342532f8800153457149a77bf82fe

## Files inspected
- Donor: `work/pudding/payload.bin` extracted from verified OTA ZIP; 8,499,165,218 bytes.
- Donor payload partition listing: `logs/pudding_partitions.txt`. Contains system, system_ext, product, odm, vendor, vendor_boot, init_boot, etc.
- Target full Fastboot inventory: `logs/munch_fastboot_files.txt`. Contains super.img, boot.img, vendor_boot.img, dtbo.img, vbmeta.img and vbmeta_system.img.
- Target extracted critical images: `work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/`. Headers checked: ANDROID!, VNDRBOOT, AVB0.

## Critical differences and port gates
- Donor is Android 17 whereas target stock firmware is Android 14. Compatibility NOT ESTABLISHED.
- Vendor/framework VINTF, vendor libraries/HALs, kernel, SELinux, system properties, init/boot process and dynamic partition budgets must be audited.
- Donor has different chipset and hardware security components. Never flash donor bootloader, modem, dtbo, vendor, keymaster, trustzone, vbmeta or other hardware firmware directly onto munch.
- Correct partition size, dynamic super metadata, EROFS/ext4 and AVB must be evaluated before creating images.
- No flashing, bootloader re-lock, root hiding, keystore spoofing, attestation bypass, or modifications to the physical phone performed.

## Remaining analysis
1. Extract/inspect target super metadata, list logical partition names/sizes.
2. Compare donor system/product/system_ext/odm vs target super capacity and needed hardware components.
3. Establish reproducible build manifest and compatibility patch plan; then validate in non-flashing build tests.
4. Only after static checks: plan reversible boot testing on actual munch with backup and recovery options.

Note: Invalid previous donor ZIP was quarantined rather than deleted; this consumes additional disk space.

## Target sparse super image inspected
- Extracted target Fastboot `super.img` successfully to work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/super.img.
- File is Android sparse (magic 3A FF 26 ED), stored bytes: 6,531,360,316.
- Sparse header block size = 4,096, total blocks = 2,228,224, expanded image size = 9,126,805,504 bytes (8.5 GiB).
- This figure is the raw super image size, not a proven available logical partition budget. Need lpdump/lpunpack to inspect group sizes and metadata.
- Donor payload includes large product and odm images. Space budgeting and pruning are required before attempting assembly.

## Super metadata audit (2026-11-20)
- Read-only Node.js parser: tools/inspect-super.js. Source metadata JSON: logs/munch_super_metadata.json.
- Primary geometry, LP header and tables SHA-256 checksums all passed. LP format version 10.2.
- Super raw 9,126,805,504 bytes (8.5 GiB). Dynamic A group max 9,122,611,200 bytes (8.496 GiB).
- Current active A logical allocations 6.239 GiB; group B partitions empty in the supplied Fastboot image.
- Detailed donor/target partition budget: logs/partition-budget.md.
- Hybrid size-only scenario with donor system, system_ext, product and retained munch vendor, odm, mi_ext: 6.925 GiB, headroom 1.571 GiB.
- Full donor dynamic set (system, system_ext, product, odm, vendor, mi_ext) 9.752 GiB, exceeding target group by 1.256 GiB. DO NOT FLASH.
- This size check says nothing about bootability. Android 17 framework vs Android 14 vendor HAL/VINTF, kernel and SELinux remain a hard unresolved gate.
- Files are read-only analysis sources, no boot image or flash script has been modified.
- Donor system, system_ext, product and mi_ext images are being extracted as standalone images for filesystem/VINTF inspection.
