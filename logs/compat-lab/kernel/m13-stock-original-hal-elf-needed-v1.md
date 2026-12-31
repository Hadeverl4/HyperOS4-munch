# M13 — eleven authentic stock K40S vendor HAL ELF dynamic dependency audit

Offline fsck.erofs selected decode from SHA-pinned original vendor_a.img. Source original file byte counts equal compressed EROFS inode i_size; each original extracted file SHA256 pinned independently. No proprietary binary executed or copied to phone.

| Actual original source ELF | Class / architecture | PT_INTERP | DT_NEEDED count | NEEDED |
|---|---|---|---:|---|
| bin/hw/android.hardware.biometrics.fingerprint@2.1-service | ELF64/AArch64 | /system/bin/linker64 | 12 | libcutils.so, liblog.so, libhidlbase.so, libhardware.so, libutils.so, android.hardware.biometrics.fingerprint@2.1.so, vendor.xiaomi.hardware.fingerprintextension@1.0.so, libvndksupport.so, libc++.so, libc.so, libm.so, libdl.so |
| bin/hw/android.hardware.wifi@1.0-service | ELF64/AArch64 | /system/bin/linker64 | 18 | libbase.so, libcutils.so, libhidlbase.so, liblog.so, libnl.so, libutils.so, libhwbinder.so, libwifi-hal.so, libwifi-system-iface.so, android.hardware.wifi@1.0.so, android.hardware.wifi@1.1.so, android.hardware.wifi@1.2.so, android.hardware.wifi@1.3.so, android.hardware.wifi@1.4.so, libc++.so, libc.so, libm.so, libdl.so |
| lib64/hw/fingerprint.fpc.so | ELF64/AArch64 | none | 12 | liblog.so, libutils.so, libhidlbase.so, libhidltransport.so, libhwbinder.so, libcutils.so, libQSEEComAPI.so, libion.so, libc++.so, libc.so, libm.so, libdl.so |
| lib64/hw/fingerprint.goodix.so | ELF64/AArch64 | none | 13 | libgf_hal.so, liblog.so, libbinder.so, libhardware.so, libutils.so, libhidlbase.so, libhidltransport.so, vendor.xiaomi.hardware.fx.tunnel@1.0.so, libgoodixhwfingerprint.so, libc++.so, libc.so, libm.so, libdl.so |
| lib/hw/fingerprint.fpc.so | ELF32/ARM | none | 12 | liblog.so, libutils.so, libhidlbase.so, libhidltransport.so, libhwbinder.so, libcutils.so, libQSEEComAPI.so, libion.so, libc++.so, libc.so, libm.so, libdl.so |
| lib/hw/fingerprint.goodix.so | ELF32/ARM | none | 13 | libgf_hal.so, liblog.so, libbinder.so, libhardware.so, libutils.so, libhidlbase.so, libhidltransport.so, vendor.xiaomi.hardware.fx.tunnel@1.0.so, libgoodixhwfingerprint.so, libc++.so, libc.so, libm.so, libdl.so |
| lib64/libgoodixhwfingerprint.so | ELF64/AArch64 | none | 13 | libutils.so, libcutils.so, libc++.so, liblog.so, libhidlbase.so, libhidltransport.so, libhwbinder.so, vendor.xiaomi.hardware.fx.tunnel@1.0.so, libgf_hal.so, libgf_ca.so, libc.so, libm.so, libdl.so |
| lib64/libwifi-hal.so | ELF64/AArch64 | none | 10 | libbase.so, libcutils.so, liblog.so, libnl.so, libutils.so, libcld80211.so, libc++.so, libc.so, libm.so, libdl.so |
| lib64/libwifi-hal-qcom.so | ELF64/AArch64 | none | 10 | libnetutils.so, liblog.so, libwpa_client.so, libcld80211.so, libwifi-hal-ctrl.so, libnl.so, libc++.so, libc.so, libm.so, libdl.so |
| lib64/libcld80211.so | ELF64/AArch64 | none | 7 | libcutils.so, libnl.so, liblog.so, libc++.so, libc.so, libm.so, libdl.so |
| lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so | ELF64/AArch64 | none | 8 | libhidlbase.so, liblog.so, libutils.so, libcutils.so, libc++.so, libc.so, libm.so, libdl.so |

FPC original module links libQSEEComAPI.so, libion.so and libhidltransport.so. Goodix links libgf_hal.so, libgoodixhwfingerprint.so and vendor.xiaomi.hardware.fx.tunnel@1.0.so. Original Wi-Fi HIDL IWifi 1.4 service depends on libhwbinder.so, libwifi-hal.so and all five Android wifi@1.x interface .so versions. **These are exact source DT_NEEDED dependency names, not proof Android 17 runtime will resolve them.**

The staging check below compares only filenames visible in previously extracted donor/stock system and system_ext directory trees. It is NOT a full link editor simulation; vendor libraries and APEX namespace paths may change the result.

Names visible in original stock system/lib64 or system_ext/lib64 yet absent from examined donor A17 system/lib64 and system_ext/lib64 filenames: libwifi-system-iface.so. No actual Android dynamic linker/ld.config/VNDK resolution has been tested.

Reproduce: node tools/compat-lab/audit-m13-original-hal-elf.js --verify. All original kernel, init, DTBO, ROM partitions, SELinux/AVB and phone untouched. NO FLASH.
