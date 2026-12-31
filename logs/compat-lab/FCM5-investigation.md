# Research gate: restoring munch stock FCM 5 in an Android 17 staging tree

Audit date: 2026-11-20 (Asia/Ho_Chi_Minh).
Status: **STATIC EXPERIMENT ONLY — NOT A PASS FROM AOSP checkvintf.**

## Sources and provenance

- **Stock Redmi K40S / munch China** from verified HyperOS1 Android14 fastboot `super.img`: `/system/etc/vintf/compatibility_matrix.5.xml` has declared `type="framework"` and `level="5"`.
- Source extracted read-only from verified `system_a.img` via `fsck.erofs`. SHA256: `cd77d0b6e1168e5ac0c9c24aa957e94c0bb7e9bba71c20de14b8b09e2aca8ded`. Size 124,662 bytes.
- Stock munch vendor manifest `target-level=5`.
- Stock munch boot image kernel `4.19.157-perf-ge7d64d2c1baa`. FCM 5 matrix declares kernel family minimums 4.14.180, 4.19.110 and 5.4.61. **This is a version-family observation, NOT a kernel-config compatibility PASS.**
- Xiaomi17 HyperOS4 Android17 source framework matrices have 7, 8, 202404, 202504 and 202604, no 5 in the native donor source.
- `work/compat-lab/vintf-staging-v1/` remains intact, 83 source configuration files.
- `work/compat-lab/vintf-staging-v2/` is a **non-flashable** copy of v1 with the original munch `compatibility_matrix.5.xml` as file #84. SHA256 of every staged file is listed in `logs/compat-lab/vintf-staging-v2.json`.

## Static XML inventory

- V2 vendor target-level=5 and matching framework FCM level 5 file exists.
- FCM 5 contains **67 HAL XML entries**, all marked optional, corresponding to **64 unique optional HAL package names**. 24 optional package names do not appear in current staged device manifest data. Their absence by itself is **not a compatibility error** because entries are optional; conversely, matching a package name does not prove version/instance compatibility.
- Donor framework matrix FCM 7 still contains 74 required package names (35 absent by name from staged vendor manifests), but these counts are informational and not merged by libvintf rules.
- The stock FCM 5 matrix is from Android14. It may have been intentionally excluded from Android17 donor builds: **adding it may not establish supported Android17/vendor combinations**. Exact AOSP checkvintf and kernel runtime checks are necessary.

## SELinux 30.0 mapping from original munch

- Stock munch `system`, `system_ext` and `product` partitions were all fully verified with `fsck.erofs`, and all three contain `30.0.cil` mappings. `system` and `system_ext` also contain `30.0.compat.cil`. Stock product `30.0.cil` SHA256: `C8AECBA13B2C97B48675A21E72F87F748D4A7556733C320D5D0D57537F40BA2B`.
- KiProject modified mapping differs from original stock munch:
  - system `30.0.cil`: **39 additions, 8 removals** in text diff.
  - system_ext `30.0.cil`: **96 additions, 0 removals**.
  - product `30.0.cil`: **6 additions, 0 removals**.
- Source files and exact changes at `logs/compat-lab/mapping30-delta.md`, `mapping30-delta.diff` and `mapping30-delta.json`.
- KiProject mapping + Xiaomi17 platform + munch vendor can build a binary with `secilc 3.11 -N` but strict mode fails 316 neverallow diagnostics. Original munch stock mapping + the same platform/vendor also links with `-N`, but strict mode still fails 314 neverallow diagnostics (302 identical diagnostics, 12 stock-only, 14 KiProject-only). See `logs/compat-lab/mapping30-compiler-comparison.md`. **Do not bypass neverallow/security as a production workaround**.

## Next authoritative checks

1. Obtain official AOSP `checkvintf` host binary and run full VINTF match on staged system/system_ext/product/vendor/odm/APEX manifests and target kernel runtime properties.
2. Verify target kernel config and HAL version/instance/transport requirements; stock kernel release is not sufficient.
3. Reconcile strict SELinux `neverallow` conflicts in a separate policy development tree rather than weakening enforcing or security rules.
4. Verify VNDK30 APEX signer, Android17 linker namespace and actual dependency compatibility.
5. Only then consider building a sandbox test image; physical phone operations remain excluded without a separate backup/restore plan and explicit approval.

**Current decision: BLOCKED for building a deployable ROM.** This FCM5 staging is evidence and a reversible experiment, not a flashable fix.
