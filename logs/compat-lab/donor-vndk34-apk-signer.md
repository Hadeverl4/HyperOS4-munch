# Xiaomi17 Android17 VNDK34 APK signer vs stock munch VNDK30

- Android17 donor VNDK34 APK v3 signature: **PASS** with official SDK apksigner at API37.
- Exact Xiaomi/MIUI APK signing certificate SHA256: c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025.
- Signer certificate is **identical** to stock munch and KiProject VNDK30 APK signers.
- This proves certificate identity only, **not** Android17 VNDK30 APEX activation or payload-key trust.

## Limits
- Package source SHA256: e6dce9a41f4709ccc90554609a9d10f9983f3fab7e0acc65ac0871e3e83f182d.
- APEX payload AVB key, linker namespace and runtime remain separately gated.
