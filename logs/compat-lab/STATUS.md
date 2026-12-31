# HyperOS4-munch compatibility lab - validated status (2026-11-20)

## Scope

Read-only laboratory analysis of Xiaomi 17 / pudding (Android 17) framework + KiProject SELinux 30.0 mappings + Redmi K40S / munch vendor from China stock firmware. **Not a bootable or flashable ROM.**

No flash, erase, bootloader or physical device operations were performed. Original verified firmware and KiProject reference ZIP were not changed.

## SELinux compiler results

| Toolchain | Result |
|---|---|
| Ubuntu secilc 3.5 | Inconclusive - unsupported CIL permissionx kind `nlmsg` |
| Debian secilc 3.8.1 | Inconclusive - unknown policycap `functionfs_seclabel` |
| Debian secilc 3.11, China munch vendor | Strict: **FAIL** (316 neverallow diagnostics); runtime-style `-N`: **PASS** |
| Debian secilc 3.11, KiProject reference vendor substituted | Strict: **FAIL** (316 neverallow diagnostics); runtime-style `-N`: **PASS** |

The two experiments use the same 10 CIL inputs except for the two vendor CIL source files (`vendor_sepolicy.cil` and `plat_pub_versioned.cil`). Platform CIL and KiProject mapping 30.0 are unchanged.

- Normalized strict diagnostic comparison: **316/316 identical neverallow + allow expression combinations**; no China-only or reference-only combination in this input set.
- Both vendors have an identical SHA-256 for `plat_pub_versioned.cil`: `C6C327FAB4B3E365C9329F9DAD1C13185F473D2B31EA84A0E040E5E5FA297361`.
- China `vendor_sepolicy.cil` and reference `vendor_sepolicy.cil` differ. The observed strict conflicts are still identical.
- China strict diagnostic sources: 218 from `plat_sepolicy.cil`, 92 from vendor `plat_pub_versioned.cil`, 5 from `system_ext_sepolicy.cil`, and 1 from `product_sepolicy.cil`.
- Typical conflicts involve `vold`, `apexd`, `vendor_init`, `shell`, `adbd`, and property access. Full raw diagnostic output contains 316 blocks.
- Runtime-like `-N` generates a temporary binary policy. This explicitly **omits neverallow verification**; it is not proof of policy security, hardware compatibility, enforcing runtime, or successful boot.
- Only the selected 10 files were compiled: other ODM or device policy components and runtime environment are not included. Linux `secilc -c 30` was used as a host-only experiment, not validated as the target runtime policy version.

Evidence:
- `logs/compat-lab/debian-3_11/secilc-run.log`
- `logs/compat-lab/reference-vendor-3_11/secilc-run.log`
- `logs/compat-lab/neverallow-triage.json`
- `logs/compat-lab/vendor-differential.md`

## VNDK30 APEX

Extracted read-only from KiProject reference `system_ext_a.img`, using `fsck.erofs`.

- File: `work/compat-lab/com.android.vndk.v30.apex`
- APEX bytes: **114,737,152**
- SHA256: `ACC061023E1DB91FE870A3FBBDFBAFFE165557508A8962EAF8155B8F23C7E0F7`
- ZIP CRC: **PASS**.
- `apex_manifest.pb`: package name **com.android.vndk.v30**, version **1**.
- `apex_payload.img`: **114,651,136** bytes, ext4 superblock magic verified, block size 4096.
- `debugfs` opens `/lib`, `/lib64`, and `/etc` successfully. Both 32-bit and 64-bit VNDK libraries are present in the payload.
- `/etc` includes `llndk.libraries.30.txt`, `vndkcore.libraries.30.txt`, `vndkprivate.libraries.30.txt`.
- This establishes package structure, **not** cryptographic signer trust, ABI completeness, dependency satisfaction or successful APEX mounting.

Evidence: `logs/compat-lab/vndk30-inventory.json`.

## Remaining hard gates

