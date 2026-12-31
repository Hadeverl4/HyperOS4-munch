# APEX archive + original stock ODM source inventory

**Source-only inventory. NOT a VINTF, APEX activation, ROM or boot PASS.**

| Source partition | ZIP APEX/CAPEX count | Size (MiB) |
|---|---:|---:|
| donor-system | 36 | 350.1 |
| donor-system_ext | 3 | 95.1 |
| stock-system | 29 | 196.7 |
| stock-system_ext | 5 | 283.1 |

Total original APEX/CAPEX archives: **73** (central-directory parsed; full-file SHA256 recorded in JSON).

Original munch ODM image SHA256: `04e813b1d73327cd8cc888f92485145b3a5c1bb0cfb25e0ba78d3df8c88a0653`.
Stock ODM full EROFS extraction: **21 files**, **0 files under etc/vintf/**. Source package is not staged under `root/odm`.

Still missing: per-APEX payload extraction and VINTF fragment discovery, authenticated `apexd_host` activation, donor product/vendor and SKU-dependent properties; kernel/HAL/runtime verification.

Archive integrity + ZIP entry listing is NOT equivalent to payload verification or platform trust. Do not claim Android17 hybrid compatibility, build a flashable ROM or alter the phone.

Re-run read-only source checksum inventory: `node tools/compat-lab/inventory-apex-odm.js --verify`.
