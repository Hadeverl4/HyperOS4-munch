# M12 — authentic stock K40S vendor_a EROFS binary-path / Wi-Fi firmware metadata index

Original stock vendor_a 1,127,686,144 bytes SHA256 8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2. Independent source vendor_a extraction SHA256 8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2. Both EROFS verified. This **lists real EROFS inode entries directly**, not only vendor init/VINTF metadata directory.

## Exact HAL and init paths in original vendor_a
| Expected path | Exists in authentic vendor_a EROFS? | Inode data layout | Size |
|---|---|---|---:|
| bin/hw/android.hardware.biometrics.fingerprint@2.1-service | YES | 3 | 35016 |
| bin/hw/android.hardware.wifi@1.0-service | YES | 3 | 463576 |
| etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc | YES | 2 | 2951 |
| etc/init/android.hardware.wifi@1.0-service.rc | YES | 2 | 448 |
| etc/init/init.fpc1540_ko.rc | YES | 2 | 53 |
| etc/init/init.gf_spi_ko.rc | YES | 2 | 130 |

## Source bounded root scans
| Root | Exists | Entries enumerated | Matching fingerprint/WLAN/firmware names |
|---|---|---:|---:|
| bin/hw | true | 71 | 3 |
| lib64/hw | true | 75 | 2 |
| lib/hw | true | 76 | 2 |
| lib64 | true | 802 | 24 |
| lib | true | 719 | 11 |
| firmware | true | 571 | 17 |
| firmware_mnt | true | 0 | 0 |
| bt_firmware | true | 0 | 0 |
| etc/firmware | false | 0 | 0 |
| etc/wifi | true | 10 | 10 |
| etc/init | true | 148 | 8 |

### bin/hw
- bin/hw/android.hardware.biometrics.fingerprint@2.1-service (file, 35016 bytes, layout=3)
- bin/hw/android.hardware.wifi@1.0-service (file, 463576 bytes, layout=3)
- bin/hw/vendor.xiaomi.cit.wifi@1.0-service (file, 408008 bytes, layout=3)

### lib64/hw
- lib64/hw/fingerprint.fpc.so (file, 409936 bytes, layout=3)
- lib64/hw/fingerprint.goodix.so (file, 30832 bytes, layout=3)

### lib/hw
- lib/hw/fingerprint.fpc.so (file, 297056 bytes, layout=3)
- lib/hw/fingerprint.goodix.so (file, 20864 bytes, layout=3)

