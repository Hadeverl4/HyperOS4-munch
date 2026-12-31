# M10 — 12 stock KO exact pinned source build review

Source-classified 12/12 previous unresolved names; 0/12 device-runtime-equivalent verified. Original KO ABI remains 0/44 compatible with trial kernel.

| OEM stock KO | Source class | Config/source evidence |
|---|---|---|
| fpc1540.ko | EXACT_FAMILY_BUILTIN_KBUILD_AND_PROBE_SOURCE_ONLY | {"config":"CONFIG_FINGERPRINT_FPC","value":"y","kbuild":"drivers/input/fingerprint/fpc/Makefile","object":"fpc1020_tee.o","source":"drivers/input/fingerprint/fpc/fpc1020_tee.c","probe":"fpc1 |
| gf_spi.ko | EXACT_FAMILY_BUILTIN_KBUILD_AND_PROBE_SOURCE_ONLY | {"config":"CONFIG_FINGERPRINT_GOODIX","value":"y","kbuild":"drivers/input/fingerprint/goodix/Makefile","object":"gf_spi.o","source":"drivers/input/fingerprint/goodix/gf_spi.c","probe":"gf_pr |
| gspca_main.ko | SOURCE_KBUILD_CONFIG_M_NOT_BUILTIN | {"config":"CONFIG_USB_GSPCA","value":"m","kbuild":"drivers/media/usb/gspca/Makefile","originalKoCompatible":false,"trialKoArtifactValidated":false} |
| llcc_perfmon.ko | PINNED_KBUILD_DISABLED | {"config":"CONFIG_QCOM_LLCC_PERFMON","value":"n","kbuild":"drivers/soc/qcom/Makefile","object":"llcc_perfmon.o","trialKernelConfiguredToBuildExactDriver":false} |
| mpq-adapter.ko | PINNED_KBUILD_DISABLED | {"config":"CONFIG_DVB_MPQ","value":"n","kbuild":"drivers/media/platform/msm/dvb/adapter/Makefile","object":"mpq-adapter.o","trialKernelConfiguredToBuildExactDriver":false} |
| mpq-dmx-hw-plugin.ko | PINNED_KBUILD_CONFIG_NOT_DECLARED | {"config":"CONFIG_DVB_MPQ_DEMUX","value":"NOT_DECLARED","kbuild":"drivers/media/platform/msm/dvb/demux/Makefile","object":"mpq-dmx-hw-plugin.o","trialKernelConfiguredToBuildExactDriver":fals |
| rdbg.ko | PINNED_KBUILD_DISABLED | {"config":"CONFIG_MSM_RDBG","value":"n","kbuild":"drivers/char/Makefile","object":"rdbg.o","trialKernelConfiguredToBuildExactDriver":false} |
| qca_cld3_qca6390.ko | GENERIC_QCA_BUILTIN_VARIANT_NOT_EQUIVALENT | {"genericConfig":"CONFIG_QCA_CLD_WLAN","value":"y","linkedGenericSymbol":"ffffff8010f9a5a0 T hdd_wlan_startup","exactQCA6390Or6490FirmwareBoardVariantVerified":false} |
| qca_cld3_qca6490.ko | GENERIC_QCA_BUILTIN_VARIANT_NOT_EQUIVALENT | {"genericConfig":"CONFIG_QCA_CLD_WLAN","value":"y","linkedGenericSymbol":"ffffff8010f9a5a0 T hdd_wlan_startup","exactQCA6390Or6490FirmwareBoardVariantVerified":false} |
| fragmentize.ko | NO_EXACT_MATCH_IN_PINNED_SOURCE_SET | {"absenceFrom17SelectedPinnedFilesDoesNotProveSourceAbsent":true,"preciseKbuildOrLinkedProbeVerified":false} |
| lcd.ko | NO_EXACT_MATCH_IN_PINNED_SOURCE_SET | {"absenceFrom17SelectedPinnedFilesDoesNotProveSourceAbsent":true,"preciseKbuildOrLinkedProbeVerified":false} |
| sla.ko | NO_EXACT_MATCH_IN_PINNED_SOURCE_SET | {"absenceFrom17SelectedPinnedFilesDoesNotProveSourceAbsent":true,"preciseKbuildOrLinkedProbeVerified":false} |

Exact fingerprint FPC and Goodix kernels are built-in and linked by their own probe symbols, but FPC1540 versus FPC1020 sensor and fingerprint HAL are not proven. USB_GSPCA=m requires an actual trial-built module and cannot be replaced with incompatible original KO. LLCC_PERFMON, DVB MPQ adapter and MSM_RDBG are disabled, DVB_MPQ_DEMUX option absent in trial config. Two separate original QCA WLAN KOs cannot be inferred equivalent from a generic WLAN builtin. Fragmentize, LCD and SLA have no proven exact source in 17 pinned files, not proof of absence from repository.

Original init, vendor KOs, kernel Image, DTBO, vbmeta, firmware and phone untouched. Source triage is NOT a flash release.

Replay: node tools/compat-lab/audit-m10-twelve-ko-sources.js --verify
