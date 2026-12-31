# V3 VINTF overlay — NOT FLASHABLE

Three VINTF XML files for munch vendor + pudding Android 17 framework. Not a partition image, OTA or installer.

- `system/etc/vintf/compatibility_matrix.5.xml`: unmodified munch FCM5.
- `system_ext/etc/vintf/manifest.xml`: donor manifest plus `vendor-ndk` 30 (from VINTF staging v3).
- `system/etc/vintf/compatibility_matrix.device.xml`: donor device FCM plus `sepolicy-version 30.0` and 15 `<hal>` blocks (15 packages) copied verbatim from the munch device FCM.

## Still blocking
- XML agreement only. SELinux 30.0 mapping/neverallow, VNDK30 APEX activation, HAL runtime and boot are unverified.
- Needs `patchset-v2` (mapping files + VNDK30 APEX) as companion.
- No approval for flashing or modifying the phone.

## Verify
node tools/compat-lab/stage-patchset-vintf-v3.js --verify
