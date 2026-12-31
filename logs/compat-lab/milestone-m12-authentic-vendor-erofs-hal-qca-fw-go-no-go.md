# M12 major milestone — original Redmi K40S vendor_a EROFS HAL binaries and WLAN QCA firmware source verification

Date: 2026-11-23 Asia/Ho_Chi_Minh. **MAJOR AUTHENTIC SOURCE IMAGE MILESTONE DONE; no actual Android 17 driver/HAL boot, ROM NOT FLASHABLE.**

## What changed and what was actually inspected

- The pre-existing authentic source vendor partition `work/munch/partitions/vendor_a.img` and independent read-only extraction `work/compat-lab/m12-stock-vendor-source/vendor_a.img` each have **1,127,686,144 bytes**, EROFS magic `0xe0f5e1e2`, and identical verified SHA256 `8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2`. Extracted with `tools/extract-super-partitions.js` from verified original sparse `super.img`, with liblp geometry/header/tables checksums validated. No source image modified.
- A new bounded read-only Windows Node EROFS **inode and directory-entry parser** located real binary file entries inside the complete original OEM `vendor_a` partition, not only `logs/vintf/unpacked/munch-vendor` partial VINTF/RC source metadata.
- The authentic `vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service` file exists, size **35,016 bytes**; original `vendor/bin/hw/android.hardware.wifi@1.0-service` exists, size **463,576 bytes**. Both have compressed EROFS inode layout **3**. These are authentic original file-path/size records, **not decoded original ELF dynamic dependencies or proof of Android 17 compatibility**.
- Both original `vendor/lib64/hw/fingerprint.fpc.so` and `vendor/lib64/hw/fingerprint.goodix.so` exist, and each also exists in `vendor/lib/hw` (32-bit). Original `lib64` includes `libgoodixhwfingerprint.so`, `libcld80211.so`, `libwifi-hal.so` and `libwifi-hal-qcom.so` and other actual vendor HAL/shared-object inode entries; their ELF ABI/DT_NEEDED and runtime linkage are still unverified.
- Four relevant original `vendor/etc/init/*.rc` files exist in the true EROFS image: fingerprint HIDL service, Wi-Fi service, `init.fpc1540_ko.rc`, `init.gf_spi_ko.rc`. M11 established corresponding exact original RC/HIDL source bytes. M9 still prohibits blindly deleting or patching their original `insmod` operations.

## QCA6390 vs QCA6490 firmware symlink evidence

The original `vendor/firmware/wlan/qca_cld` includes distinct `qca6390` and `qca6490` directories, each with WCNSS config and MAC links. We read six original **compact inline symlink inode payloads** without following external target paths:

| Real original symlink | Destination in original vendor source? |
|---|---|
| `qca6390/WCNSS_qcom_cfg.ini` → `/vendor/etc/wifi/qca6390/WCNSS_qcom_cfg.ini` | **Yes**, original vendor EROFS source inode exists |
| `qca6490/WCNSS_qcom_cfg.ini` → `/vendor/etc/wifi/qca6490/WCNSS_qcom_cfg.ini` | **No**, missing from complete OEM source `vendor/etc/wifi` directory |
| Shared `qca_cld/WCNSS_qcom_cfg.ini` → `/vendor/etc/wifi/WCNSS_qcom_cfg.ini` | **No**, absent from that original source directory |
| Two separate `wlan_mac.bin` symlinks | Both point to `/mnt/vendor/persist/wlan/wlan_mac.bin` — external, deliberately **not read** |
| `wlanmdsp.otaupdate` link | Points to `/data/vendor/firmware/wlanmdsp.mbn` — external, not read |

Therefore, exact bounded source counts are **1 vendor symlink target present, 2 absent in original vendor EROFS image, 3 in external runtime mount locations**. **Do not infer** that the QCA6490 silicon exists, is actively selected, malfunctions, or that the missing source paths cannot be generated/provided by SKU-specific runtime configuration. Current kernel generic WLAN source `CONFIG_QCA_CLD_WLAN=y` remains only source evidence; it has not established either QCA6390 or QCA6490 firmware/board calibration compatibility.

The `/persist` path can contain device-specific Wi-Fi MAC data; **no such private data was opened, copied or logged**.

## Source artifacts and reproducibility

- **Original source partition copy**: `work/compat-lab/m12-stock-vendor-source/vendor_a.img` (independent read-only super extraction, SHA matching authentic earlier `work/munch/partitions/vendor_a.img`).
- **Whole OEM EROFS inode/source inventory**: `logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json`, readable `.md`, reproducer `node tools/compat-lab/audit-m12-stock-vendor-erofs-hals.js --verify`.
- **Original six WLAN/MDSP inline symlink target analysis**: `logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.json`, readable `.md`, reproducer `node tools/compat-lab/audit-m12-real-wlan-symlink-targets.js --verify`.
- **Full project quality gates**: `node tools/compat-lab/qa-gates.js`: **104 executed QA records, 8 release blockers, `BLOCKED`, explicitly `NOT FLASHABLE`**. Two M12 gates independently rerun both original vendor parsers: source provenance **`PASS_SOURCE_ONLY`**, and unresolved compressed HAL ELF/firmware/runtime conditions **`HARDWARE_NO_GO`**. The gate count is not percent ROM compatibility.

## Next real blocking tasks (M13)

1. Parse/decompress only the original compressed EROFS fingerprint and Wi-Fi HAL binary/library files to establish actual ELF `PT_INTERP`, architecture, `DT_NEEDED` dependency chains, and compare with the A17 framework/VNDK paths; keep OEM image original.
2. Map actual vendor Wi-Fi firmware config path selection, SKU properties and any runtime generated/config override flow; identify whether active target demands QCA6390 or QCA6490 and match the appropriate board firmware.
3. Review fingerprint FPC/Goodix driver interface against actual binary HAL and Android 17 VINTF/SELinux; separate read-only device evidence only by explicit approval.
4. Independently resolve old **44 KO 4.19.157 ABI**/28 original init command semantics, M8 charging +50mV/21 JEITA cell differences/BQ protections, Android17 APEX+first-stage/CTS, and OEM signed AVB and recovery/backup preconditions before any boot attempt.

**Release decision: NO_GO_VENDOR_HAL_BINARY_DEPENDENCIES_AND_WIFI_FIRMWARE_UNVERIFIED.** No original ROM source, kernel, init.rc, DTBO, modem firmware, original vendor image or phone modified. No original HAL was executed, no ELF dynamic dependency or real Wi-Fi firmware calibration verified.
