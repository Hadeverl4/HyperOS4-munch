# SELinux vendor/platform policy compatibility gate

Audit date: 2026-11-20. Static image inspection, not device runtime verification.

## Observed from original verified ROMs

- Redmi K40S (munch) vendor declares `/vendor/etc/selinux/plat_sepolicy_vers.txt` = **30.0**.
- Xiaomi 17 (pudding) Android 17 platform `/system/etc/selinux/mapping/` contains versions:
  `31.0`, `32.0`, `33.0`, `34.0`, `202404`, `202504`, `202604`.
- The donor platform's `30.0.cil` and `30.0.compat.cil` mapping files were **not found** in the fully checked and extracted system image.
- The donor `system_ext/etc/selinux/mapping/` similarly has entries from `31.0` onward; **no 30.0** entry was found.
- Target vendor has `vendor_sepolicy.cil`, `plat_pub_versioned.cil`, and ODM precompiled policy. Those do **not** prove compatibility with the new platform.

## Implication

Android compiles the combined CIL policy from system/system_ext/product/vendor/odm, using version mapping files for vendor public policy types/attributes of older versions. This is described in the Android Open Source Project SELinux compatibility documentation:

- https://source.android.com/docs/security/features/selinux/build
- https://source.android.com/docs/security/features/selinux/compatibility

**Blocker:** Simply combining Xiaomi 17 Android 17 system with munch vendor policy `30.0` lacks the expected matching old platform mapping in the extracted donor system. This is a **strong static incompatibility sign**; actual policy compilation was not attempted, and the final boot outcome cannot be asserted without that test.

Do not bypass SELinux enforcing or patch properties to hide the mismatch. A genuine compatible mapping/port requires deliberate policy work with `secilc`, `checkpolicy`, compatible public policy mappings, and complete init/HAL validation, or a more suitable vendor/framework base.

## Next

1. Examine donor `product` SELinux directory after product extraction (though it cannot replace missing platform mapping).
2. Obtain compatible public policy mapping source, then only in a separate analysis tree prototype policy compilation; do not modify verified firmware.
3. Finish the FCM/VINTF static audit and seek official AOSP host `checkvintf` for full checks.