1. **VINTF/FCM:** munch vendor reports target-level 5; donor Android 17 system, system_ext and product have no explicit framework FCM 5 matrix. Official `checkvintf` with complete partitions and runtime kernel data has not been executed.
2. **SELinux:** strict neverallow checks fail with either vendor; only a limited host compilation with `-N` passes. Do not disable SELinux enforcing or remove neverallow rules as a shortcut.
3. **Kernel/HAL:** stock munch ARM64 Linux 4.19.157 and reference KiKernel 4.19.325 are older than branches listed in donor framework FCM 7/8; real HAL and kernel runtime compatibility are not proven.
4. **APEX/ABI:** need verify VNDK 30 dependencies and registration within Xiaomi 17 framework before any binary integration.
5. **Physical testing:** none, no ADB device attached for runtime kernel config. Explicit authorization and full recovery/backup plan required before flash.

## Recommended next implementation

- Obtain authentic host `checkvintf`, gather all manifest and kernel requirements, and run the offline compatibility check.
- Audit strict CIL violation groups against Android platform policy sources; decide which can be reconciled with supported compatibility declarations, without removing security restrictions.
- Inspect VNDK30 `apex_payload.img` ELF architecture and dependency inventory, confirm whether it can coexist with the Android 17 APEX manager.
- Keep prototype work in a separate `work/` tree; continue enforcing checkpoint/handoff on each edit and never alter verified sources.

**Decision:** still **BLOCKED for a bootable ROM**. Study-only compatibility artifacts now exist, but a safe build is not ready.

## Addendum: stock munch FCM 5 and SELinux 30.0 audit (2026-11-20)

- Original verified munch China `system_a.img` supplies framework FCM5 `compatibility_matrix.5.xml` (124662 bytes, SHA256 cd77d0b6e1168e5ac0c9c24aa957e94c0bb7e9bba71c20de14b8b09e2aca8ded). Kernel version families listed include 4.14.180, 4.19.110, 5.4.61. Stock munch 4.19.157 shares the 4.19 family; this is NOT an actual kernel-config PASS.
- `work/compat-lab/vintf-staging-v2/` has the 83-file Android17/munch VINTF staging plus original munch FCM5 as file #84. The V2 matrix has 67 HAL entries (64 distinct HAL package names), all optional. 24 optional names absent from staged device manifests are NOT automatically failures. Complete AOSP `checkvintf` has still not been run.
- All original munch `system_a`, `system_ext_a`, `product_a` EROFS filesystems passed integrity checks, including the full 4.16GB `product_a`. Source and KiProject modified `30.0.cil` mappings differ by +39/-8 system, +96/-0 system_ext and +6/-0 product source lines. Source hashes and exact diffs at `logs/compat-lab/mapping30-delta.md`.
- Against the same Xiaomi17 platform and munch China vendor, **stock munch SELinux 30.0 mapping** results in **314 strict neverallow compiler errors**, `secilc -N` PASS; **KiProject modified 30.0 mapping** results in **316 strict errors**, `-N` PASS. 302 normalized diagnostics common, 12 stock-only and 14 KiProject-only. Neither is a security/boot PASS; see `logs/compat-lab/mapping30-compiler-comparison.md`.
- `node tools/compat-lab/qa-gates.js` verifies **20 offline quality gates** (including mapping SHA256 source provenance), overall remains **BLOCKED**. `work/compat-lab/patchset-v1/` stays `NOT_FLASHABLE` with six reference files and verified SHA256.

### Remaining hard prerequisites

Authentic host `checkvintf` plus complete vendor/APEX/kernel configuration, strict SELinux policy reconciliation, APEX signer/linker tests and safe device-specific kernel/HAL bring-up. None of these is resolved just by adding stock FCM5 XML or using `secilc -N`. No flash, bootloader, erase or on-device changes were performed.

## Latest addendum (CP-0138, 2026-11-20, supersedes outdated earlier QA/signing statements)

