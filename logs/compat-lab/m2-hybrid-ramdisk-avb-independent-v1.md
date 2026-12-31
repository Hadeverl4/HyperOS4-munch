# M2 independent hybrid boot lab audit: source-only

**DO NOT FLASH. Original OEM vbmeta rejects this different unsigned boot payload.**

- Boot header: Android v3, kernel bytes 53534736, ramdisk gzip bytes 2254819
- Raw original Android17 CPIO SHA: d8961a2960a50ac593f7ad2f3ed844a4a4af8d8430e986f1c4fcf6ec4f273875
- CPIO entries verified: 24; init is an AArch64 ELF with original SHA 909fde50583983d7298133d1d2259406fe2061ffc61b9f308df74be708fbe4fc
- Original stock boot OEM descriptor hash: verified MATCH
- M2 lab size differs from OEM descriptor; zero-padding hypothetical digest remains MISMATCH
- Retains original munch vendor_boot and fstab; donor partition mounts NOT transplanted
- Donor build.prop needs munch adaptation; actual first-stage init/SELinux/AVB/DTBO cannot be certified on PC

## Donor generic ramdisk build.prop values requiring review
- ro.product.bootimage.brand=Xiaomi
- ro.product.bootimage.device=missi
- ro.product.bootimage.manufacturer=QUALCOMM
- ro.product.bootimage.model=missi
- ro.product.bootimage.name=missi
- ro.product.exaid.supported=false

No real device interaction, OEM signing, verification disabling, runtime validation, or destructive partition changes.
