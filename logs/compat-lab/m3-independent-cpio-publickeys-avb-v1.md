# M3 independent exact GSI public key and OEM AVB audit

**Research-only, NOT FLASHABLE.**

- Boot image bytes 55803904, SHA256 92b3844968fa26c26714c32d34f04eb1e937429d71add37b775092a66b1f8963
- All 24 Android17 original generic CPIO entries preserved; M3 adds 2 stock dirs + 3 stock AVB public keys, no other CPIO paths
- All 3 key contents and metadata match original munch boot, 1032 bytes each
- Original A17 init ELF unchanged; old sepolicy and old e2fsck NOT copied
- Original OEM AVB descriptor authenticates stock boot, does NOT authenticate M3 even if zero-padded to original descriptor size
- Stock vendor_boot SHA256 unchanged; no AVB disabling or phone boot

Still blocked by SELinux 30.0 mapping, Android17 init/hardware ABI, 44 stock vendor .ko, DTBO charger, OEM AVB and user-authorized recovery procedure.
