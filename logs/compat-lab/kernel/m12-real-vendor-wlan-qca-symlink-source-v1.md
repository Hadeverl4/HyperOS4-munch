# M12 authentic K40S vendor EROFS firmware symlink targets — source only

The original vendor_a EROFS contains both FPC/Goodix fingerprint.so libraries and two original HAL service executable inode paths. Executables use compressed EROFS layout 3; ELF DT_NEEDED not extracted here.

Source EROFS directory etc/wifi is complete for this bounded audit (10 children). All six WLAN/MDSP symlink targets were read directly from exact compact inline EROFS inode bytes, without following any target or reading private /persist.

| Original OEM vendor symlink | Exact original target | Source target presence |
|---|---|---|
| firmware/wlan/qca_cld/qca6390/WCNSS_qcom_cfg.ini | /vendor/etc/wifi/qca6390/WCNSS_qcom_cfg.ini | VENDOR_SOURCE_SYMLINK_TARGET_PRESENT |
| firmware/wlan/qca_cld/qca6390/wlan_mac.bin | /mnt/vendor/persist/wlan/wlan_mac.bin | RUNTIME_MOUNT_OUTSIDE_VENDOR_SOURCE_UNINSPECTED |
| firmware/wlan/qca_cld/qca6490/WCNSS_qcom_cfg.ini | /vendor/etc/wifi/qca6490/WCNSS_qcom_cfg.ini | VENDOR_SOURCE_SYMLINK_TARGET_NOT_IN_STOCK_VENDOR |
| firmware/wlan/qca_cld/qca6490/wlan_mac.bin | /mnt/vendor/persist/wlan/wlan_mac.bin | RUNTIME_MOUNT_OUTSIDE_VENDOR_SOURCE_UNINSPECTED |
| firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini | /vendor/etc/wifi/WCNSS_qcom_cfg.ini | VENDOR_SOURCE_SYMLINK_TARGET_NOT_IN_STOCK_VENDOR |
| firmware/wlanmdsp.otaupdate | /data/vendor/firmware/wlanmdsp.mbn | RUNTIME_MOUNT_OUTSIDE_VENDOR_SOURCE_UNINSPECTED |

QCA6390 config link points to an actual vendor/etc/wifi/qca6390/WCNSS_qcom_cfg.ini original inode. QCA6490 config link points to vendor/etc/wifi/qca6490/WCNSS_qcom_cfg.ini, which is NOT present in this complete original source vendor directory; generic WCNSS link also points to a path not present in this vendor image. Does not prove that QCA6490 is present, selected, broken, or that runtime dynamic mount/SKU overlay fails.
Both wlan_mac.bin symlinks target /mnt/vendor/persist/wlan/wlan_mac.bin; this private per-device data was neither accessed nor copied. wlanmdsp.otaupdate targets /data/vendor/firmware/wlanmdsp.mbn; this runtime file was not read.

M11 fingerprint nodes and M10 generic WLAN built-in config do not prove actual hardware driver/HAL/firmware compatibility. NO_FLASH.
