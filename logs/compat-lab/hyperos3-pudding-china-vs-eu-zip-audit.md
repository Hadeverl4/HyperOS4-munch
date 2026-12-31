# Matched Xiaomi 17 HyperOS3 China vs Xiaomi.eu — ZIP inventory

Both original ZIP digests: PASS. Device: pudding; version: OS3.0.319.0.WPCCNXM; Android 16.

| Metric | China | Xiaomi.eu |
| --- | ---: | ---: |
| ZIP file entries | 7 | 80 |
| executable_script_DO_NOT_RUN | 0 | 10 |
| ota_payload | 1 | 0 |
| other | 4 | 19 |
| partition_image | 0 | 51 |
| rom_metadata | 2 | 0 |

Identical paths: 0, identical CRC32+uncompressed length: 0, changed path entries: 0.

Only China (first 30): META-INF/com/android/metadata, META-INF/com/android/metadata.pb, META-INF/com/android/otacert, apex_info.pb, care_map.pb, payload.bin, payload_properties.txt

Only Xiaomi.eu (first 30): META-INF/com/google/android/update-binary, META-INF/com/google/android/updater-script, bin/linux/fastboot, bin/macos/fastboot, bin/windows/AdbWinApi.dll, bin/windows/AdbWinUsbApi.dll, bin/windows/fastboot.exe, images/abl.img, images/aop.img, images/aop_config.img, images/bluetooth.img, images/boot.img, images/countrycode.img, images/cpucp.img, images/cpucp_dtb.img, images/dcp.img, images/devcfg.img, images/dsp.img, images/dtbo.img, images/featenabler.img, images/hyp.img, images/hyp_ac_config.img, images/idmanager.img, images/imagefv.img, images/init_boot.img, images/keymaster.img, images/modem.img, images/modemfirmware.img, images/modemfirmware_ww.img, images/multiimgqti.img

Changed common ZIP paths (first 30): 

## Interpretation

ZIP-level entry differences are NOT evidence of app removals, Vietnamese resource completeness or runtime GMS.
A China OTA may contain payload.bin whereas Xiaomi.eu is packaged as an installer with different layout.
Next: read-only partition-level inventories (APK package IDs, signatures, language resources, permissions, config, services) and compare deltas.
Do not run installers. Do not copy Android16 framework, Settings, SystemUI, or privileged APKs into Android17 CNXM.
