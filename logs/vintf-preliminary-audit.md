# Preliminary VINTF/SELinux compatibility audit

Status: **BLOCKED / STATIC ANALYSIS ONLY**. This is NOT a complete libvintf check.

## Firmware properties

| Item | Observed value |
|---|---|
| Donor framework SDK | 37 |
| Donor Android release | 17 |
| Munch vendor build release property | 13 |
| Munch vendor build SDK property | 30 |
| Munch first API level | 31 |
| Munch vendor board platform | kona |
| Munch device manifest target-level | **5** |
| Munch vendor public SELinux version | 30.0 |

## Framework matrices from donor system image

| Matrix file | Declared level | HAL count |
|---|---:|---:|
| compatibility_matrix.202404.xml | 202404 | 84 |
| compatibility_matrix.202504.xml | 202504 | 88 |
| compatibility_matrix.202604.xml | 202604 | 92 |
| compatibility_matrix.7.xml | 7 | 100 |
| compatibility_matrix.8.xml | 8 | 87 |
| compatibility_matrix.device.xml | unspecified | 383 |

- Exact matching framework FCM level 5 in **extracted donor system image**: **NO**.
- Munch vendor declares 118 unique HAL package names across 51 XML manifests/fragments.
- Product/system_ext framework matrices, runtime kernel and device manifests have NOT yet been completely combined by libvintf.
- AOSP VINTF match rules require device shipping FCM target-level to match a framework compatibility matrix of the same level.
- Do not change target-level to a newer number without implementing all relevant HAL/kernel and SELinux requirements; doing so is NOT a safe fix.

## Selected hardware HAL packages declared by munch

- android.hardware.audio
- android.hardware.audio.effect
- android.hardware.biometrics.fingerprint
- android.hardware.bluetooth
- android.hardware.bluetooth.audio
- android.hardware.camera.provider
- android.hardware.gnss
- android.hardware.graphics.allocator
- android.hardware.graphics.composer
- android.hardware.graphics.mapper
- android.hardware.health
- android.hardware.keymaster
- android.hardware.power
- android.hardware.wifi
- android.hardware.wifi.hostapd
- android.hardware.wifi.supplicant
- vendor.xiaomi.hardware.misys

## Required next validations

1. Search donor system_ext and product images for any additional FCM level 5 compatibility matrices; this report only proves absence in donor system.
2. Run a genuine libvintf/checkvintf combination with all framework/device manifests and runtime kernel information before concluding the final boot status.
3. Audit sepolicy public mapping and vendor kernel features against Android 17 expectations.
4. Keep all tests read-only. No build/flash of this direct hybrid until these blockers are resolved.
