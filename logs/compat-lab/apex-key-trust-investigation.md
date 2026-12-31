# APEX keys: interpretation of VNDK 30 vs VNDK 34

Status: **cryptographic integrity verified; Android 17 activation and runtime trust NOT verified**.

## Verified on the extracted original images

- The original munch `com.android.vndk.v30.apex` and KiProject reference `com.android.vndk.v30.apex` have a matching bundled AVB public key hash `d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57`.
- The Xiaomi 17 Android 17 `com.android.vndk.v34.apex` bundled AVB public key hash is `0a8dd0db3ed1b19687248646771a883d9164eda9a9990c74944c27433faf8540`, **different from VNDK 30**.
- AOSP `avbtool.py verify_image` independently verified RSA VBMeta signatures and SHA-256 payload hashtrees. Each bundled `apex_pubkey` was compared byte-for-byte with that package's signed VBMeta key.
- Android SDK `apksigner` confirmed outer APK v3 signatures with matching Xiaomi/MIUI APK signing certificate for the VNDK 30 and VNDK 34 packages.
- Local evidence: `logs/compat-lab/avb-signature-and-key-report.json`, `logs/compat-lab/donor-vndk34-avb-key-comparison.json`, `logs/compat-lab/vndk30-apk-signatures.json` and `logs/compat-lab/donor-vndk34-apk-signer.json`.

## Correct interpretation

The AOSP **APEX file format** specification says each APEX uses its **own signing key** for its payload, and the APEX manager uses a public key associated with the relevant APEX module identity. Therefore, **different AVB public keys on two different module names, VNDK30 and VNDK34, are expected; this difference alone is NOT evidence of incompatible or tampered signing**. The outer APK signature and inner AVB payload signature are separate.

Authentic references:
- https://source.android.com/docs/core/ota/apex
- https://android.googlesource.com/platform/system/apex/+/refs/heads/main/docs/README.md

The unanswered question is whether the Android 17 APEX manager on the hypothetical hybrid ROM would **discover, recognize, trust, and activate** the original munch `com.android.vndk.v30.apex` under its own module name and key and set up the required linker namespaces. That cannot be concluded from packaged key hashes, outer APK signer equality, VNDK30 XML declaration, or static ELF matching.

## Safe follow-up

Use the authentic AOSP host tools (`apexd_host`, `checkvintf`, `linkerconfig`) with a complete staged system and APEX metadata, or a non-physical-device disposable Android test environment. Never spoof the AVB key or bypass APEX signature/trust verification as a workaround. This report creates no flashable files and makes no ROM changes.
