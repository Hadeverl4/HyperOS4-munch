# Munch schedulerservice: GNU version-aware undefined symbol audit

Offline-only static comparison of stock scheduler HIDL ELFs against donor Xiaomi17 framework and real Android17 Bionic Runtime APEX symbols plus theoretical two-library overlay.

| Stock ELF | Undefined dynamic symbols | Version-qualified undefined | Missing with donor + stock scheduler overlay |
|---|---:|---:|---:|
| android.frameworks.schedulerservice@1.0.so | 146 | 7 | 0 |
| libschedulerservicehidl.so | 31 | 1 | 0 |

## Limitations
- GNU nm version matching is approximate and not a linker relocation, namespace or RTLD runtime test.
- Symbol API may be binary-incompatible even with matching name and GNU version.
- Overlay is theoretical, not installed in Android17 donor or tested on a phone.
- Original donor firmware, munch images and source ELF files remain untouched.
