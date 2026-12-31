# Legacy munch schedulerservice on Xiaomi17 Android17 - ELF dependency audit

**STATIC ONLY. No ABI-symbol resolution, HAL registration or runtime boot confirmation.**

- Original munch has two ARM64 HIDL scheduler libraries not present in donor system/lib64:
  - android.frameworks.schedulerservice@1.0.so
  - libschedulerservicehidl.so

| Stock library | Original SHA256 | Direct DT_NEEDED | Missing from donor system/system_ext lib64 by name |
|---|---|---:|---|
| android.frameworks.schedulerservice@1.0.so | 05f820261a11c435b2bd80f1f229ae5e21fbcf95d1528ffa3994dc9328e7c47b | 8 | none |
| libschedulerservicehidl.so | 40d7089c683905bee9f9b7268e1e1d5318a1f300225df3f5d18deb912bbc4dce | 9 | android.frameworks.schedulerservice@1.0.so |

## Interpretation
- Original munch firmware registers android.frameworks.schedulerservice@1.0 in its VINTF framework manifest; donor staging does not.
- Two ELF files provide interface and implementation pieces, but no automatic proof of compatible service startup or dynamic symbols.
- Do not copy original files or add a fake HAL XML declaration to a flashable image until ABI, registration, SELinux and VINTF are tested.

## Limits
- DT_NEEDED library names do not validate ELF symbol versions, ABI compatibility, Android linker namespaces, SELinux, init/service registration or runtime HAL.
- Bionic core libraries may be supplied by other runtime APEXes, not necessarily /system/lib64.
- No firmware source, APEX archive or physical device modified.
