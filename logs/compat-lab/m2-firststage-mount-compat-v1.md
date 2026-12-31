# M2 - first-stage fstab comparison, stock munch vs Android17 pudding

**Research-only. DO NOT transplant donor fstab or boot image.**

- Stock first-stage mount rows: 13; unique mountpoints: 7
- Donor v4 fstab excerpt first-stage rows: 22; unique mountpoints: 14
- Donor-only mountpoints: /boot, /dtbo, /init_boot, /recovery, /system_dlkm, /vendor_boot, /vendor_dlkm
- Stock-only mountpoints: 
- Common mountpoints with different AVB policies: /odm, /vendor

| mount | stock AVB | donor AVB |
|---|---|---|
| /odm | avb | avb=vbmeta |
| /vendor | avb | avb=vbmeta |

Physical partition topology must be independently verified on munch; the absence of entries in firmware packaging is not conclusive proof of physical absence.

No generated fstab or vendor_boot overlay has been approved; AVB/SELinux are unchanged.
