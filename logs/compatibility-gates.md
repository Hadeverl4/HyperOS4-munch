# Reproducible static compatibility gates - Xiaomi 17 to munch

**This report is NOT a real checkvintf or SELinux compilation result.** All input config files are extracted from verified stock firmware, and the images were not modified.

| Gate | Observed evidence | Status |
|---|---|---|
| Donor/target files | 4 donor EROFS + 2 target EROFS images passed fsck.erofs; original ZIP/TGZ passed MD5 | PASS (integrity) |
| Munch vendor target FCM | `5` in /vendor/etc/vintf/manifest.xml | OBSERVED |
| Donor framework FCM level 5 | Matching explicit `level` in system, system_ext, product matrices: NO | BLOCKER: ABSENT |
| Target Linux kernel | `4.19.157-perf-ge7d64d2c1baa` | OBSERVED |
| FCM 7 explicit kernel versions | 5.10.107, 5.15.41 | BLOCKER for naive target-level upgrade to 7 |
| Vendor SELinux platform policy | `30.0` | OBSERVED |
| Matching donor `30.0.cil` SELinux mapping | Not found in system/system_ext/product | BLOCKER: ABSENT |
| Full libvintf/checkvintf | Not executed; AOSP host tool not installed and full kernel runtime data unavailable | UNKNOWN |
| Actual boot, camera, modem, audio, NFC | Not tested on physical munch | UNKNOWN |

## Framework VINTF matrix inventory

| Partition | Matrix | type | level | HAL declarations | kernel versions |
|---|---|---|---:|---:|---|
| pudding-system | `compatibility_matrix.202404.xml` | framework | 202404 | 84 | 6.6.0 |
| pudding-system | `compatibility_matrix.202504.xml` | framework | 202504 | 88 | 6.12.0 |
| pudding-system | `compatibility_matrix.202604.xml` | framework | 202604 | 92 | 6.18.0 |
| pudding-system | `compatibility_matrix.7.xml` | framework | 7 | 100 | 5.10.107, 5.15.41 |
| pudding-system | `compatibility_matrix.8.xml` | framework | 8 | 87 | 5.15.0, 6.1.0 |
| pudding-system | `compatibility_matrix.device.xml` | framework | (unspecified) | 383 | - |
| pudding-product | `compatibility_matrix.xml` | framework | (unspecified) | 1 | - |

## SELinux mapping inventory
- pudding-system: mapping directories = 1; has `30.0.cil` = False
- pudding-system_ext: mapping directories = 1; has `30.0.cil` = False
- pudding-product: mapping directories = 1; has `30.0.cil` = False

## XML parse issues

- No parser exceptions in framework compatibility matrix XML files.

## Remaining requirements

1. Obtain trusted official AOSP checkvintf and assemble full VINTF inputs; the absence of required matrix already blocks direct hybrid and is NOT automatically fixed by changing vendor target-level.
2. Validate Android 17 platform sepolicy against vendor 30.0 with legitimate mapping and secilc, without disabling enforcing.
3. Resolve kernel and HAL expectations with a suitable Android 17-compatible munch vendor/kernel base or re-evaluate system donor choice.
4. No flash or bootloader operations until an actual safe boot candidate is developed and user explicitly approves testing.

Sources: https://source.android.com/docs/core/architecture/vintf/match-rules ; https://source.android.com/docs/security/features/selinux/build
