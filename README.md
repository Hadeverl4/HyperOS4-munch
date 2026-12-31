# HyperOS 4 China -> munch (research workspace)

## Current verified project status (2026-11-21, CP-0244; supersedes historical notes below)

**Goal:** Xiaomi.eu-like HyperOS 4 for Redmi K40S / POCO F4 (`munch`): complete Vietnamese, compatible international Xiaomi apps, Google services, CN debloat/ads and nonessential CN service cleanup, with functioning hardware. See `logs/compat-lab/globalization-target.md`.

- Existing PC trial bundle is `test-images-v1` `system/system_ext`, `test-images-v3` `product`, `test-images-v2` `mi_ext` (both v2 AND v3 product images retained), stock munch vendor/odm and test kernel Image 4.19.325. Super static budget 7.024/8.496 GiB. None has been booted; no signed `boot.img` or flashable ROM exists.
- Original APK source audit: **745** donor+stock APK paths, **743** recovered Android package names, 2 non-ZIP filenames, plus **13 protected original stock vendor APKs** and 0 stock ODM APKs. `logs/compat-lab/globalization-triage-v1.{json,md}`: **21 CN app/service debloat review candidates**, **ZERO approved deletions/replacements**. International `MIUISecurityCenter`/`MIUIThemeManager` replacement requires same Xiaomi signer/shared UID plus Android17 compatibility. They currently have no Vietnamese resource configuration.
- Original donor contains Play Store `com.android.vending` (APK folder `GooglePlayServicesUpdater`) and GSF `com.google.android.gsf` (`system_ext`), but the **Google Play services base `com.google.android.gms` is missing from 393 donor APKs**, despite a GmsCore sidecar. Official NikGapps Core ARM64 Android17 ZIP was downloaded and SHA256-verified (SHA256 `bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba`, Nov 19 2026); five nested module ZIPs and six APK signatures verified read-only. See `logs/compat-lab/nikgapps-core-apk-source-audit.md`. **No GApps installer or APK executed, no images changed.**
- Genuine AOSP android17 `checkvintf` **has been compiled and run** on source-derived host staging; stock positive control and patched experimental input produced `COMPATIBLE` offline only. AOSP init-style SELinux compile, EROFS output, kernel static config and super sizing have offline diagnostics, **not boot proof**.
- **QA 62 gates, overall BLOCKED with eight release blockers**, including explicit complete Vietnamese/international-app/CN-debloat acceptance. No phone, flash, bootloader or source firmware changes.

Run offline QA (Python 3.9 must be on PATH):

```powershell
node .\tools\compat-lab\qa-gates.js
```

## Historical offline port status (2026-11-20; superseded)

**BLOCKED - no bootable or flashable ROM exists.** The physical phone has not been modified.

