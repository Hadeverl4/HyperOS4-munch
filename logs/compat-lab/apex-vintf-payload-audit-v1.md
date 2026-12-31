# APEX payload VINTF source-only audit

This does not test APEX activation, VINTF compatibility, bootability, linker ABI, or platform trust.

| Source | APEX payloads | With XML | XML files | No etc/vintf | Unscanned |
|---|---:|---:|---:|---:|---:|
| donor-system | 36 | 0 | 0 | 34 | 2 |
| donor-system_ext | 3 | 0 | 0 | 3 | 0 |
| stock-system | 29 | 0 | 0 | 29 | 0 |
| stock-system_ext | 5 | 0 | 0 | 5 | 0 |

Source archives audited: 73; XML files: 0; unsupported/unscanned: 2.
All input APEX SHA256, extracted payload SHA256 and discovered XML SHA256 are in the JSON report.
Payloads are extracted only to ephemeral container disk; never installed, mounted or staged.

## Discovered XML fragments

No VINTF XML found in scanned APEX payloads.

## Still unknown

Official AOSP checkvintf, apexd_host activation, dynamic OEM SKU, kernel runtime, HAL registration and SELinux CTS are not tested.
Only donor/stock system and system_ext archives already inventoried are in scope; other partitions, updated APEX and runtime overrides not covered.
Do not flash. No ROM artifact has been produced.
