# HyperOS 4 donor vs munch — preliminary dynamic partition budget

This is a *static capacity comparison only*. It is **NOT** a valid bootable/flashable layout.

Target primary group: `qti_dynamic_partitions_a`, maximum 8.496 GiB (9122611200 bytes).

## Partition comparison (logical sizes)

| Partition | munch current GiB | pudding donor GiB |
|---|---:|---:|
| system | 0.653 | 0.910 |
| system_ext | 0.535 | 0.760 |
| product | 3.876 | 4.079 |
| vendor | 1.050 | 0.549 |
| odm | 0.125 | 3.294 |
| mi_ext | 0.000 | 0.160 |

## Illustrative allocation scenarios

| Scenario | Total GiB | Headroom GiB | Fits cap? |
|---|---:|---:|---|
| Stock munch allocation (verified metadata) | 6.239 | 2.257 | Size only |
| Minimal hybrid proposal (UNTESTED) | 6.925 | 1.571 | Size only |
| Same plus donor mi_ext (UNTESTED) | 7.084 | 1.412 | Size only |
| Full donor dynamic set (DO NOT FLASH) | 9.752 | -1.256 | NO |

## Blockers and next checks

- Never transplant donor odm/vendor/bootloader/firmware onto munch: chipset, HAL, DTBO, trustzone and kernel differ.
- Even a size-fitting hybrid needs filesystem extraction, HAL/VINTF/SELinux validation, first-stage mount, dynamic metadata planning, A/B slot and rollback/backup policy.
- HyperOS 4 (Android 17 / API 37) system + target Android 14 vendor compatibility is **unverified**, potentially a fundamental block.
- Xiaomi 17 donor has additional system_dlkm, vendor_dlkm and other partitions missing from target logical partition group; no mapping approved.
- Do not repack / sign / disable AVB / flash until compatibility gates and physical backup plan are met.