- `work/compat-lab/vintf-staging-v1/`: 83 SHA256-tracked VINTF and property configuration files assembled from Xiaomi17 Android17 framework and munch China vendor for offline inspection.
- `work/compat-lab/vintf-staging-v2/`: **84 SHA256-tracked files**, copying V1 and adding original munch `compatibility_matrix.5.xml`. This matches the vendor target-level at XML level, but does **not** prove Android 17 HAL/kernel compatibility or successful `checkvintf`.
- `work/compat-lab/vintf-staging-v3/`: **84 SHA256-tracked files**, one test-only change versus v2: add KiProject-style VNDK30 declaration alongside VNDK34 in `system_ext/etc/vintf/manifest.xml`. `logs/compat-lab/vintf-v3/framework-device-matrix-audit.md` records declaration-only match. **NOT FLASHABLE**.
- `work/compat-lab/patchset-v1/`: six real KiProject reference files (SELinux mapping 30.0 + dual-ABI VNDK 30 APEX), with `manifest.json`. This is a **NOT_FLASHABLE** research bundle and deliberately contains no installer.
- `work/compat-lab/patchset-v2/`: seven non-flashable source-pinned compatibility files, preferring original munch FCM 5 + original munch VNDK 30 APEX while retaining KiProject's SELinux mapping 30.0 as a research candidate.
- `logs/compat-lab/vndk30-elf-audit.json`: 286 ARM32 and 286 ARM64 VNDK shared libraries parsed and dependency-inventoried.
- `logs/compat-lab/munch-fcm5-kernel-config.md`: 5,274 original kernel Kconfig entries extracted from stock boot; 262 applicable FCM 5 requirements matched, zero mismatches **under static comparison only**.
- `logs/compat-lab/framework-device-matrix-audit.md`: includes separate framework VINTF fragment XML; donor still lacks legacy schedulerservice declaration and VNDK 30 (but allocator is declared), not an official checkvintf result.
- `logs/compat-lab/vndk30-apk-signatures.md`, `donor-vndk34-apk-signer.md`: official Android SDK APK v3 signatures valid, all using the same Xiaomi/MIUI signing certificate.
- `logs/compat-lab/avb-signature-and-key-report.md`, `donor-vndk34-avb-key-comparison.md`: official AOSP AVB signatures and hashtrees valid; donor VNDK 34 and munch VNDK 30 use **different AVB public keys**. Android 17 platform trust remains unknown.
- `logs/compat-lab/schedulerservice-abi-audit.md`, `schedulerservice-symbol-audit.md` and `schedulerservice-symbol-versions.md`: authentic stock munch scheduler HIDL ELF64 dependency check. Under a **theoretical two-library overlay** with genuine Xiaomi17 Android17 Runtime APEX Bionic, 177 undefined symbol names (8 GNU-version qualified) found providers; **runtime linker, SELinux and HAL service activation still unknown**.
- `logs/compat-lab/vintf-static-inventory.md`: preliminary FCM/HAL comparison, **not a real checkvintf run**.
- `logs/compat-lab/FCM5-investigation.md`, `vintf-static-inventory-v2.md`: original munch FCM5 matrix, 4.19 kernel branch, optional HALs and limitations.
- `logs/compat-lab/mapping30-delta.md`: exact CIL differences between original munch SELinux30 mappings and the KiProject reference.
- `logs/compat-lab/mapping30-compiler-comparison.md`: tests original munch vs KiProject mapping30 against Android17 platform with secilc3.11; strict FAIL in both cases (314 vs 316 diagnostics), and `-N` is diagnostic-only.
- `logs/compat-lab/selinux-baseline-differential.md`: **critical stock Android14 control** also gives 203 strict diagnostic blocks under the same ad hoc precompiled CIL test. Donor + stock mapping gives 314; donor + KiProject mapping 316. Do **not** treat these as counts of new vulnerabilities or authoritative CTS failures.
- `work/compat-lab/checkvintf-input-v1/`: 86 SHA256-tracked VINTF v3 and original munch kernel configuration/release inputs, with shipping API 31. Official AOSP `checkvintf` host binary has **not** been run; APEX, ODM and runtime inputs are incomplete.
- `work/compat-lab/aosp-libvintf-src-9a095008eaf2/`: authentic Google AOSP `checkvintf` source, commit `9a095008eaf2b4ac7cb6e9d2da6aeca596f04062`, pinned archive SHA256 `AC50930D20387F3B1124C0ACFDE5AF7FA891F3FDA5D75BBDBBFF4BC65EAE052E`. Its Android host build dependencies must still be resolved; this is source code, not an executable.
- `logs/compat-lab/apex-key-trust-investigation.md`: AOSP specifies different APEX module identities use different payload AVB keys, so VNDK30 vs VNDK34 differing AVB keys are **expected**, not proof of an invalid package. Platform trust/activation remains unknown.
- `logs/compat-lab/checkvintf-cli-contract.md`: pinned AOSP source reads --dirmap before appending --rootdir; use --dirmap /:/stage/root in future offline checkvintf. This is source-only QA, NOT a binary execution.
- `logs/compat-lab/apex-odm-source-inventory.{json,md}`: 73 SHA256-tracked original APEX/CAPEX archives, read-only ZIP directory inventory (not payload/activation), plus full munch ODM EROFS extract (21 files, zero etc/vintf); reverify with `node tools/compat-lab/inventory-apex-odm.js --verify`.
- `logs/compat-lab/scheduling-apex-vintf-audit.md`: original stock and donor scheduling CAPEX ext4 payloads have no /etc/vintf, so missing scheduler HAL remains unresolved; vendor/product and updated APEX payloads remain out of scope.
- `logs/compat-lab/apex-vintf-payload-audit-v1.{json,md}` and `apex-erofs-vintf-audit-v1.{json,md}`: 73/73 source system+system_ext APEX payloads inspected, 72 with no /etc/vintf and one donor virtualizationservice.xml (AIDL KeyMint/avf min-level 202404, NOT scheduler); includes original SHA256 provenance and honest out-of-scope runtime caveats.
- `logs/compat-lab/qa-gates.md`: consolidated repeatable PASS/FAIL/UNKNOWN gates.

