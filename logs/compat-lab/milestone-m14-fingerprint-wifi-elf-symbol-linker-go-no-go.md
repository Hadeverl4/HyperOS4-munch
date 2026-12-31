# M14 milestone — authentic Android14 vs Android17 fingerprint/Wi-Fi ELF symbol and linker source triage

Date 2026-11-23 (Asia/Ho_Chi_Minh). **M14 source ABI-symbol comparison DONE; actual Android 17 linker/HAL/driver runtime NOT validated. ROM NOT FLASHABLE.**

## Authentic original vs donor ELF source results

All examined paths are SHA256 checked and decoded source ELF64 AArch64 files. No proprietary ELF was executed.

| Original/donor ELF | Source bytes | Defined dynamic exports (names) | Undefined dynamic imports (names) |
|---|---:|---:|---:|
| Original A14 `/system/lib64/libwifi-system-iface.so` | 19,568 | 11 | 27 |
| Original A14 `/system_ext/lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so` | 79,032 | 78 | 144 |
| Donor A17 corresponding fingerprint extension from `system_ext` | 102,144 | 67 | 139 |
| Original `/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service` | 35,016 | 2 | 82 |
| Original `/vendor/bin/hw/android.hardware.wifi@1.0-service` | 463,576 | 16 | 327 |
| Original `/vendor/lib64/libwifi-hal.so` | 460,800 | 565 | 137 |
| Original `/vendor/lib64/libwifi-hal-qcom.so` | 450,648 | 545 | 124 |

Counts are unique defined/undefined symbol names from GNU-style `SHT_DYNSYM`, filtered to GLOBAL/WEAK; they are **not** counts of `DT_NEEDED` libraries or actual resolved runtime bindings. All seven sources used in this report are pinned by filename, byte size and SHA256 in `logs/compat-lab/kernel/m14-a14-a17-fingerprint-wifi-dynamic-symbol-linker-source-v1.json`.

### Xiaomi fingerprint extension: partly encouraging symbol compatibility

- Original Android14 fingerprint extension exports 78 dynamic symbol names; donor Android17 version exports 67. **All 67 donor names are also in the stock set.** There are **11 stock-only exported names** and no donor-only names in the bounded ELF comparison.
- Original fingerprint HIDL 2.1 service has **11 undefined symbol names that the original A14 fingerprint extension exports**. The A17 donor extension also exports all 11 names. Thus none of those 11 specific original service imports is missing **by name** from the examined A17 donor extension library.
- Both original and donor extension files have the same SONAME `vendor.xiaomi.hardware.fingerprintextension@1.0.so`, but different authentic SHA, byte size and exported symbol sets. **Matching symbol names does not verify C++ ABI, vtable layout, required symbol versions, transitive dependencies, linker namespace membership, HIDL service registration, hardware/sensor functionality or security semantics.**
- The additional 11 stock-only exports may still be used by other consumers not in this comparison; the audit does not approve replacing the original with the donor extension.

### Wi-Fi: a concrete original HAL dynamic-symbol dependency

- The genuine A14 `libwifi-system-iface.so` is a 19,568-byte ELF64 AArch64 binary; SHA256 `29aa3c84ca1d18e619e4150fbfb4eb6782f2f26df82edc68b4124b769d00e2c0`; SONAME `libwifi-system-iface.so`; its five direct `DT_NEEDED` are `libbase.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so`.
- The original vendor Wi-Fi HIDL service imports exactly one symbol name found among the 11 exports of this original system Wi-Fi interface library: `_ZTVN7android11wifi_system13InterfaceToolE` (the C++ `android::wifi_system::InterfaceTool` vtable). The two examined original vendor `libwifi-hal.so` and `libwifi-hal-qcom.so` do not have a matching direct import of one of these 11 symbols; this does not exclude `dlopen` or transitive uses.
- In the previously staged stock Android14 `/system/lib64` that library exists as a regular file; in the examined donor Android17 `/system/lib64` and `/system_ext/lib64`, **that filename is absent**. This is a **bounded candidate resolution blocker**, not proof that the file cannot be supplied by an APEX/vendor/alternate path, that it will be loaded from the same namespace, or that the service necessarily fails on device. Do NOT copy Android14 `/system` libraries into A17 without namespace and ABI analysis.

### Linker config provenance is not namespace semantics

- Original A14 `/system/etc/linker.config.pb`: SHA256 `84d4528c4b1d496a797288c763931a7f74bf8357492b08a7c7b3c846c56455e7`, 1,213 bytes.
- Donor A17 `/system/etc/linker.config.pb`: SHA256 `0cb3b9fe157fc5fdba0873420d4304a20ff95302d95f86449e3d8001c67c6b35`, 1,240 bytes.
- The protobuf binary contents were **not semantically decoded** in M14. The byte/size change alone is not an assertion about export namespace rules, VNDK resolution or linker behavior.

## Source evidence, audit scripts and QA

- Source artifact: `logs/compat-lab/kernel/m14-a14-a17-fingerprint-wifi-dynamic-symbol-linker-source-v1.json` and readable `.md`.
- Deterministic source validator `node tools/compat-lab/audit-m14-linker-symbol-source.js --verify` parses real 64-bit ELF dynamic symbol sections; validates seven SHA-pinned input files and both source `linker.config.pb`, exact exports/imports, A14/17 file-name candidates and source-only flags; regenerates JSON/MD byte-for-byte.
- Independent `tools/compat-lab/crosscheck-m14-binutils-symbols.ps1` uses GNU readelf on all seven authentic ELF files. The first version had a **GNU readelf @LIBC version-string output parsing issue** (CP-0523) which was corrected (CP-0524); the full seven-file binutils comparison then passed (CP-0525). This was a tool-display issue, **not** an ELF ABI incompatibility result.
- Full project `node tools/compat-lab/qa-gates.js`: **108 gates, 8 existing release blockers, overall `BLOCKED`, `explicitlyNotFlashable=true`**. M14 source ELF `PASS_SOURCE_ONLY`; A17 ABI/linker/HIDL/device functionality `HARDWARE_NO_GO`. More QA gates are not more ROM readiness.

## M15 next, and remaining explicit blockers

M15 should inspect `linker.config.pb` structure and real Android17 `/apex`/VNDK linker namespace policy, original vendor `libwifi-system-iface.so` provider resolution, transitive ELF dependencies and Qualcomm/FPC/Goodix vendor HAL symbol versions. Perform **no blind shim, SELinux bypass or old-system transplant**.

Maintain independent physical safety and boot-chain vetoes: 44 original 4.19.157 KO ABI incompatible with trial 4.19.325 (28 original init module actions unproven); M8 battery profile max 4.440 V OEM vs 4.490 V trial (+50 mV) and JEITA differences; A17 vendor-framework VINTF/CTS/SELinux, first-stage APEX, and OEM-signed AVB no go. Any on-device validation requires explicit, separately scoped authorization with a reliable backup/restore path.

**Release: `NO_GO_M14_FINGERPRINT_EXTENSION_EXPORTS_AND_WIFI_IFACE_A17_LINKER_NAMESPACE_UNVERIFIED`.** Original ROM/images/kernel/init/firmware not modified. No device /persist or MAC data accessed; no phone commands/flash; no ELF executed.
