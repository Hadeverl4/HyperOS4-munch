# M14 source-only original Android14 vs Android17 HAL ELF symbols and linker provenance

Both real Android14 stock and donor Android17 fingerprint-extension ELF64 libraries have the same SONAME but different source SHA/size. This is a bounded symbol-name comparison, **not an Android linker namespace or C++ ABI validation**.

| Exact SHA-pinned source | Bytes | Defined dynamic exports | Undefined dynamic imports |
|---|---:|---:|---:|
| stockA14WifiIface | 19568 | 11 | 27 |
| stockA14FingerprintExtension | 79032 | 78 | 144 |
| donorA17FingerprintExtension | 102144 | 67 | 139 |
| originalFingerprintService | 35016 | 2 | 82 |
| originalWifiService | 463576 | 16 | 327 |
| originalVendorWifiHal | 460800 | 565 | 137 |
| originalVendorWifiHalQcom | 450648 | 545 | 124 |

Fingerprint extension exported names: common 67; original A14 only 11; donor A17 only 0. Of the original fingerprint service undefined symbols, 11 match exports from original stock extension; 0 of those are not exported by examined donor extension. Symbol-name identity is weaker than VNDK linker runtime compatibility.

Exact stock Wi-Fi libwifi-system-iface.so is 19,568 bytes ELF64 ARM64, SHA 29aa3c84ca1d18e619e4150fbfb4eb6782f2f26df82edc68b4124b769d00e2c0, SONAME as filename, 5 DT_NEEDED. Missing from the examined A17 donor system/lib64 and system_ext/lib64 file names; APEX/vendor/alternate source paths and runtime namespaces remain open.

Actual linker.config.pb files were SHA-verified: A14 stock 84d4528c4b1d496a797288c763931a7f74bf8357492b08a7c7b3c846c56455e7 (1213 bytes), A17 donor 0cb3b9fe157fc5fdba0873420d4304a20ff95302d95f86449e3d8001c67c6b35 (1240 bytes). Binary protobuf semantic linker namespace resolution **not parsed**.

Reproduce source JSON and Markdown by node tools/compat-lab/audit-m14-linker-symbol-source.js --verify. Original ROM, DTBO, init, kernel, phone and /persist unmodified and private Wi-Fi MAC never read. NOT FLASHABLE.