- **QA:** 34 replayable offline gates via `node tools/compat-lab/qa-gates.js`, status `BLOCKED`; hash-checked 83 VINTF v1 + 84 VINTF v2 + six-file patchset v1 + seven-file patchset v2. Both patchsets are intentionally non-flashable.
- **Kernel FCM5:** extracted authentic stock munch boot CONFIG_IKCONFIG (5,274 Kconfig entries). The 4.19.157 kernel meets 262 applicable stock FCM5 requirements in a documented *static comparator* with 0 mismatches; AOSP `checkvintf` has not been run and runtime kernel is not tested.
- **VINTF fragment correction:** include both `system/etc/vintf/manifest/*.xml` and `system_ext/etc/vintf/manifest/*.xml`. Donor has `android.hidl.allocator@1.0` in its system_ext fragment. Donor still lacks the stock munch-required `android.frameworks.schedulerservice@1.0` declaration (one of seven HIDL requirements unresolved in offline XML). Two stock Qualcomm XML fragments have invalid leading C-style comments; preserved, with SHA256 recorded in `logs/compat-lab/framework-device-matrix-audit.md`.
- **VNDK30:** stock munch and KiProject APEX archives passed ZIP CRC, 572 total ELF structure reads each (286 ELF32 + 286 ELF64), official Android SDK APK v3 verification at API30 and API37 and original AOSP `avbtool.py` VBMeta RSA + SHA256 hashtree checks; both signed payload keys match their bundled `apex_pubkey`.
- **VNDK34 donor:** official Android SDK APK v3 signature at API37 matches the same Xiaomi/MIUI certificate SHA256 `c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025` also used by both VNDK30 APKs. Original AOSP AVB signature, hashtree and embedded-vs-packaged public key likewise PASS.
- **Important distinction:** Xiaomi17 VNDK34 packaged AVB public key SHA256 `0a8dd0db3ed1b19687248646771a883d9164eda9a9990c74944c27433faf8540` differs from original munch VNDK30 key `d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57`. Outer APK signer identity alone does not establish Android17 APEX trust or runtime activation.
- **SELinux:** strict `secilc` `neverallow` still fails (stock mapping 314, KiProject mapping 316 errors); `-N` linking is only diagnostic, not a security PASS.
- **Next:** finish extraction of original munch `system_a` for schedulerservice ELF dependency audit (process `mwokzu0b-ovy1i8` at last check); obtain trustworthy AOSP host `checkvintf` (official Google CI `otatools.zip` per AOSP docs); validate runtime HAL/APEX/linker, address neverallow without bypassing it. **No bootable or flashable ROM exists.**

## Latest verified progress (CP-0155, 2026-11-20; supersedes previous addendum's status numbers)

- **Latest QA: 40 gates, overall BLOCKED**, via `node tools/compat-lab/qa-gates.js`. All original images remain unchanged; phone was never connected or flashed.
- **Experimental VINTF V3:** `work/compat-lab/vintf-staging-v3/` is 84 SHA256-verified files, exactly one changed file vs V2: `system_ext/etc/vintf/manifest.xml` adds `vendor-ndk version 30` while retaining 34 and unchanged original munch FCM5 matrix. `logs/compat-lab/vintf-v3/framework-device-matrix-audit.md` shows declaration-only VNDK30 match and 1 missing legacy scheduler HIDL requirement. This is **not** an AOSP checkvintf or boot PASS, nor a flashable image.
- **Full source EROFS extractions completed, no processes pending:** stock munch `system_a` 3334 files; Xiaomi17 Android17 `system` 4516 files; donor `com.android.runtime.apex` EROFS also extracted. Full source paths and SHA in `HANDOFF.md`, `logs/compat-lab/donor-runtime-apex-source.json`.
- **Scheduler HIDL ABI research:** stock munch `android.frameworks.schedulerservice@1.0.so` and `libschedulerservicehidl.so` are ELF64 AArch64 and absent from donor. `logs/compat-lab/schedulerservice-abi-audit.md` confirms 17 DT_NEEDED edges; `schedulerservice-symbol-audit.md` and `schedulerservice-symbol-versions.md` inspect 146+31 undefined dynamic symbols, including 7+1 `@LIBC` qualified symbols, with original source SHA256.
- **Potential ABI path:** GNU `nm` on 6 donor framework libraries, 3 genuine Android17 Runtime APEX Bionic libraries and **hypothetical** 2 stock scheduler library overlays finds 0 unresolved symbol *names or GNU versions*. This is **not** a declaration of loadable ABI, compatible relocations or linker namespace, registered HIDL service, SELinux, device runtime or safe ROM.
- **Actual blocking work:** obtain authentic AOSP `checkvintf` host utility and complete APEX/ODM/kernel runtime manifests; resolve 314/316 strict SELinux neverallow compiler errors *without* `-N` production bypass; verify original munch VNDK30 APEX platform key trust and Android17 namespace; confirm scheduler registration/service behavior before creating a real ROM image.

