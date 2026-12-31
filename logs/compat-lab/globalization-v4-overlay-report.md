# Experimental v4 globalization source overlay — NOT an image or flashable ROM

Staged official sha256-verified Google Play services base APK (only) and a scoped single-package privileged-permissions XML. Existing donor Play Store, GSF, GmsCore policy sidecar and original certs are not touched.
Added desired initial product property ro.product.locale=vi-VN; system build.prop still zh-CN, mi_ext region still cn; full Vietnamese UX is NOT proven.

## Files

| Relative path in product | Bytes | SHA256 |
|---|---:|---|
| priv-app/PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk | 191214429 | ec44fa4d8f0a304f66f10b281568fa583acf9334bf14557b999740e2290e31d9 |
| etc/permissions/privapp-permissions-gmscore-munch.xml | 27633 | 64fe9ac88ce356bb3cdb147c95d97c1fb2d4540ca83bcdd6ec1a0b96e92e57a8 |
| etc/build.prop | 14070 | 775310ff5c639e4648493105fc5d343ed7fd8f2d47c6426a6c1dcbfa823fcd66 |

GMS requests 377 permissions; filtered XML contains 377 unique requested grant/deny entries (selected from 525 official-source grants). Only target com.google.android.gms is granted.
Do not copy broad Pixel/Nexus sysconfig or overwrite original google.xml/fs-verity certs.
**Unverified:** runtime Play sign-in, exact Android17 privileged classification, Qualcomm HAL interaction, Android locale precedence, full vi UI, app store updates, camera, CTS.
Image v2/v3 and original donor remain unchanged; app not installed and no phone modifications.
