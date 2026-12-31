# Stock Redmi K40S kernel config vs authentic FCM5 kernel requirements

Status: **STATIC_CONFIG_PASS (STATIC ONLY, not official checkvintf)**.

- Kernel: `4.19.157-perf-ge7d64d2c1baa`
- Embedded Kconfig entries parsed: 5274
- Same-branch FCM5 kernel fragment count: 8
- Fragments with matching <condition>: 5
- Applicable required config constraints: 262
- Matched constraints: 262
- Mismatched constraints: 0
- Kernel minimum version: met by numeric branch/minor comparison

## Per-fragment condition and constraints

| FCM index | Minimum kernel | Condition | Applies | Required configs | Mismatch count |
|---:|---|---|---|---:|---:|
| 8 | 4.19.110 | none | yes | 251 | 0 |
| 9 | 4.19.110 | yes | no | 0 | 0 |
| 10 | 4.19.110 | yes | yes | 8 | 0 |
| 11 | 4.19.110 | yes | no | 0 | 0 |
| 12 | 4.19.110 | yes | yes | 1 | 0 |
| 13 | 4.19.110 | yes | no | 0 | 0 |
| 14 | 4.19.110 | yes | yes | 1 | 0 |
| 15 | 4.19.110 | yes | yes | 1 | 0 |

## Failing config constraints
- None under the limited static comparator.

## Limitations
- This is a plain XML/Kconfig comparator, not an AOSP libvintf checkvintf implementation.
- Additional framework matrix fragments, runtime kernel FCM level, APEX and device manifest requirements are not evaluated here.
- Matching an embedded boot config is not proof that the device boots, uses that exact kernel, or meets all HAL requirements.
- Kernel version and configs can be modified by downstream vendor patches; verify on actual target before any flash.
