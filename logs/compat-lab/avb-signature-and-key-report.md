# Original munch and KiProject VNDK30 APEX payload AVB verification

AOSP official avbtool verified both VBMeta RSA signatures and SHA256 hashtrees.
Both embedded VBMeta keys match their packaged apex_pubkey bytes exactly.

This is NOT confirmation that Android17 trusts the APEX signer, its APK certificate, or will activate the APEX.

| Check | Munch stock | KiProject |
|---|---|---|
| VBMeta signature | PASS | PASS |
| SHA256 hashtree | PASS | PASS |
| Embedded key equals apex_pubkey | PASS | PASS |
| APK signer trust on Android17 | UNKNOWN | UNKNOWN |
| Android17 APEX activation | UNTESTED | UNTESTED |

## munch-stock

- Payload SHA256: 8948745de8d27cae3fbdf23f6185ae4b6aec680b6a6febf2a2f0eaba1ab59b9e
- Public key SHA256: d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57
- VBMeta offset: 114352128
- Public key bytes: 1032
## kiproject

- Payload SHA256: 11c7af15bb45ee63ace1ff2bc37ec569b3bd67b8a46728630795a200ceefb3ae
- Public key SHA256: d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57
- VBMeta offset: 114642944
- Public key bytes: 1032

## Caveats
- Self-signature and hashtree integrity are verified, but not OS trust of public key.
- Outer APK certificate verification is not performed.
- AOSP Android17 APEX activation and linker namespace compatibility remain untested.
- No source partition, APEX archive, or physical device changed.
