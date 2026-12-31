# Gboard integration preflight â€” candidate staging v5 (PC-only)

- Source: Google-signed com.google.android.inputmethod.latin APK from verified Xiaomi.eu Xiaomi17 HyperOS3 product; SDK36 apksigner verifies v3/v3.1 at Android17 API37.
- TargetSdk 37; minSdk 26; 15 arm64-v8a native .so files; Vietnamese locale resources declared; no sharedUserId string in 808-line manifest XML tree.
- No original donor/stock matching applicationId found in three previously generated APK inventories, and no conflicting Gboard file found in v4 overlay.
- Signed source APK SHA256: 
3099262121a201dcb2ae7e185bee6b2057287a5aeffae4be0e30f537e505e5b3
. Staged copy SHA256: 
3099262121a201dcb2ae7e185bee6b2057287a5aeffae4be0e30f537e505e5b3
.
- Location: work/compat-lab/globalization-v5/overlay-product/
app/LatinImeGoogle/LatinImeGoogle.apk
- Stage changes only one normal product/app APK. No deletion of MIUI security input method or other CN IMEs. No changes to product v4 EROFS, kernel, AVB or phone.

## Limits

This is NOT a validated Android17 package installation, not a bootable/flashable ROM and not permission to distribute Google proprietary APK. Dependencies, default IME selection, Google services runtime, full Vietnamese UI and all existing 8 release blockers require later checks.

Next: compare hash against exact source, check staging manifest and Build Tools 36 signer, then optionally build and re-extract product v5 as separate unsigned offline test image. Do not overwrite v4 or enable forced removal/debloat.
