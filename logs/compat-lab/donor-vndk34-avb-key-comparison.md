# Xiaomi17 Android17 VNDK34 AVB key compared with munch stock VNDK30

- Authentic AOSP avbtool signature: **PASS**
- SHA256 hashtree: **PASS**
- VNDK34 packaged apex_pubkey equals signed VBMeta public key: **PASS**
- Same packaged AVB key as munch stock VNDK30: **False**
- VNDK34 SHA256: e6dce9a41f4709ccc90554609a9d10f9983f3fab7e0acc65ac0871e3e83f182d
- VNDK34 apex_pubkey SHA256: 0a8dd0db3ed1b19687248646771a883d9164eda9a9990c74944c27433faf8540
- Munch VNDK30 apex_pubkey SHA256: d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57

## Remaining unknown
AOSP libvintf validation, Android17 APEX manager trust/activation, APEX namespace linking and SELinux neverallow remain unverified or failed.

## Caveats
- Independent AVB signature and hashtree valid under embedded key is not OS trust proof.
- Comparing VNDK34 and VNDK30 APEX packaged keys is not APEX manager runtime validation.
- APEX APK signing certificate validated separately by Android SDK apksigner.
- No firmware sources, APEX packages, or device partitions were changed.