Run read-only re-verification:

```powershell
node .\tools\compat-lab\stage-patchset.js --verify
node .\tools\compat-lab\stage-patchset-v2.js --verify
node .\tools\compat-lab\stage-vintf-v3.js --verify
node .\tools\compat-lab\stage-official-checkvintf-input.js --verify
node .\tools\compat-lab\qa-gates.js
```

Historical CP-0186 snapshot: original Xiaomi17 donor had no FCM 5; 84-file research staging added stock munch FCM5. The QA runner then had 47 gates BLOCKED, before genuine AOSP checkvintf was built and run in CP-0193. This is NOT the current count or current tool status; see the CP-0244 summary above. Ad hoc precompiled-CIL `secilc` diagnostics in the original stock Android14 control (203) and the donor mixed cases (314–316) must not be mistaken for authoritative source-policy/CTS failure counts; disabling SELinux enforcing is not acceptable. No signature/hash/static comparison grants flash approval.

Goal: investigate an independent globalized HyperOS port from Xiaomi 17 (pudding) to Redmi K40S / POCO F4 (munch).

## Sources
- Donor recovery: https://bigota.d.miui.com/OS4.0.6.0.XPCCNXM/pudding-ota_full-OS4.0.6.0.XPCCNXM-user-17.0-5d79a7942c.zip
  Expected exact length: 8,499,174,063 bytes (HTTP HEAD, 2026-11-19).
- Target China fastboot: https://bigota.d.miui.com/OS1.0.15.0.ULMCNXM/munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz
  Expected exact length: 6,236,143,171 bytes (HTTP HEAD, 2026-11-19).

## Directory layout
- downloads/: original downloaded archive files. Do not edit or flash them.
- tools/: Android Platform Tools and payload-dumper-go.
- work/: temporary extraction and analysis output.
- logs/: record reports.

## Check download completeness (PowerShell)
```powershell
Get-ChildItem .\downloads | Select Name,Length
```
Expected sizes must match above and archives must pass extraction integrity checks.
For network interruptions, use `resume-downloads.ps1` to resume existing partial archives.

## Safety
NO automatic flash, repartition, bootloader relock, image patching, root hiding, identity spoofing, or security attestation bypass.
Android 17 framework vs Android 14 vendor requires VINTF, SEPolicy, init, kernel and HAL study before any boot image is built.
Never flash Xiaomi 17 partition images onto munch as-is.
Proper Google certification, banking-app compatibility, Wallet and hardware-backed attestation cannot be guaranteed on unlocked ROM ports.

## Faster mirror (verified 2026-11-19 from this PC)
CDNOrg links are now preferred in resume-downloads.ps1. This is an alternate Xiaomi OTA CDN, with exactly the same filenames and expected lengths as BigOTA. On two 4MiB probes both ROMs returned HTTP 206 and the 4MiB SHA-256 prefixes matched locally downloaded BigOTA partial files.
- Xiaomi 17 Recovery expected MD5: 5d79a7942cbaa8b7a9ce0ed188823286
- Redmi K40S Fastboot expected MD5: 2f6342532f8800153457149a77bf82fe
Run verify-roms.ps1 only after downloads are finished. Never run resume-downloads.ps1 concurrently with other downloads writing the same files.

## Verification result (2026-11-20 local)
- Target munch fastboot: expected length 6,236,143,171 bytes; MD5 VERIFIED 2f6342532f8800153457149a77bf82fe.
- Xiaomi 17 donor: the first download had invalid MD5 `ec8b80720228a60149a8b5fd48211214`, but the **clean redownload was verified** at `5d79a7942cbaa8b7a9ce0ed188823286` and is the current source. The corrupt earlier copy was quarantined.
- redownload-donor.ps1 gets a fresh separate file, checks MD5, and only then moves verified output into place; quarantines bad original.
- Fastboot archive file listing: logs/munch_fastboot_files.txt.
- Target critical boot image extraction goes into work/munch, never flashes.
