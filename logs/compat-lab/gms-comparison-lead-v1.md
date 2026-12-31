# GMS signer comparison: matched HyperOS3 China and Android17 source (lead v1)

Verified offline 2026-11-21 (research only, not a ROM integration validation).

- HyperOS3 China Xiaomi17 `product/priv-app/GmsCore/GmsCore.apk`: real Android package `com.google.android.gms`, versionCode **260438035**, version **26.04.38 (260400-867839860)**, minSdk **35**, targetSdk **36**; source EROFS SHA256 **b0e2f9dce1203ea6e99355822e02d8d1671dcec2534566075757e416fcbbc3cc** and APK apksigner PASS. Google APK signer SHA256 **5f2391277b1dbd489000467e4c2fa6af802430080457dce2f618992e9dfb5402**.
- HyperOS3 China Xiaomi17 `product/priv-app/GooglePlayServicesUpdater/GooglePlayServicesUpdater.apk` declares `com.android.vending`, valid APK signer SHA256 **f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83**. This is **25,247 bytes** (package name alone does not mean it is a full Play Store).
- Both signer hashes **match** the corresponding `com.google.android.gms` and `com.android.vending` signers reported in verified Android17 NikGapps Core source: `logs/compat-lab/nikgapps-core-apk-source-audit.md`. Source integrity and common signer are established; version, packaging, privileged permissions, sidecars and Android17 boot-time behavior require additional comparison.
- HyperOS4 CNXM original donor has an Android Platform Services sidecar (`com.google.android.gms.policy_sidecar_aps`) but no base `com.google.android.gms` among 393 APK paths; experimental product v4 has source-pinned GMS additions, not runtime verified. Do not replace or duplicate GMS packages based solely on signer matches.
- Xiaomi.eu HyperOS3 product extraction and audit was still running at the time of this note. No image/phone changes. Preserve all original partitions and do not copy Xiaomi.eu-modified files to the HyperOS4 product without separate provenance/permission checks.

Next: finish EU manifest/signature/locale comparison; determine whether Gboard `LatinImeGoogle.apk` package is genuine `com.google.android.inputmethod.latin` and certificate valid; inspect core Xiaomi components shared UIDs and privilege dependencies; only stage reversible non-flashable changes.
