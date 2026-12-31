# Kernel and framework compatibility matrix comparison

Audit date: 2026-11-20. Source: original verified firmware files; no phone connection or flash.

## Target (Redmi K40S / munch)

- Stock boot.img: Android Boot header v3, ARM64 uncompressed kernel Image, length 50,628,624 bytes.
- Kernel release embedded in the image: **4.19.157-perf-ge7d64d2c1baa**.
- Kernel byte SHA256: `0bf255315335d8897fe92681929df4f76c97fd50f0dd501a6cda9b863d43f2c9`.
- Target vendor manifest `target-level=5`.
- Full runtime kernel config and device tree were **not evaluated**.

## Donor Xiaomi 17: framework compatibility matrix kernel stanzas

| Framework matrix | FCM level | Version(s) explicitly listed in kernel stanzas |
|---|---|---|
| compatibility_matrix.7.xml | 7 | 5.10.107, 5.15.41 |
| compatibility_matrix.8.xml | 8 | 5.15.0, 6.1.0 |
| compatibility_matrix.202404.xml | 202404 | 6.6.0 |
| compatibility_matrix.202504.xml | 202504 | 6.12.0 |
| compatibility_matrix.202604.xml | 202604 | 6.18.0 |

Observed donor matrix files do **not** include FCM level 5 in `/system/etc/vintf`.

**Finding:** Simply changing munch's device manifest from `target-level=5` to 7 or 8 would be unjustified: the kernel family 4.19 is older than the kernel versions required by those newer FCM files, regardless of additional HAL and SELinux compatibility issues.

This is a **static warning** only. libvintf may combine multiple matrices and kernel FCM rules; do not claim a formal result without an actual `checkvintf` invocation supplied with the complete framework/device manifests and kernel runtime information.

## Next

1. Audit `/product/etc/vintf/compatibility_matrix.xml` for missing FCM levels.
2. Obtain a trustworthy host `checkvintf` binary from AOSP otatools or build libvintf with Android's build system; Ubuntu apt search did not provide `checkvintf`.
3. Run a full combined VINTF check with vendor, odm, system, system_ext, product and kernel config; do not alter the donor or target images.
4. If no compatible FCM is available, investigate older donor/framework base or a nontrivial bring-up of newer kernel/vendor.
