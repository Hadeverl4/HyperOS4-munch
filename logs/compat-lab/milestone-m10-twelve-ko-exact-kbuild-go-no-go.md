# M10 major milestone — exact twelve stock KO source/Kbuild configuration and linker audit

Date: 2026-11-23, Asia/Ho_Chi_Minh. **BOUNDED SOURCE TRIAGE DONE. Firmware/hardware boot NO GO, ROM NOT FLASHABLE.**

## Major new source distinctions from the M9 unresolved 12

All 12 former unproven stock KO source names have a bounded, reproducible class. Seventeen authentic Git blobs were fetched at exact LineageOS/android_kernel_xiaomi_sm8250 kernel commit 6b34d24765327d746074c8e53b5ad0d24a51acc7, and every Git blob SHA1 was independently reconstructed from bytes. Direct comparisons are against the trial kernel v2 Image/config/System.map.

| Original OEM 4.19.157 stock KO | M10 classification | Meaning / remaining verification |
|---|---|---|
| fpc1540.ko | FPC source Kbuild CONFIG_FINGERPRINT_FPC=y, linked fpc1020_probe | Kernel includes related FPC implementation; FPC1540 exact sensor and vendor biometric HAL NOT verified |
| gf_spi.ko | Goodix source Kbuild CONFIG_FINGERPRINT_GOODIX=y, linked gf_probe | Kernel includes related Goodix implementation; actual sensor SPI/board/biometric HAL NOT verified |
| gspca_main.ko | CONFIG_USB_GSPCA=m, pinned GSPCA module Kbuild | Loadable module candidate ONLY; no correctly rebuilt trial 4.19.325 KO output/boot staging verified |
| llcc_perfmon.ko | CONFIG_QCOM_LLCC_PERFMON=n, exact Kbuild path | Current trial excludes this performance monitor module |
| mpq-adapter.ko | CONFIG_DVB_MPQ=n, exact adapter Kbuild path | Trial disables original multimedia DVB MPQ adapter |
| mpq-dmx-hw-plugin.ko | CONFIG_DVB_MPQ_DEMUX not declared in trial config, exact demux Kbuild source path | No current configured matching trial demux module |
| rdbg.ko | CONFIG_MSM_RDBG=n, exact Kbuild path | Remote-debug driver excluded from trial config |
| qca_cld3_qca6390.ko / qca_cld3_qca6490.ko | Generic CONFIG_QCA_CLD_WLAN=y, hdd_wlan_startup linked | Two distinct OEM Wi-Fi module variants NOT proven equivalent to one generic kernel driver; device firmware/probe untested |
| fragmentize.ko / lcd.ko / sla.ko | No exact pinned Kbuild/linked probe mapping in 17 selected files | Do NOT infer absent from complete repository/phone; functional replacement unknown |

## Strict scope and safety interpretation

- M9 source inventory already covered 44 stock KO and 28 exact init commands; M10 **adds accurate source/config/linker distinctions for the 12 originally unresolved names**, not 12 successful driver replacements.
- M10 categories: **2 related fingerprint built-in source candidates**, **1 config=m loadable module**, **3 explicitly config=n exclusions**, **1 not-declared demux option**, **2 generic-only QCA WLAN variant comparisons**, **3 no exact pinned evidence**. **0/12 runtime validated**, and all 44 original OEM KO binaries remain ABI incompatible with 4.19.325.
- Built-in configuration and a linked probe symbol prove code inclusion, not probe on the K40S, matching fingerprint silicon, Android HAL communication, device-tree wiring, hardware firmware or init command exit semantics.
- No old init command was deleted/rewritten, including 26 early-init audio requests, the 10 legacy 5.4-gki lookup roots, the four built-in RMNET unload requests, four modprobe insertion-parameter requests or the factory-mode system WLAN load.
- M8 charger NO GO remains independent: original candidate battery profile 4.440V max, trial 4.490V (+50mV), 21/57 direct JEITA range cells differ, physical battery profile unknown. OEM AVB, official VINTF/SELinux CTS and Android 17 first-stage runtime also remain unresolved.

## Reproducible artifacts

- Immutable first source bundle: research/kernel-m10-twelve-ko-source-pinned-v1.json (12 Git blobs).
- Expanded source bundle: research/kernel-m10-twelve-ko-source-pinned-v2.json (17 exact Git blobs, each SHA1 verified).
- Detailed source verdict per original KO: logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.json and corresponding .md.
- Rerun from original SHA-pinned OEM KO metadata and actual trial kernel bytes: node tools/compat-lab/audit-m10-twelve-ko-sources.js --verify. M9 original report preserved.
- Full suite: node tools/compat-lab/qa-gates.js => **100 QA gates, 8 release blockers, overall BLOCKED and explicitly NOT FLASHABLE**. Two M10 QA gates: source Kbuild/config/linker PASS_SOURCE_ONLY, and FPC/Goodix/GSPCA/QCA runtime HARDWARE_NO_GO.

## Next most useful engineering tasks

1. Prove actual fingerprint sensor variant, DTS wiring, userspace biometric HAL, firmware and implementation compatibility before any init changes (read-only hardware observations require separate approval).
2. Identify exact source/Kbuild provenance for the three remaining fragmentize/lcd/sla originals, and stage/verify a trial-built CONFIG_USB_GSPCA=m module only when an appropriate reproducible kernel module build is available. Do not load old KOs.
3. Resolve Wi-Fi QCA6390/QCA6490 firmware/board-id support and boot-triggered module semantics and early-init audio dependency closure without blindly dropping existing init commands.
4. Separately clear charging electrical limits, OEM AVB trust, A17 first-stage/APEX and official VINTF/CTS SELinux gates; then backup/recovery + explicit permission before any device boot/flash experiment.

**Release decision: NO_GO_12_KO_SOURCES_NOT_DRIVER_RUNTIME_OR_INIT_MODULE_EQUIVALENCE.** No OEM images, trial boot/kernel, dtbo, vendor init, old KO, vbmeta or phone were modified.
