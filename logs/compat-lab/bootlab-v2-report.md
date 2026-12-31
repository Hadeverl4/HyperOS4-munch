# PC-only Android boot v3 structural lab: kernel v2

**NOT FLASHABLE. This is not a working boot image and contains no AVB signature/footer.**

- Original boot source SHA256: 07fda2c3c9f6429cdfb74bf21a8f60534c2504f2425a53456fa6a93ffae02f53
- Original 4.19.157 kernel SHA256: 0bf255315335d8897fe92681929df4f76c97fd50f0dd501a6cda9b863d43f2c9
- Trial 4.19.325 kernel SHA256: 3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5
- Original ramdisk SHA256: 32d413ed1eb88a8e202bc763be8e8fcbcf59d1eb4caa540b127e77d47d74817e (preserved exactly after repacking)
- Output research-only image SHA256: eefb1bc57fdedf1a8eff17d1065ccf4157eb1ff2baf00523d18fc512a5cbe204
- Output bytes: 72216576; boot header version 3; only kernel_size header field differs.
- Stock original AVB boot descriptor verified length: 69308416; trial kernel makes this length different, so original vbmeta cannot authenticate it.
- vendor_boot, dtbo, vbmeta and vbmeta_system unchanged (individual source hashes in JSON).

## Why no flash
- Android17 init boot and early modules compatibility not verified; preserves Android14 stock boot ramdisk
- Boot payload has NO OEM AVB signature and is NOT trusted by original vbmeta; no keys or disabling verification provided
- Kernel v2 audio driver / stock vendor 4.19.157 module ABI mismatch
- No battery charging or DTBO compatibility verified; do not boot or flash
- This is an offline header and ramdisk preservation lab only

Next: independent parser/AVB failure check, early-init driver analysis, charging DTBO and rollback-safe design before any hardware approval.
