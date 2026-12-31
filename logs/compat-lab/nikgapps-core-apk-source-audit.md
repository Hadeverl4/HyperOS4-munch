# NikGapps Core Android17 ARM64 nested APK source audit

Original official ZIP SHA256 VERIFIED. No installer scripts executed, no APKs installed, no firmware or images modified.

Source SHA256: bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba. Self-reported Android 17 / arm64-v8a.

| Module | APK | Android package | Target SDK | Signer SHA256 | Signature verified |
|---|---|---|---|---|---|
| GmsCore | ___overlay/GmsCoreOverlay.apk | com.nikgapps.overlay.gmscore | 37 | c8a2e9bccf597c2fb6dc66bee293fc13f2fc47ec77bc6b2b0d52c11f51192ab8 | True |
| GmsCore | ___priv-app___PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk | com.google.android.gms | 36 | 5f2391277b1dbd489000467e4c2fa6af802430080457dce2f618992e9dfb5402 | True |
| GooglePlayStore | ___priv-app___Phonesky/Phonesky.apk | com.android.vending | 36 | f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83 | True |
| GoogleServicesFramework | ___priv-app___GoogleServicesFramework/GoogleServicesFramework.apk | com.google.android.gsf | 37 | 7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053 | True |
| GoogleContactsSyncAdapter | ___app___GoogleContactsSyncAdapter/GoogleContactsSyncAdapter.apk | com.google.android.syncadapters.contacts | 31 | f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83 | True |
| GoogleCalendarSyncAdapter | ___app___GoogleCalendarSyncAdapter/GoogleCalendarSyncAdapter.apk | com.google.android.syncadapters.calendar | 31 | f0fd6c5b410f25cb25c3b53346c8972fae30f8ee7411df910480ad6b2d60db83 | True |

The donor already contains Play Store and GSF, but the full Google Play services base was not identified among 393 donor APKs; do not merge duplicate packages blindly.
APK signature validation proves source APK signing integrity only, not Xiaomi platform privileged trust or Android17 runtime behavior.
Compare package, version, certificate, sharedUID and required permissions for every duplicate before any new non-flashable image build.
