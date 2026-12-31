# Android 17 pudding + munch China: offline VINTF XML inventory

NOT an official libvintf check. Generated from immutable VINTF staging.

## Device target FCM and matrices

- Munch vendor target-level: **5**.
- Available donor framework levels: (unspecified), 202404, 202504, 202604, 7, 8.
- Matching framework matrix for target-level 5: **MISSING**.
- Unique device HAL package names in staged manifests: 118.

## Package-name-only comparison (incomplete, does not compare HAL versions)

| Matrix | Required HAL names | Not found in staged device manifest | Kernel versions |
|---|---:|---:|---|
| 202404 | 81 | 52 | 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0, 6.6.0 |
| 202504 | 86 | 57 | 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0, 6.12.0 |
| 202604 | 90 | 61 | 6.18.0 |
| 7 | 74 | 35 | 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.10.107, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41, 5.15.41 |
| 8 | 81 | 46 | 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 5.15.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0, 6.1.0 |
| (unspecified) | 297 | 220 |  |
| (unspecified) | 1 | 1 |  |

## Sample missing required HAL names for FCM 7
- android.hardware.authsecret
- android.hardware.automotive.audiocontrol
- android.hardware.automotive.can
- android.hardware.automotive.evs
- android.hardware.automotive.occupant_awareness
- android.hardware.automotive.vehicle
- android.hardware.biometrics.face
- android.hardware.broadcastradio
- android.hardware.confirmationui
- android.hardware.contexthub
- android.hardware.graphics.composer3
- android.hardware.health.storage
- android.hardware.identity
- android.hardware.input.processor
- android.hardware.net.nlinterceptor
- android.hardware.oemlock
- android.hardware.power.stats
- android.hardware.radio.data
- android.hardware.radio.messaging
- android.hardware.radio.modem
- android.hardware.radio.network
- android.hardware.radio.sim
- android.hardware.radio.voice
- android.hardware.rebootescrow
- android.hardware.renderscript
- android.hardware.security.keymint
- android.hardware.security.secureclock
- android.hardware.security.sharedsecret
- android.hardware.soundtrigger3
- android.hardware.tv.cec
- android.hardware.tv.input
- android.hardware.tv.tuner
- android.hardware.usb.gadget
- android.hardware.uwb
- android.hardware.weaver

## Limitations and next gates
- HAL name presence is NOT version/instance/transport compatibility.
- This only tests XML files staged from filesystem archives; HAL fragments in APEXes, ODM and runtime overlays may be absent.
- Generic/optional matrices are not merged according to libvintf rules.
- AOSP checkvintf is required for authoritative VINTF compatibility; no fabricated PASS status.
- Need authentic host checkvintf + complete kernel config and APEX/ODM manifests.
