# HyperOS 4 for Redmi K40S / POCO F4 (munch)

An experimental port of Xiaomi HyperOS 4 (Android 17) from the Xiaomi 17 (`pudding`) to the Redmi K40S / POCO F4 (`munch`).

This repository holds the tools, source code, reports and test evidence of the port. **It is not a ROM download**: it contains no firmware, partition images or APKs.

> **Tiếng Việt:** Đây là dự án thử nghiệm đưa HyperOS 4 (Android 17) của Xiaomi 17 lên Redmi K40S / POCO F4. Máy thật đã khởi động và dùng được cơ bản, nhưng camera còn lỗi và máy còn giật. Repo chỉ có công cụ, mã nguồn và báo cáo, **không có file ROM để tải về cài**. Phần lớn báo cáo trong `logs/` viết bằng tiếng Việt.

## Status (8 December 2026)

The current build, **M4**, boots and runs on one real phone. It is not ready for daily use or for other people's phones.

| Area | State |
|---|---|
| Boot to Android 17, SELinux Enforcing | Works |
| Calls, SMS, 4G | Works |
| Wi-Fi, Bluetooth, NFC, GPS | Works |
| Audio, fingerprint | Works |
| Google Play services and Play Store | Works |
| 60 / 90 / 120 Hz display modes | Available |
| Boot HAL for Android 17 | Runs; Android marks the slot as successful through it. The check that it can set the bootloader flag from scratch is still open |
| Camera | **Broken in several modes:** ultrawide distortion, short zoom range, portrait crash, damaged photos and videos |
| Smoothness | **Stutters**, cause not confirmed |
| Self-built kernel (v6) | **Does not boot** |
| Long-term stability, battery life, sleep | Not tested |

"Works" means the owner tried it for about two hours on one phone. Details: [first boot report](logs/compat-lab/m4/p6-m4-first-boot.md).

## What M4 is made of

| Part | Source |
|---|---|
| `system`, `system_ext`, `product`, `mi_ext` | Xiaomi 17 Global `OS4.0.4.0.XPCMIXM`, adapted for munch |
| 32-bit libraries and linker | Xiaomi 17 China `OS4.0.6.0.XPCCNXM`, because the Global build is 64-bit only and the munch vendor still needs 32-bit |
| Boot chain, kernel, `vendor`, `odm` | KiProject HyperOS 4 port for munch, plus the boot HAL from this repository |

The next goal, **M3Base**, replaces the KiProject parts with the stock munch vendor and a self-built kernel. Its images are built and pass the checks on the PC, but it is blocked until the kernel boots.

## Main pieces of work

- **AIDL boot HAL.** Android 17 ignores the old HIDL boot HAL, so the phone never marked its slot as successful and used up boot attempts. A small replacement service fixes that. See [tools/compat-lab/bootctl](tools/compat-lab/bootctl/README.md).
- **32-bit layer.** Puts the 32-bit runtime back into the 64-bit-only Global system: [m4-build-system-gl.py](tools/compat-lab/imgbuild/m4-build-system-gl.py), checked by [p0-lib32-gate.py](tools/compat-lab/m4/p0-lib32-gate.py).
- **Unwinder shim.** Lets old vendor camera libraries handle C++ exceptions next to the Android 17 runtime: [tools/compat-lab/uwshim](tools/compat-lab/uwshim).
- **Compatibility checks on the PC.** Builds of AOSP's own `checkvintf` and `secilc` for Android 17: [checkvintf-a17](tools/compat-lab/checkvintf-a17), [secilc-a17](tools/compat-lab/secilc-a17).
- **Kernel.** LineageOS sm8250 4.19 with munch changes: [tools/compat-lab/kbuild](tools/compat-lab/kbuild).
- **Flash scripts with rollback.** [flash-m4.ps1](tools/compat-lab/m4/flash-m4.ps1) and [flash-munch-base.ps1](tools/compat-lab/m3/flash-munch-base.ps1).

## Repository layout

| Path | Contents |
|---|---|
| `tools/` | Scripts and source code. Most of it is in `tools/compat-lab/` |
| `logs/` | Reports, check results and flash logs. Mostly in Vietnamese |
| `research/` | Data from kernel source research |
| `work/` | Checksums, build reports, kernel patches and configs. The images themselves are not included |
| `downloads/` | Records of where the source files came from |

Reports mention codes such as `CP-0799`. They point to a private work log that is not published.

## Source firmware

These files come from Xiaomi's servers and are not included here. Check the MD5 after downloading.

| Firmware | File | MD5 |
|---|---|---|
| Xiaomi 17 Global | [OS4.0.4.0.XPCMIXM](https://cdnorg.d.miui.com/OS4.0.4.0.XPCMIXM/pudding_global-ota_full-OS4.0.4.0.XPCMIXM-user-17.0-2e9b7e616b.zip) (8.5 GB) | `2e9b7e616bb7ceed8c966414bc9bf8f8` |
| Xiaomi 17 China | [OS4.0.6.0.XPCCNXM](https://cdnorg.d.miui.com/OS4.0.6.0.XPCCNXM/pudding-ota_full-OS4.0.6.0.XPCCNXM-user-17.0-5d79a7942c.zip) (8.5 GB) | `5d79a7942cbaa8b7a9ce0ed188823286` |
| Redmi K40S China | [OS1.0.15.0.ULMCNXM](https://cdnorg.d.miui.com/OS1.0.15.0.ULMCNXM/munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz) (6.2 GB) | `2f6342532f8800153457149a77bf82fe` |

`resume-downloads.ps1` downloads the two China files and `verify-roms.ps1` checks them.

## Working with the tools

The scripts were written for one Windows 11 PC. Expect to adjust paths. They use:

- PowerShell 5.1, Git Bash, Python 3 and Node.js
- Docker, for unpacking and rebuilding EROFS images and for the AOSP tools
- Android NDK r28, only to build the boot HAL
- Android platform-tools, placed in `tools/platform-tools/`

There is no single command that builds the whole port. Each script describes its inputs and outputs at the top, and the reports in `logs/compat-lab/` show the order in which they were used.

## Before you flash anything

- **Do not flash Xiaomi 17 images directly to a Redmi K40S / POCO F4.** They are built for different hardware.
- Flashing can wipe the phone or leave it unable to boot. Back up first, including `persist`, `modemst1` and `modemst2`, which hold the phone's IMEI and calibration data. Never share those files.
- The flash scripts only print what they would do unless you add `-Execute`. They expect the exact images and partition layout of the test phone.
- Do not relock the bootloader with a port installed.
- Play Integrity, Google Wallet and banking apps are not guaranteed to work.

## Next steps

1. Prove that the boot HAL can set the bootloader's success flag by itself.
2. Build kernel v7 with a smaller image and the AOSP compiler, and test it from RAM first.
3. Move to the stock munch vendor (M3Base), then look at the camera and stutter again.

## Credits and legal

- Xiaomi, for HyperOS and the munch kernel source
- The Android Open Source Project
- LineageOS, for the sm8250 kernel
- KiProject, for the HyperOS 4 munch port whose boot chain and vendor M4 currently uses
- TWRP and payload-dumper-go

This is an unofficial hobby project with no connection to Xiaomi or Google. HyperOS, its apps and firmware belong to their owners. Third-party files in this repository keep their own licenses.