## Latest technical correction and implementation (CP-0166, 2026-11-20; supersedes raw strict SELinux interpretation above)

**Current QA: 45 source-verified gates, six independent release blockers, status BLOCKED. No bootable or flashable ROM.**

1. **Original stock SELinux control:** Exact stock munch Android14 platform, system_ext, product, stock mapping30 and vendor prebuilt CIL combination itself produces **203** strict `secilc 3.11` diagnostic blocks with the same custom compiler command; `-N` links in an ephemeral container. In contrast, hybrid Android17 + munch stock mapping reports **314** and + KiProject mappings **316** strict blocks. Because even native stock CIL fails this custom strict test, these totals cannot directly be interpreted as counts of new security defects or Android CTS violations. The original source-level and CTS neverallow checks remain **NOT RUN**. Details: `logs/compat-lab/selinux-baseline-differential.md`, `baseline-stock-munch-3_11/secilc-run.log`; exact CIL rule name comparisons are affected by changed type attributes.
2. **AOSP authentic host checkvintf source pinned:** `platform/system/libvintf` Google commit `9a095008eaf2b4ac7cb6e9d2da6aeca596f04062`, archive SHA256 `AC50930D20387F3B1124C0ACFDE5AF7FA891F3FDA5D75BBDBBFF4BC65EAE052E`, 154 source files including original `check_vintf.cpp`, `HostFileSystem.cpp`, `Android.bp`. The actual host binary requires AOSP-specific `libvintf`, `libaidlmetadata`, `libhidlmetadata`, etc. **NO genuine host checkvintf binary has been built or run.**
3. **Official checkvintf staging created:** `tools/compat-lab/stage-official-checkvintf-input.js` copied validated VINTF V3 plus real munch kernel release/config into `work/compat-lab/checkvintf-input-v1/`: **86 SHA256-verified inputs**, kernel release 4.19.157, 5274 embedded config entries, original device `ro.product.first_api_level=31`. It has an exact future host command and intentionally records `OFFLINE_STAGING_ONLY_INCOMPLETE_APEX_NOT_CHECKVINTF`. Missing full APEX/ODM/SKU and live-runtime data.
4. **APEX key interpretation corrected:** AOSP explicitly requires different APEX modules to be signed with different AVB payload keys. The different VNDK30 and VNDK34 AVB public keys, while both validly self-signed under their embedded key, are **expected for different module identities**, not proof of untrusted signing. The outstanding question is actual Android17 `apexd` trust and activation. See `logs/compat-lab/apex-key-trust-investigation.md` and official AOSP `https://source.android.com/docs/core/ota/apex`.
5. **Release gates still unresolved:** official `checkvintf`, Android source/CTS SELinux policy compliance, real APEX manager trust and linker namespaces, full HAL/ODM runtime, legacy scheduler service startup/ABI, physical device boot. Do not force boot via disabling SELinux enforcing, spoofing keys, or claiming a VINTF PASS from static XML.

**Reproduction:** `node tools/compat-lab/stage-official-checkvintf-input.js --verify`, `node tools/compat-lab/compare-selinux-baseline.js`, `node tools/compat-lab/qa-gates.js`. All available only on local development PC; original firmware images and handset were not altered.

## Current CLI correction (CP-0168, 2026-11-20; supersedes previous QA totals)

