# Android 17 donor vs Redmi K40S vendor: VINTF gate

Local date: 2026-11-20. Status: **BLOCKED pending full libvintf evaluation**. No flash.

## Verified read-only work

- Docker Linux engine: running. Local image: `hyperos4-erofs:local` (Ubuntu 24.04, erofs-utils 1.7.1).
- Xiaomi 17 donor EROFS images: `system`, `system_ext`, `product`, `mi_ext` all passed `fsck.erofs --extract` (exit code 0). See `logs/fsck-erofs-donor.txt`.
- Redmi K40S EROFS images: `vendor_a`, `odm_a` both passed `fsck.erofs --extract` (exit code 0). See `logs/fsck-erofs-munch.txt`.
- Source partitions mapped **read-only**. Config bundles at `logs/vintf/` and parsed files at `logs/vintf/unpacked/`.
- Munch `vendor_a` extracted from known-good Android Sparse super image using SHA256-verified liblp metadata. Not from phone.

## Key incompatibility indicators

| Property | Finding |
|---|---|
| Pudding system OS | Android 17; ro.build.version.sdk=37 |
| Munch vendor release property | ro.vendor.build.version.release=13 |
| Munch vendor SDK property | ro.vendor.build.version.sdk=30 (recorded verbatim; note release and SDK value differ) |
| Munch device manifest | type=device, **target-level=5** |
| Munch vendor public SELinux policy | `plat_sepolicy_vers.txt` = **30.0** |
| Munch vendor HAL packages | 118 distinct package names across 51 manifest XML fragments/files |
| Pudding /system framework matrix levels | **7**, **8**, **202404**, **202504**, **202604**; plus unspecified `compatibility_matrix.device.xml` |
| Pudding /system_ext/etc/vintf/ | `manifest.xml`, `manifest/`; no numbered FCM 5 matrix |
| Pudding /product/etc/vintf/ | `compatibility_matrix.xml`, `manifest/`; generic matrix contents not yet inspected, so no definitive claim about its `level` |

### Why it matters

The official Android VINTF match rules say that a device manifest's shipping FCM version `target-level` must match the framework compatibility matrix's `level`. The stock munch vendor reports **5**, while the audited donor's main framework matrices start at **7**. As-is this is a **strong static compatibility blocker**, not a proven complete `checkvintf` result.

Source: https://source.android.com/docs/core/architecture/vintf/match-rules

Do **NOT** simply alter `target-level=5` to `7` or `8`. A larger target FCM asserts that the device implements the required newer HAL/kernel contract. Changing only a label would misrepresent support and can lead to boot failure.

## Required next steps before any prototype

1. Inspect `/product/etc/vintf/compatibility_matrix.xml` and system_ext manifest content; obtain or build genuine `checkvintf` for a full device/framework check, including kernel runtime and all VINTF fragments.
2. Compare public SELinux version/mapping, init and kernel requirements for Android 17 and the retained munch vendor.
3. If the FCM/HAL gap cannot be bridged by documented compatibility shims, reassess donor/base selection rather than flashing an unsafe hybrid.
4. Plan reversible testing/backups and obtain explicit user approval before any operation on the physical phone.

## Reproducible commands

```powershell
cd "$HOME\Documents\HyperOS4-munch"
docker info --format '{{.OSType}}'
.\tools\audit-vintf.ps1
Get-Content .\logs\vintf-preliminary-audit.md
```
