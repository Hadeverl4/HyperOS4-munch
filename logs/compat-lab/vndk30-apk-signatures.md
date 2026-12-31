# VNDK30 outer APK signatures (official Android SDK apksigner)

Both stock munch and KiProject APEX packages pass apksigner verification at requested Android API 30 and 37 with APK signature scheme v3.
Their signing certificate fingerprints are equal. This **does not** prove Android17 APEX manager trusts the certificate or will activate the APEX.

| Package | API 30 | API 37 | APK v3 | Signing certificate SHA256 |
|---|---|---|---|---|
| munch-stock | True | True | True | c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025 |
| kiproject | True | True | True | c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025 |

## Limitations
- APK signature verification is cryptographic; it does not prove trust by Xiaomi 17 Android 17 APEX manager
- Apex payload AVB signature and APK outer signature are separate security layers
- Android17 runtime activation and linker compatibility remain untested
