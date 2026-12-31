# Reference ROM acceleration audit — 2026-11-21

**Scope:** read-only investigation of successful / claimed HyperOS Android 17 ports and device-specific work for Redmi K40S / POCO F4 (munch). Do not adopt binaries, alter donor baseline or flash a device from this report. Community release posts are claims, not independent runtime validation.

## Sources ranked by relevance

1. **HyperOS 4.0.0.24, Android 17, munch, Xiaomi 17 pudding donor; @jnt100.** October 10 2026 community release claims an existing port and mentions fixes for reboot to Fastboot. This is the nearest donor/target pairing to our CNXM ROM. Source: https://xn--r1a.website/s/pocof4updates?before=1531 ; another September 15 release https://telegram.me/s/PocoF4updates?q=%23A17 . **Not verified:** binary provenance, public source patch, whole-device test matrix, security policy.
2. **HyperOS 4.0.2.0, Android 17, munch, Xiaomi 18 Pro donor; @lukzy_kyy.** Updated November 19 / listed November 20; community advertises decrypted variant, recovery integration, and additional mods. Source: https://mi.fiime.cn/FindROM/1016142.html . Separate from the local KiProject archive unless exact hashes establish identity. **Not independently proven boot-stable.**
3. **Local research artifact:** `research/kiproject-HOS4-port-hongkong.zip` (ZIP archive; 27 entries; ~5.2GB), previously supplied by user. Its embedded `BUILD-MANIFEST.json` reports Xiaomi 18 Pro ID OS4.0.2.0 / A17, stock munch ID vendor and Ki-kernel v1.6. `HONGKONG-PORT-INTEGRATION.json` claims 32-bit/dual-ABI runtime, VNDK30, mapping30, IMS HIDL/AIDL workaround, locale overlays. **Important:** `device_boot_tested: false`, `device_installer_tested: false`; readme also states full ZIP flash not tested. Some subsystem-level tests are self-reported. **Do not promote to QA PASS** without reproduction. Risky differences include decrypted FBE, corepatch, KSU/SUSFS, OC/UV and `dontaudit`; do not import these by default.
4. **Ki-Kernel Linux 4.19.325 for munch (Luckyfr1945).** Public source/release notes claim A13–A17 work and eBPF backports. https://github.com/Luckyfr1945/ki-kernel and https://github.com/Luckyfr1945/ki-kernel/releases . Need inspect exact version/config, boot image, dtb/vendor_boot matching, relevant BPF config, and reproducible build; not a generic proof of netbpfload/ABI runtime PASS.
5. **munch-devs device/vendor/kernel trees; LineageOS munch Android16.** Useful independent hardware tree and HAL/firmware baseline to compare to Android17 changes: https://github.com/munch-devs/ and https://lineageos.github.io/lineage_wiki/devices/munch/variant2/ . Android16 support does not prove HyperOS4 A17 compatibility.
6. **HyperOS port automation** https://github.com/NorthStarK-Lvy/XMAPort and https://github.com/toraidl/hyperos_port . Use as a source of methods and reproducible ideas only; do not execute unreviewed scripts, and be aware upstream tested devices/Android versions may differ.

## Immediate priority and verification gates

- **P0 boot-chain / VINTF:** compare Xiaomi17-based munch release's documented reboot-to-Fastboot fix against current reboot/bootloader image handling; identify which portions are public and reproducible. Do not change vbmeta, boot, recovery or flash image as a shortcut.
- **P0 kernel/BPF:** examine Ki-Kernel Android17/eBPF-related patches and actual config versus stock 4.19.157 and project 4.19.325 experiment. Verify upstream commit provenance and hardware bindings before applying any patch.
- **P0 vendor 32-bit/APEX/VNDK/IMS:** compare local KiProject JSON-proclaimed partition designs with project VINTF, APEX activation, scheduler HAL, and linker contracts. Only accept changes if source and validation are reproducible; no SELinux enforcing bypass.
- **P1 localization:** compare just-verified HyperOS3 Xiaomi.eu vs China `system`, `system_ext`, `product` for Google permissions, resource locales, IME/Gboard dependencies and Chinese-app replacements. Do not transplant whole firmware across Android 16/17.
- **P1 testing:** enforce existing 8 release blocker gates; launch, radio/IMS, camera, sensors, fingerprint, charging, encryption, reboot, recovery and integrity require targeted real-device tests, separate explicit consent and rollback plan.

## Confirmed local baseline at audit

- Checkpoint CP-0286: EU HyperOS3 `system_a`, `system_ext_a`, `product_a` extracted from authenticated super; three EROFS fsck checks passed; SHA256 recorded.
- Existing main HyperOS4 CNXM still NOT_FLASHABLE; no device operations authorized or carried out in this audit.
- Referencing a finished community package may reduce research time, but cannot yield a reliable percentage increase until we independently reproduce and clear specific blockers.
