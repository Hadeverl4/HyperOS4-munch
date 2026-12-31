# VNDK30 APEX comparison: original munch vs KiProject

**Structural and cryptographic hash comparison ONLY. No APK/APEX signer verification or runtime tests.**

| Attribute | Munch stock | KiProject |
|---|---|---|
| size | 114446336 | 114737152 |
| payloadBytes | 114360320 | 114651136 |
| apexSHA256 | 11f1adb99e5eb4b5d0f2956bfd7917fb1d82dec695f3c73e794e40db3ed8ae1e | acc061023e1db91fe870a3fbbdfbaffe165557508a8962eaf8155b8f23c7e0f7 |
| pubkeySha256 | d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57 | d6d8ad13076fc78a2f74d2f5ea8f121dbbcdaab10b76dc220b9b335429ffbf57 |
| manifestSha256 | 041b9a73ccf530693ebe82982f9a62fd63d1d487a3985f2b58e78db4d83d5088 | 041b9a73ccf530693ebe82982f9a62fd63d1d487a3985f2b58e78db4d83d5088 |
| payloadSha256 | 8948745de8d27cae3fbdf23f6185ae4b6aec680b6a6febf2a2f0eaba1ab59b9e | 11c7af15bb45ee63ace1ff2bc37ec569b3bd67b8a46728630795a200ceefb3ae |
| archiveEntries | 10 | 10 |

## ELF dependency inventory comparison

| Architecture | Stock | KiProject | Library names shared | DT_NEEDED/SONAME structural differences |
|---|---:|---:|---:|---:|
| lib | 286 | 286 | 286 | 1 |
- lib differing samples: libstagefright_bufferqueue_helper.so
| lib64 | 286 | 286 | 286 | 1 |
- lib64 differing samples: libstagefright_bufferqueue_helper.so

## ZIP archive content equality
- AndroidManifest.xml: DIFFERENT or missing
- META-INF/CERT.RSA: DIFFERENT or missing
- META-INF/CERT.SF: DIFFERENT or missing
- META-INF/MANIFEST.MF: DIFFERENT or missing
- apex_build_info.pb: DIFFERENT or missing
- apex_manifest.pb: identical
- apex_payload.img: DIFFERENT or missing
- apex_pubkey: identical
- assets/NOTICE.html.gz: identical
- resources.arsc: identical

## Limits
- ZIP CRC and payload/ELF structure do not verify AVB payload signatures or APEX APK certificate trust.
- The presence of all VNDK30 library names does not establish linker namespaces or Android17 runtime activation.
- No source ROM, APEX package, or device modified.
