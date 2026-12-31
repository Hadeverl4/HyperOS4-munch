# Gboard Xiaomi.eu HyperOS3 — APK signature verification correction
Date 2026-11-21. Read-only, not installed or staged into Android17 ROM.

## Finding
- Exact APK from SHA256-verified Xiaomi.eu pudding HyperOS3 Android16 product EROFS: work/compat-lab/hyperos3-ref/selected-apks-v1/eu/app/LatinImeGoogle/LatinImeGoogle.apk (81,035,948 bytes).
- aapt2 dump badging package: com.google.android.inputmethod.latin.
- Old Debian apksigner in Docker hyperos4-apk:local fails for this APK because it does not recognize all modern signing features. This failure must not be treated as proof of corruption.
- Independent SDK Build Tools 36.0.0 verification: apksigner.bat verify --verbose --print-certs --min-sdk-version 37 returned exit 0, Verifies, v1=false, v2=false, v3=true, v3.1=true, SourceStamp verified=true.
- Effective signer for min SDK 33+ certificate SHA256: 7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053.
- Older signer for SDK24-32 SHA256: f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83.
- Two Google signing certificates reflect APK signing key rotation / SDK-specific signer selection; compatibility cannot be inferred solely from cert equality.
- This proves source APK signing integrity for Android17 target API37, NOT that keyboard works in the HyperOS4 port. No image or phone was modified.

## Corrective next steps
1. The running targeted audit tools/compat-lab/audit-hyperos3-target-apks.py uses old Docker apksigner and will report a FALSE NEGATIVE for Gboard. After it exits, produce a distinct v2 signing report using Windows SDK Build Tools 36.0.0 for all candidate extracted APKs, especially Gboard; do not silently rewrite the v1 source report.
2. Audit Gboard manifest, permissions and libraries against Android17 donor and source images before creating any reversible trial staging.
3. Do not transplant whole Xiaomi.eu Android16 system app trees, enable insecure settings or claim ROM flash safety.

Original EU ZIP and image SHA256 references are in hyperos3-pudding-china-vs-eu-zip-audit and hyperos3-eu-partitions-v1.