### lib64
- lib64/libcld80211.so (file, 19688 bytes, layout=3)
- lib64/libgoodixhwfingerprint.so (file, 20904 bytes, layout=3)
- lib64/libGPreqcancel_svc.so (file, 24144 bytes, layout=3)
- lib64/libGPreqcancel.so (file, 20024 bytes, layout=3)
- lib64/libkeystore-engine-wifi-hidl.so (file, 20712 bytes, layout=3)
- lib64/libkeystore-wifi-hidl.so (file, 15920 bytes, layout=3)
- lib64/liblowi_wifihal.so (file, 218240 bytes, layout=3)
- lib64/libwifi-hal-ctrl.so (file, 11320 bytes, layout=3)
- lib64/libwifi-hal-qcom.so (file, 450648 bytes, layout=3)
- lib64/libwifi-hal.so (file, 460800 bytes, layout=3)
- lib64/libxtwifi_server_protocol_uri_v3.so (file, 876816 bytes, layout=3)
- lib64/libxtwifi_server_protocol.so (file, 624704 bytes, layout=3)
- lib64/vendor.qti.hardware.data.iwlan@1.0.so (file, 214288 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.hostapd@1.0.so (file, 141776 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.hostapd@1.1.so (file, 155680 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.hostapd@1.2.so (file, 117784 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.keystore@1.0.so (file, 76856 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.supplicant@2.0.so (file, 592328 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.supplicant@2.1.so (file, 165584 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.supplicant@2.2.so (file, 179528 bytes, layout=3)
- lib64/vendor.qti.hardware.wifi.wifilearner@1.0.so (file, 85600 bytes, layout=3)
- lib64/vendor.qti.hardware.wifidisplaysession@1.0.so (file, 856224 bytes, layout=3)
- lib64/vendor.xiaomi.cit.wifi@1.0.so (file, 141736 bytes, layout=3)
- lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so (file, 76120 bytes, layout=3)

### lib
- lib/libcld80211.so (file, 10300 bytes, layout=3)
- lib/libgoodixhwfingerprint.so (file, 13456 bytes, layout=3)
- lib/libGPreqcancel_svc.so (file, 13944 bytes, layout=3)
- lib/libGPreqcancel.so (file, 13352 bytes, layout=3)
- lib/liblowi_wifihal.so (file, 115948 bytes, layout=3)
- lib/libwifi-hal-ctrl.so (file, 6268 bytes, layout=2)
- lib/libwifi-hal-qcom.so (file, 258584 bytes, layout=3)
- lib/libxtwifi_server_protocol_uri_v3.so (file, 611704 bytes, layout=3)
- lib/libxtwifi_server_protocol.so (file, 429764 bytes, layout=3)
- lib/vendor.qti.hardware.wifidisplaysession@1.0.so (file, 504460 bytes, layout=3)
- lib/vendor.qti.hardware.wifidisplaysessionl@1.0-halimpl.so (file, 42732 bytes, layout=3)

### firmware
- firmware/168_fingerprintRecord_RTP.bin (file, 735 bytes, layout=2)
- firmware/fingerprint_record_rtp.bin (file, 735 bytes, layout=2)
- firmware/keyboard_clicky_down_rtp.bin (file, 998 bytes, layout=2)
- firmware/keyboard_clicky_up_rtp.bin (file, 242 bytes, layout=2)
- firmware/keyboard_linear_down_rtp.bin (file, 359 bytes, layout=2)
- firmware/keyboard_linear_up_rtp.bin (file, 500 bytes, layout=2)
- firmware/vibrator_firmware_aidl/168_fingerprintRecord_RTP.bin (file, 735 bytes, layout=2)
- firmware/wlan (directory, 46 bytes, layout=2)
- firmware/wlan/qca_cld (directory, 95 bytes, layout=2)
- firmware/wlan/qca_cld/qca6390 (directory, 81 bytes, layout=2)
- firmware/wlan/qca_cld/qca6390/WCNSS_qcom_cfg.ini (symlink, 43 bytes, layout=2)
- firmware/wlan/qca_cld/qca6390/wlan_mac.bin (symlink, 37 bytes, layout=2)
- firmware/wlan/qca_cld/qca6490 (directory, 81 bytes, layout=2)
- firmware/wlan/qca_cld/qca6490/WCNSS_qcom_cfg.ini (symlink, 43 bytes, layout=2)
- firmware/wlan/qca_cld/qca6490/wlan_mac.bin (symlink, 37 bytes, layout=2)
- firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini (symlink, 35 bytes, layout=2)
- firmware/wlanmdsp.otaupdate (symlink, 34 bytes, layout=2)

### etc/wifi
- etc/wifi/aoa_cldb_falcon.bin (file, 839856 bytes, layout=3)
- etc/wifi/aoa_cldb_swl14.bin (file, 839856 bytes, layout=3)
- etc/wifi/fstman.ini (file, 394 bytes, layout=2)
- etc/wifi/icm.conf (file, 2897 bytes, layout=2)
- etc/wifi/p2p_supplicant_overlay.conf (file, 97 bytes, layout=2)
- etc/wifi/passpointProfile.conf (file, 4760 bytes, layout=3)
- etc/wifi/qca6390 (directory, 57 bytes, layout=2)
- etc/wifi/qca6390/WCNSS_qcom_cfg.ini (file, 11955 bytes, layout=3)
- etc/wifi/wpa_supplicant_overlay.conf (file, 203 bytes, layout=2)
- etc/wifi/wpa_supplicant.conf (file, 142 bytes, layout=2)

### etc/init
- etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc (file, 2951 bytes, layout=2)
- etc/init/android.hardware.wifi.supplicant-service.rc (file, 1025 bytes, layout=2)
- etc/init/android.hardware.wifi@1.0-service.rc (file, 448 bytes, layout=2)
- etc/init/com.qualcomm.qti.wifidisplayhal@1.0-service.rc (file, 288 bytes, layout=2)
- etc/init/init.fpc1540_ko.rc (file, 53 bytes, layout=2)
- etc/init/vendor.qti.hardware.wifi.wifilearner@1.0-service.rc (file, 421 bytes, layout=2)
- etc/init/vendor.xiaomi.cit.wifi@1.0-service.rc (file, 146 bytes, layout=2)
- etc/init/wlanramdumpcollector.rc (file, 135 bytes, layout=2)


A real EROFS inode and file-size path **proves image presence**, not that a compressed file was decompressed, the ELF NEEDED/ABI is satisfiable on Android17, Wi-Fi firmware calibration matches hardware, a HAL service starts or an old KO can load.

No source vendor image, DTBO, boot, SELinux, device or phone modification, and no flashing.
