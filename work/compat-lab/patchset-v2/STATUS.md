# V2 source-tracked HyperOS4 compatibility overlay — NOT FLASHABLE

Original Xiaomi17 Android17 system remains unchanged. This staging contains five KiProject-modified SELinux mapping files, munch stock FCM5 and munch stock VNDK30 APEX.
It is NOT an Android partition image, installable OTA, or confirmed booting ROM. No installer, fastboot script or AVB modification is included.

## Blocking issues
- Strict SELinux neverallow policy compile still fails (316 mapping-reference violations).
- Donor system_ext manifest does not declare VNDK30; signer trust and linker namespaces remain unverified.
- Official libvintf checkvintf has not passed, and complete APEX HAL runtime manifests are missing.
- No on-device boot test and no approval for flashing or modifying the phone.

## Verify
node tools/compat-lab/stage-patchset-v2.js --verify

Data provenance and SHA256 are listed in manifest.json.
