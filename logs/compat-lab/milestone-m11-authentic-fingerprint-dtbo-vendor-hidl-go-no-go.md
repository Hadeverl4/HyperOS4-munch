# M11 major milestone — genuine Munch fingerprint DTBO nodes and vendor HIDL/WLAN source chain

Date: 2026-11-23 (Asia/Ho_Chi_Minh). **OFFLINE AUTHENTIC SOURCE CROSS-LAYER ANALYSIS COMPLETE. Hardware/HAL compatibility NOT verified; ROM NOT FLASHABLE.**

## New independently proven source facts

- The authentic Xiaomi Redmi K40S / POCO F4 stock `dtbo.img` contains **27 DTBO FDT entries**; `munch` stock entry **16**, uniquely tied to board-id `[50,0]`, has matching fingerprint-compatible nodes for **both FPC and Goodix** at `/fragment@118/__overlay__/fingerprint_fpc` and `/fragment@118/__overlay__/fingerprint_goodix`.
- The PC-trial `munch-sm8250-overlay.dtbo` independently has corresponding **two fingerprint nodes** at `/fragment@242/__overlay__/fingerprint_fpc` and `/fragment@242/__overlay__/fingerprint_goodix`. Original and trial each declare `status = "ok"` for both. The raw GPIO phandle **is `0xffffffff` before overlay fixup** in both images, so it is not a physical GPIO provider/probe verification.
- Both image source nodes declare **TLMM GPIO24 for reset** and **GPIO23 for interrupt**, flags `0`, for **each** family. The exact pinned `munch-sm8250.dtsi` source agrees. Their power-supply and pinctrl source also exists but is not proof the correct sensor was physically selected. Both nodes sharing reset/IRQ does **not** prove two physical sensors, that both probes succeed, or that runtime gpio/driver conflicts occur.
- The exact pinned FPC C source `fpc1020_tee.c` recognizes `fpc,fpc1020`; Goodix `gf_spi.c` defines `GF_SPIDEV_NAME = "goodix,fingerprint"`. Kernel trial `CONFIG_FINGERPRINT_FPC=y`, `CONFIG_FINGERPRINT_GOODIX=y`, and trial System.map contain `fpc1020_probe`, `gf_probe`; this establishes compiled code/source matching, **not** original `fpc1540.ko` functional/ABI equivalence.

## Original vendor fingerprint + Wi-Fi HAL/init metadata

- Authentic original `vendor/etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml` declares **`android.hardware.biometrics.fingerprint@2.1::IBiometricsFingerprint/default`**, while original `manifest_fpc.xml` declares the nonstandard FPC extension `com.fingerprints.extension@3.0`. A separate Xiaomi fingerprintextension HAL entry appears **commented out**, not effective just because the comment exists.
- `etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc` starts vendor fingerprint `late_start` class service and refers to `/dev/goodix_fp` and `/sys/bus/platform/devices/soc:fingerprint_fpc/...`. The original stock `init.fpc1540_ko.rc` and `init.gf_spi_ko.rc` each request `insmod` during `post-fs`; old `4.19.157` modules do **not** load as equivalent modules into trial `4.19.325`, irrespective of compiled related drivers.
- Original Wi-Fi manifest declares **`android.hardware.wifi@1.4::IWifi/default`**, and original `android.hardware.wifi@1.0-service.rc` exposes `IWifi` interface versions 1.0–1.4 with the legacy vendor Wi-Fi service. Pinning the original XML/init source is **not** proof of A17 framework compatibility, HAL registration success, firmware availability or QCA 6390/6490 variant selection.
- The examined `logs/vintf/unpacked/munch-vendor` is a **partial extracted metadata directory**; absence of vendor service executables within this directory must not be mistaken for absence from the complete stock vendor partition. This audit did not retrieve or modify private firmware binaries.

## Source reproduction

- `logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json` and matching `.md`: each node path/compatible/status/GPIO cells from authentic DTBO original and PC-trial, original seven vendor `.xml/.rc` SHA256, pinned exact kernel Git blob references, compiled trial kernel SHA and external firmware/HAL unknown flags.
- `node tools/compat-lab/audit-m11-fingerprint-wlan-vendor-chain.js --verify` regenerates both byte-for-byte and fails closed if original DTBO, trial FDT, seven vendor RC/XML sources, pinned kernel source, or report has changed.
- Whole offline `node tools/compat-lab/qa-gates.js`: **102 executed QA gates, 8 original release blockers, overall `BLOCKED`, `explicitlyNotFlashable=true`**. New M11 source matched pins+HIDL `PASS_SOURCE_ONLY`, actual-selected-sensor/firmware/HAL `HARDWARE_NO_GO`. Increasing QA count is **not** an increase in ROM completion percentage.

## Engineering decision and next work

**NO_GO_FINGERPRINT_VARIANT_WLAN_FIRMWARE_AND_HIDL_RUNTIME_UNVERIFIED.** Physical fingerprint sensor variant, actual selected bootloader overlay, platform-device probe, vendor service binary dependencies and HIDL adaptation to Android 17 need independent validation. Wi-Fi QCA6390/6490 board firmware/calibration must be verified before treating generic `CONFIG_QCA_CLD_WLAN=y` as equivalent.

Next prioritize a source-only ABI/linker/manifest audit of Wi-Fi and biometric HAL dependencies, matching OEM vendor firmware paths and hardware-specific drivers; then consider **separately approved minimal read-only** device observations if available. Do not patch original init rc, change pinmux, transplant incompatible KOs, disable SELinux/AVB, modify charging/voltage or flash any image.

**Independent release blockers remain:** M8 battery candidate profile 4.440V OEM vs 4.490V trial (+50mV) and 21 direct JEITA cell differences; 44 stock KO original ABI, 28 unverified init actions, Android 17 VINTF/SELinux/CTS/APEX/first stage and OEM signed AVB. **No host source images, original vendor HAL/RC, kernel, firmware, charging profile or physical phone changed.**
