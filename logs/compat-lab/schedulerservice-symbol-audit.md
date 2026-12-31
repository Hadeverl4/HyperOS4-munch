# Legacy scheduler: static dynamic symbol name audit vs Xiaomi17 Android17

This checks symbol names only; it is NOT an Android linker/ABI/runtime compatibility test.

| Original stock ELF | Undefined dynamic symbols | Missing after scheduler overlay BEFORE Bionic | Missing after overlay INCLUDING Bionic |
|---|---:|---:|---:|
| android.frameworks.schedulerservice@1.0.so | 146 | 7 | 0 |
| libschedulerservicehidl.so | 31 | 1 | 0 |

## Inspected donor direct DT_NEEDED providers
- libc++.so => 2335 names, sha256 cb118e98c74d3454858921123b9b51ba13df9cad7dfa141dd892c453661a4d78
- libcutils.so => 129 names, sha256 09ea7e79326ee62d7a35a14703456f2285b805dd3854ab35e489415dafb7fa32
- libhidlbase.so => 1037 names, sha256 d9f3447e3cfea742ac8eeb58eac5eb8f7646613d6882f109de029224122fcd7f
- liblog.so => 64 names, sha256 601494f5b7a4d282eed1effadf8b40097b4182298de7e0bbc6a7ec69bda5667d
- libmediautils.so => 466 names, sha256 208eb697aafedb39128e07ebcb1d5a5c18fe8009fa5dd490a4c07c500971bb15
- libutils.so => 365 names, sha256 6bc35b75712c4fd262dd4fa2c297de532ad5f0ef0d7ecd3f5f3fa479abdbba57

## Authentic Android17 Runtime APEX Bionic providers
- libc.so => 1474 names, sha256 b963b539545b64aa8fbcaed3228d04bcb6466bfd47055aa16e4ccdcadfdc461e
- libm.so => 286 names, sha256 646b2a1cab7cb7b035df3fe9f7beee11ab22d5e6bd6dc7d66e96e2429a05586e
- libdl.so => 16 names, sha256 9805c2a013d994bdefc1c124027c53de81060afc901d2188b6eafdf6783140d4

## Missing symbols after hypothetical overlay: android.frameworks.schedulerservice@1.0.so

## Missing symbols after hypothetical overlay: libschedulerservicehidl.so

## Limitations
- Undefined dynamic-symbol comparison by base name ignores symbol versions, relocation types and symbol namespaces.
- Only directly DT_NEEDED donor system/system_ext and genuine Android17 Runtime APEX Bionic libraries examined; other APEXes omitted.
- Stock HIDL libraries are never loaded or executed and no production port/flash files produced.
- Missing from inspected provider pool is not proof of unresolved runtime symbol because other APEXes can supply symbols.
