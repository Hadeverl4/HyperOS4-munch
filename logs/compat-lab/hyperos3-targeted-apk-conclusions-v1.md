# HyperOS3 China vs Xiaomi.eu: targeted product APK audit — verified read-only conclusions

Audit date: 2026-11-21. Original Xiaomi17 HyperOS3 partition images SHA256 checked; both EROFS filesystems extracted into isolated Docker temporary directories; temporary extraction removed on process exit (0). Exactly 17 entries in work/compat-lab/hyperos3-ref/selected-apks-v1/targeted-apk-audit-v1.json; includes 1 missing-folder observation. Each exported APK has SHA256. Zero ROM image changes and no phone modifications.

## Concrete findings

1. China product: Chinese IMEs are com.sohu.inputmethod.sogou.xiaomi, com.baidu.input_mi, com.iflytek.inputmethod.miui (all apksigner PASS under legacy tool). MIUI security input method com.miui.securityinputmethod is separate and should NOT be accidentally removed when considering optional CN keyboards.
2. China product GmsCore includes actual com.google.android.gms (SDK36; signer Google 5f2391277b1dbd489000467e4c2fa6af802430080457dce2f618992e9dfb5402), plus com.google.android.gms.policy_sidecar_aps; China Play Store folder package com.android.vending but only ~25KB updater stub. GMS base DOES NOT exist in HOS4 CNXM original product inventory, despite HOS4 sidecar; distinct product/Android versions.
3. EU product Gboard app/LatinImeGoogle.apk is com.google.android.inputmethod.latin, targetSdk37, declares Vietnamese resources. Docker old apksigner reports false negative; independent Windows Android SDK Build Tools 36 apksigner verify --min-sdk-version 37 passes v3, v3.1 and SourceStamp (see gboard-android17-signer-verification-v1.md). This is source identity/signature evidence only; runtime and integration not tested.
4. EU product includes full Phonesky com.android.vending, GmsCore com.google.android.gms, sidecar, contacts sync com.google.android.syncadapters.contacts, SecurityCenter com.miui.securitycenter and ThemeManager com.android.thememanager. All except Gboard pass the old APK signature tool; modern APK tool required to normalize Gboard.
5. EU SecurityCenter and ThemeManager signers reported by legacy apksigner = **f87bd41b5bf1d78023a823b29a40e08ad3d90e7570c96f01d6a804b47245e869**; donor CNXM/China standard Xiaomi signer = **c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025**. **Different signer → do not transplant EU core APKs into CNXM ROM**, particularly with Xiaomi shared UIDs or signature permissions. Xiaomi.eu ROM as a whole may be consistently re-signed; that is not grounds for cross-ROM swapping. EU APK locales list includes vi, original HyperOS4 core donor lacks vi resource configuration.
6. No GoogleServicesFramework APK was found in selected EU **product/priv-app** folder. This does **not** mean GSF is absent elsewhere (e.g. system_ext).
7. These are Android16 source artifacts, not Android17-compatible installation proofs; do not use as an Android17 replacement without version/manifest/permissions/ELF checks and device QA.

## Next

- Produce separate modern Android SDK Build Tools 36 signing check report for all exported APKs, with min SDK37 and effective SDK33+ signer.
- Audit exact sharedUserId and privileged permissions for EU SecurityCenter/ThemeManager vs Android17 donor, and Gboard native split/config dependencies.
- Build a reversible, source-pinned non-flashable Gboard proof-of-concept ONLY if it can be integrated without modifying core platform signing/AVB or duplicating apps; don't delete CN services before dependencies are proven.
- Release QA stays BLOCKED with 8 existing blockers.
