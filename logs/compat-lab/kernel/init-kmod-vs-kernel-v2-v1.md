# Vendor init module requests versus experimental kernel v2

**READ ONLY / NOT FLASHABLE.** No device modified.

Kernel v2 Image SHA256: 3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5

- initCommands: **28**
- moduleReferences: **54**
- insmodCommands: **5**
- modprobeCommands: **23**
- removeCommands: **6**
- stockKoMismatchReferences: **27**
- builtinModuleReferences: **22**
- rmnetPerfShsReferences: **12**
- rmnetBuiltinUnloadRequests: **4**
- rmnetBuiltinParamLoadRequests: **4**

RMNET PERF/SHS are now built-in, but original vendor init still requests load/unload and module parameters. These commands are NOT proven compatible.

| init location | action | module | stock KO? | known Kconfig v2 | preliminary risk |
|---|---|---|---|---|---|
| etc/init/exfat.rc:2 | load | exfat | true | CONFIG_EXFAT_FS=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/hw/init.qcom.rc:727 | load | pronto_wlan | false | ?=UNKNOWN | MISSING_FROM_STOCK_VENDOR_KO_OR_UNKNOWN_BUILTIN |
| etc/init/hw/init.target.rc:38 | load | audio_q6_pdr | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_q6_notifier | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_snd_event | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_apr | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_adsp_loader | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_q6 | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_native | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_usf | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_pinctrl_wcd | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_pinctrl_lpi | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_swr | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_platform | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_hdmi | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_stub | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_wcd_core | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_wsa881x | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_bolero_cdc | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_wsa_macro | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_va_macro | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_rx_macro | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_tx_macro | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_wcd938x | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_wcd938x_slave | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_cs35l41 | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_tfa98xx | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:38 | load | audio_machine_kona | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:159 | load | qca_cld3_wlan | false | CONFIG_QCA_CLD_WLAN=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/hw/init.target.rc:188 | load | qca_cld3_qca6390 | true | CONFIG_QCA_CLD_WLAN=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/hw/init.target.rc:188 | load | qca_cld3_qca6490 | true | CONFIG_QCA_CLD_WLAN=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/init.fpc1540_ko.rc:2 | load | fpc1540 | true | CONFIG_FINGERPRINT_FPC=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/init.gf_spi_ko.rc:2 | load | gf_spi | true | CONFIG_FINGERPRINT_GOODIX=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:16 | load | rmnet_ctl | false | CONFIG_RMNET_CTL=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:17 | load | rmnet_core | false | CONFIG_RMNET=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:18 | load | rmnet_ctl | false | CONFIG_RMNET_CTL=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:19 | load | rmnet_core | false | CONFIG_RMNET=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:48 | load | rmnet_shs | true | CONFIG_RMNET_SHS=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:49 | load | rmnet_shs | true | CONFIG_RMNET_SHS=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:52 | remove | rmnet_shs | true | CONFIG_RMNET_SHS=y | CANNOT_UNLOAD_BUILTIN_DRIVER |
| etc/init/netmgrd.rc:53 | remove | rmnet_shs | true | CONFIG_RMNET_SHS=y | CANNOT_UNLOAD_BUILTIN_DRIVER |
| etc/init/netmgrd.rc:56 | load | rmnet_perf | true | CONFIG_RMNET_PERF=y | BUILTIN_MODULE_PARAMETERS_REQUIRE_INIT_REVIEW |
| etc/init/netmgrd.rc:57 | load | rmnet_perf | true | CONFIG_RMNET_PERF=y | BUILTIN_MODULE_PARAMETERS_REQUIRE_INIT_REVIEW |
| etc/init/netmgrd.rc:60 | load | rmnet_perf | true | CONFIG_RMNET_PERF=y | BUILTIN_MODULE_PARAMETERS_REQUIRE_INIT_REVIEW |
| etc/init/netmgrd.rc:61 | load | rmnet_perf | true | CONFIG_RMNET_PERF=y | BUILTIN_MODULE_PARAMETERS_REQUIRE_INIT_REVIEW |
| etc/init/netmgrd.rc:64 | load | rmnet_perf | true | CONFIG_RMNET_PERF=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:65 | load | rmnet_perf | true | CONFIG_RMNET_PERF=y | MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW |
| etc/init/netmgrd.rc:68 | remove | rmnet_perf | true | CONFIG_RMNET_PERF=y | CANNOT_UNLOAD_BUILTIN_DRIVER |
| etc/init/netmgrd.rc:69 | remove | rmnet_perf | true | CONFIG_RMNET_PERF=y | CANNOT_UNLOAD_BUILTIN_DRIVER |
| etc/init/netmgrd.rc:72 | load | rmnet_offload | false | CONFIG_RMNET_OFFLOAD=UNKNOWN | MISSING_FROM_STOCK_VENDOR_KO_OR_UNKNOWN_BUILTIN |
| etc/init/netmgrd.rc:73 | load | rmnet_offload | false | CONFIG_RMNET_OFFLOAD=UNKNOWN | MISSING_FROM_STOCK_VENDOR_KO_OR_UNKNOWN_BUILTIN |
| etc/init/netmgrd.rc:76 | remove | rmnet_offload | false | CONFIG_RMNET_OFFLOAD=UNKNOWN | MISSING_FROM_STOCK_VENDOR_KO_OR_UNKNOWN_BUILTIN |
| etc/init/netmgrd.rc:77 | remove | rmnet_offload | false | CONFIG_RMNET_OFFLOAD=UNKNOWN | MISSING_FROM_STOCK_VENDOR_KO_OR_UNKNOWN_BUILTIN |
| etc/init/slad.rc:17 | load | sla | true | ?=UNKNOWN | ORIGINAL_KO_ABI_MISMATCH |

Review triggering properties, vendor modprobe behavior, HAL consumers and actual driver availability. A Kconfig PASS alone does not clear boot blockers.
