# M3 — Android17 first-stage SELinux and AVB public-key bootlab (PC only)

2026-11-21, UTC+07.
**M3 static/source milestone COMPLETE. ROM release BLOCKED / NOT FLASHABLE.**

## New M3 findings

Starting point M2: experimental munch Android boot-v3 layout using Linux 4.19.325 trial kernel v2 and original Android17 generic init CPIO with 24 records. M3 finds new concrete first-stage incompatibilities and builds a single strictly bounded research-only variant restoring public-key resource paths from the original K40S boot, without changing Android17 init or any OEM security configuration.

### Critical SELinux version gap

- Original K40S vendor reports platform sepolicy version **30.0** in its actual vendor/etc/selinux/plat_sepolicy_vers.txt.
- Extracted donor Android17 system/etc/selinux/mapping has **no 30.0.cil**, while original Android14 stock system does contain 30.0.cil.
- Original stock boot generic ramdisk carries 12 SELinux policy/context/library resources absent from the Android17 generic init ramdisk.
- This is a source-level compatibility obstacle to reconcile in platform/vendor policy compilation; it is not proof of a specific bootloop because Android17 can assemble split policies from mounted partitions. **No SELinux disable or old compiled policy transplant was attempted.**
- Original stock boot has a first_stage_ramdisk/system/bin/e2fsck binary absent from Android17 generic init; checking the actual first-stage fsck service path remains necessary.

### Original target GSI AVB public keys

Original munch first_stage_ramdisk/fstab.qcom references three GSI public key paths:
q-gsi.avbpubkey, r-gsi.avbpubkey, s-gsi.avbpubkey. Their 1,032-byte original CPIO files were in the stock boot ramdisk, but not M2 generic Android17 CPIO.

These are **PUBLIC verification keys**, not OEM private signing keys. Copying them does not sign a modified boot image or bypass Android Verified Boot.

Donor Xiaomi17 vendor_boot contains **466 foreign hardware kernel modules**. None was imported into munch. Original munch vendor_boot, DTBO, AVB and fstab remain unchanged.

## PC-only M3 research image

Relative path on connected Windows machine:

    work/compat-lab/firststage-m3/out/boot-v3-A17-with-munch-GSI-PUBKEYS-PC-NOT-FLASH.img

- Android boot header v3 from original munch.
- Kernel v2 Linux 4.19.325, 53,534,736 bytes, SHA256 3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5.
- All **24 source Android17 generic CPIO records preserved byte-for-byte**.
- Added **exactly five original munch newc CPIO records**: two parent dirs and three GSI public key files, keeping all original metadata and bytes. Total **29 CPIO entries**.
- NO Android14 SELinux binary policy, context data, old e2fsck or foreign modules transplanted.
- Output size **55,803,904 bytes**, SHA256 **92b3844968fa26c26714c32d34f04eb1e937429d71add37b775092a66b1f8963**.
- Validated independently by original Node Android boot inspector and a separate Python CPIO/AVB validator.
- The original stock OEM vbmeta digest authenticates the original boot only. The new M3 boot does **NOT** match even when compared as a zero-padded image at the original signed length.
- No source ROM, K40S vendor_boot, vbmeta, DTBO, phone or system security flag changed.

## Exact audit evidence

- logs/compat-lab/m3-firststage-selinux-resource-audit-v1.json
- work/compat-lab/firststage-m3/out/m3-gsi-public-key-boot-research-v1.json
- logs/compat-lab/m3-boot-independent-v3.json
- logs/compat-lab/m3-independent-cpio-publickeys-avb-v1.json
- logs/compat-lab/qa-gates.json

Scripts:
- tools/compat-lab/audit-m3-firststage-policy.js
- tools/compat-lab/build-m3-a17-gsi-pubkeys-lab.py
- tools/compat-lab/verify-m3-public-keys-and-avb.py

QA after M3: **78 gates, 8 hard release blockers, overall BLOCKED.**
M3 SELinux mapping is INCOMPATIBLE_STATIC; M3 public-key lab is PASS_STATIC_ONLY; M3 OEM AVB is EXPECTED_AVB_MISMATCH.

## Failure recovered safely

Initial M3 source-only builder created the research image then failed writing the JSON report because /out is not relative to /src. The code was repaired to safely recognize and verify the existing full image rather than delete or overwrite it, and the rerun produced complete reports. Checkpoints CP-0372 to CP-0374 preserve failure and recovery history. No older M1/M2 outputs were removed.

## M4 next engineering tasks

1. Verify whether an Android17-compatible platform mapping for vendor API 30.0 can be constructed and compiled with A17 platform + K40S vendor CIL using the correct secilc toolchain. Do not blindly copy original Android14 policy or force permissive SELinux.
2. Audit Android17 first-stage init and property/SELinux load ordering against original munch fstab and target vendor userspace. The donor build.prop still contains generic missi values; do not change them without verifying initialization semantics.
3. Investigate actual first-stage mount fsck tooling and required filesystem properties rather than adding old Android14 executables.
4. Reconcile target-specific DTBO charging/thermal JEITA and early-init 26 audio module / 44 stock kernel modules against kernel v2, preserving safety thresholds.
5. Determine a secure and recoverable verified boot strategy before any user-authorized hardware experiment.

**M3 does NOT create a flashable ROM or establish a bootable kernel, Google services runtime or Xiaomi.eu-level translation. No device trial or security bypass has occurred.**
