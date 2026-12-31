# M13 major milestone — authentic K40S fingerprint / Wi-Fi ELF dependencies vs Android 17 source runtime

Date: 2026-11-23, Asia/Ho_Chi_Minh. **SOURCE ELF DECOMPRESSION + DT_NEEDED AUDIT DONE. Not HAL runtime; ROM NOT FLASHABLE.**

## Exact original vendor binaries and independent verification

- From authentic stock Redmi K40S / POCO F4 `vendor_a` EROFS SHA256 `8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2`, original source read-only mounted in Docker (`--network none`) and decompressed with real `fsck.erofs --no-preserve` in a **temporary container**. Only eleven exact original HAL/native ELF files copied to `work/compat-lab/m13-stock-hal-elf/vendor/`. Each original decompressed ELF byte size matches source EROFS inode file size and each SHA256 digest is pinned/verified. 9 x ELF64 AArch64 and 2 x ELF32 ARM; all ET_DYN.
- Genuine original fingerprint HIDL 2.1 service `bin/hw/android.hardware.biometrics.fingerprint@2.1-service` is **35,016 bytes**; genuine original Wi-Fi service `bin/hw/android.hardware.wifi@1.0-service` **463,576 bytes**. Both AArch64 ET_DYN and both `PT_INTERP=/system/bin/linker64`. This proves source interpreter request, **not** Android 17 runtime linker namespace compatibility.
- Authentic FPC and Goodix `fingerprint.fpc.so` and `fingerprint.goodix.so` were decoded and inspected **in both lib64/hw and lib/hw**, along with `libgoodixhwfingerprint.so`, `libwifi-hal.so`, `libwifi-hal-qcom.so`, `libcld80211.so` and `vendor.xiaomi.hardware.fingerprintextension@1.0.so`. No vendor HAL executable or .so was launched.
- A reproducible bounded Node ELF32/ELF64 parser maps PT_LOAD/PT_DYNAMIC and reads `DT_NEEDED`/`DT_STRTAB`/`DT_STRSZ`/`DT_SONAME`, subject to original extracted file hashes. **GNU binutils readelf 2.42 independently agreed on 11/11 files**: class, machine, ordered DT_NEEDED list, PT_INTERP and SONAME. Initial inline-shell Docker script failed (CP-0507, no selected files copied); separate read-only-mounted POSIX script fixed execution (CP-0509), 11 files successfully extracted (CP-0510), no source image changes.

## Newly grounded compatibility risks

| Source component | Exact original ELF DT_NEEDED finding | What remains unproven |
|---|---|---|
| Fingerprint HIDL 2.1 service | **12** direct needed shared objects, including `android.hardware.biometrics.fingerprint@2.1.so` and `vendor.xiaomi.hardware.fingerprintextension@1.0.so` | HAL registration, namespace, FPC/Goodix module selection and Android 17 framework integration |
| Wi-Fi legacy HIDL IWifi1.4 service | **18** direct needed shared objects, including `libhwbinder.so`, `libwifi-hal.so`, `libwifi-system-iface.so` and five Wi-Fi HIDL libs `android.hardware.wifi@1.0.so` … `@1.4.so` | A17 available/allowed libraries, HAL binder registration and QCA6390/QCA6490 actual firmware |
| 64-bit FPC fingerprint HAL | `libQSEEComAPI.so`, `libion.so`, `libhidltransport.so` among **12** NEEDED | Vendor QSEE/trustzone/ION semantics, FPC1540 silicon and cryptographic HAL compatibility; no security bypass |
| 64-bit Goodix fingerprint HAL | `libgf_hal.so`, `libgoodixhwfingerprint.so`, `vendor.xiaomi.hardware.fx.tunnel@1.0.so` among **13** NEEDED | Correct original vendor libraries, Goodix hardware and userspace app/service registration |

Across the 11 selected ELFs, there are **34 unique DT_NEEDED names**. This is a bounded direct-dependency list only: runtime `dlopen`, transitive dependencies, namespace segregation and ABI version compatibility have not been validated.

**One concrete source-staging gap:** `libwifi-system-iface.so` appears in the extracted **stock Android 14** system/lib64 files, but no identically named file was found in the examined **Xiaomi 17 Android 17** staged system/lib64 and system_ext/lib64 directory trees. That is only a filename-level signal: it **does not prove** the library is unavailable from original vendor, APEX, alternate staged paths, configured linker namespaces or a future approved compatibility layer, and it is **not** a recommendation to copy Android 14 system libraries into Android 17 blindly. Source file existence for `libion.so`, `libhwbinder.so`, `libhidltransport.so` was observed in examined donor A17 system/lib64 names; that alone does not prove compatible exports or ABI.

## Reproducible M13 artifacts

- Selected original decoded PC-only binaries: `work/compat-lab/m13-stock-hal-elf/vendor/` (11; do not distribute them or use in device until a compatible signed boot/ROM exists).
- Extractor: `tools/compat-lab/extract-m13-stock-hal-elf.ps1` with `extract-m13-stock-hal-elf.sh`. `-VerifyOnly` checks exact staged selected paths; source sha from vendor_a anchored. On repeat extraction into existing nonempty output, script refuses overwrite.
- Source ELF report: `logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.json` and `.md`, regenerate byte-for-byte `node tools/compat-lab/audit-m13-original-hal-elf.js --verify`.
- Independent binutils check: `tools/compat-lab/crosscheck-m13-binutils.ps1`; 11/11 matched in process `mwsofvsi-zv730w` exit 0, CP-0514.
- Project offline QA: `node tools/compat-lab/qa-gates.js` => **106 gates, 8 release blockers, `BLOCKED`, `explicitlyNotFlashable=true`**. M13 source ELF QA `PASS_SOURCE_ONLY`; unresolved Android 17 library linkage and hardware `HARDWARE_NO_GO`. Gate count is not port completion percentage.

## Next milestone M14

Prioritize original vendor vs donor Android17 linker namespace / `libwifi-system-iface.so` provenance and transitive dependency audit (source only; no unreviewed shim), FPC/Goodix proprietary libraries and Android17 VINTF/SELinux registration, and real WLAN QCA firmware/SKU selection. Keep 44 old stock KOs ABI incompatibility / 28 init lifecycle, battery 4.440V OEM vs trial 4.490V +50mV JEITA/BQ electrical veto, and stock OEM signed AVB/first-stage/CTS blockers independent. Any physical device test requires its own explicit approval and reliable backup/restore.

**Release: `NO_GO_ORIGINAL_VENDOR_HAL_ELF_NEEDED_LINKER_NAMESPACE_AND_ANDROID17_RUNTIME_UNPROVEN`.** No ROM, boot/vbmeta, DTS/DTBO, OEM init, kernel, phone, `/persist` or private MAC data was modified or read. Only PC research copies of OEM HAL binary files were created.