- **46 QA gates, overall BLOCKED, six independent release blockers.** Source archive and all 86 staged VINTF/kernel bytes remain SHA256-verified, no ROM build or phone operations.
- Examined **pinned official AOSP C++ source** rather than trusting the help text: `check_vintf.cpp` computes a local `dirmap` at line 555, only later adds `--rootdir` to `args` at line 581 and checks the earlier local map at line 593. A rootdir-only invocation would not populate that existing local map. This is a source-level inference; **no checkvintf binary was compiled or executed**.
- Corrected future offline command to `--dirmap /:/stage/root`; updated staging generator, existing manifest/README/report metadata, and fail-closed independent QA check. `logs/compat-lab/checkvintf-cli-contract.md` contains exact source evidence. No firmware or staged VINTF/kernel file bytes changed.
- **Next:** authentic AOSP host binary plus APEX/ODM/SKU/runtime source completion, official SELinux source/CTS validation, service startup evidence. Passing a command on incomplete input would still not establish release compatibility.

## Additional immutable source inventory (CP-0171–0173, 2026-11-20)

- Original munch `odm_a.img`: Docker EROFS extraction exit 0 to `work/compat-lab/stock-odm-full/`, **21 files, no `etc/vintf`**. Original image SHA256 `04e813b1d73327cd8cc888f92485145b3a5c1bb0cfb25e0ba78d3df8c88a0653`. This reduces the uncertainty for *this particular stock ODM image*, not SKU/runtime property matching.
- Source-only APEX inventory: **73 SHA256-verified ZIP archives**, donor system 36, donor system_ext 3, stock system 29, stock system_ext 5. `tools/compat-lab/inventory-apex-odm.js --verify` passed; `logs/compat-lab/apex-odm-source-inventory.{json,md}` contain full provenance. **Inner payloads and `apexd_host` activation are not covered.**
- Inspected both genuine `com.android.scheduling.capex` nested `original_apex` ext4 payloads read-only in ephemeral Docker: neither contains `/etc/vintf`. `logs/compat-lab/scheduling-apex-vintf-audit.md` records source hashes and debugfs stderr. Legacy HIDL scheduler is **still unresolved**; do not infer anything about unexamined APEX packages.
- **46 QA gates, six hard release blockers, overall BLOCKED.** Official checkvintf executable, complete APEX/ODM/SKU VINTF runtime dataset and official SELinux source-policy checks remain outstanding; no ROM image or handset modifications.

## Full scoped system/system_ext APEX payload VINTF source inspection (CP-0177–0183, 2026-11-20)

- **47 QA gates, overall BLOCKED with six separate release blockers.** One additional gate checks 73 unmodified APEX archive SHA256 values, 71 original ext4 payload observations, and two verified original donor EROFS payloads. The initial EROFS files were explicitly marked `UNSCANNED` until a separate extraction succeeded. Reports `logs/compat-lab/apex-vintf-payload-audit-v1.{json,md}` and `logs/compat-lab/apex-erofs-vintf-audit-v1.{json,md}`.
- Of 73 **scoped** original system + system_ext APEX/CAPEX packages (donor 39, stock 34), **72 packages lack `/etc/vintf`**, while donor `com.android.virt.apex` contains exactly one valid 367-byte `etc/vintf/virtualizationservice.xml` SHA256 `24fe8c0384583e2ba1cde204ac9083699650ebcd7199884c81cd1b30ce525d76`.
- Original virtualizationservice XML declares framework AIDL `android.hardware.security.keymint` version `3`, fqname `IRemotelyProvisionedComponent/avf`, `min-level=202404`. It **does not** satisfy the missing legacy `android.frameworks.schedulerservice@1.0` declaration, and it is **not** evidence that an AVF service would be activated on munch. The XML currently is **not** injected into the 86-file staging root; correct `apexd_host` activation and full VINTF inputs are still required.
- Each payload was read/hashed only in ephemeral Docker; the EROFS follow-up used `fsck.erofs --extract` and was repeatably verified. No tool compiled or ran actual AOSP `checkvintf`, no device was connected/flashed, and no original firmware, EROFS/super images or staged manifests were changed.
- **Remaining:** inspect any available vendor/product APEX packages and dynamic SKU/ODM variants, source authentic AOSP host `checkvintf` + dependencies, verify actual VINTF/SELinux source-policy CTS/HAL/APEX runtime before any ROM assembly.
