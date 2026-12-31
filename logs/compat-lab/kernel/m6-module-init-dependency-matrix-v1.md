# M6 vendor .ko dependency and init trigger matrix

**SOURCE ONLY / HARDWARE NO GO / NOT FLASHABLE.** The vendor modules.dep/modules.load are historical source-audit previews, NOT verified device loader execution. Do not delete original init commands.

Kernel trial: 3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5 (4.19.325); 44 original KOs have 4.19.157 vermagic and cannot be treated as compatible.

- **stockModuleCount**: 44
- **sourceModulesDepRows**: 44
- **sourceModulesLoadRows**: 44
- **sourceDependencyEdges**: 131
- **sourceDependencyCycles**: 0
- **loadBeforeDependenciesCount**: 23
- **initCommandCount**: 28
- **initModuleReferences**: 54
- **phases**: {"EARLY_INIT":1,"BOOT":6,"POST_FS":4,"PROPERTY_CONDITIONAL":17}
- **earlyInitAudioModules**: 26
- **earlyInitDependencyClosureCount**: 29
- **earlyInitExtraDependencies**: 3
- **stockOriginalVermagicIncompatibleCount**: 44
- **builtInCandidateAudioModules**: 26
- **rmnetBuiltInUnloadCommands**: 4
- **rmnetBuiltInParameterCommands**: 4
- **explicitInitReferencedStockKoCount**: 34
- **uniqueNonStockModuleNameCount**: 5

## Early-init audio
Original early-init command has 26 audio module names and all 26 have candidate source evidence. Original dependency closure: 29 modules; additional closure-only names: audio_swr_ctrl.ko, audio_mbhc.ko, audio_wcd9xxx.ko. **Source candidate and dependency closure do not prove a functioning audio stack or boot.**

## Original modules.load ordering diagnostics
Count of dependency edges where listed module precedes its dependency: 23. This is a source list diagnostic, NOT a claim modules are loaded in this order or that boot fails.

## Init actions (source-line SHA checked)
| Phase | Location | Action | Modules | Issues |
|---|---|---|---|---|
| EARLY_INIT | etc/init/hw/init.target.rc:38 | load | audio_q6_pdr, audio_q6_notifier, audio_snd_event, audio_apr, audio_adsp_loader, audio_q6, audio_native, audio_usf, audio_pinctrl_wcd, audio_pinctrl_lpi, audio_swr, audio_platform, audio_hdmi, audio_stub, audio_wcd_core, audio_wsa881x, audio_bolero_cdc, audio_wsa_macro, audio_va_macro, audio_rx_macro, audio_tx_macro, audio_wcd938x, audio_wcd938x_slave, audio_cs35l41, audio_tfa98xx, audio_machine_kona | ORIGINAL_4_19_157_KO_ABI_UNUSABLE_WITH_TRIAL_4_19_325, EARLY_INIT_VENDOR_EXEC_DEPENDENCY |
| BOOT | etc/init/hw/init.target.rc:159 | load | qca_cld3_wlan | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER |
| BOOT | etc/init/hw/init.target.rc:188 | load | qca_cld3_qca6390, qca_cld3_qca6490 | SOURCE_UNVERIFIED |
| BOOT | etc/init/netmgrd.rc:16 | load | rmnet_ctl | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER |
| BOOT | etc/init/netmgrd.rc:17 | load | rmnet_core | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER |
| BOOT | etc/init/netmgrd.rc:18 | load | rmnet_ctl | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER |
| BOOT | etc/init/netmgrd.rc:19 | load | rmnet_core | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER |
| POST_FS | etc/init/exfat.rc:2 | load | exfat | SOURCE_UNVERIFIED |
| POST_FS | etc/init/init.fpc1540_ko.rc:2 | load | fpc1540 | SOURCE_UNVERIFIED |
| POST_FS | etc/init/init.gf_spi_ko.rc:2 | load | gf_spi | SOURCE_UNVERIFIED |
| POST_FS | etc/init/slad.rc:17 | load | sla | ORIGINAL_4_19_157_KO_ABI_UNUSABLE_WITH_TRIAL_4_19_325 |
| PROPERTY_CONDITIONAL | etc/init/hw/init.qcom.rc:727 | load | pronto_wlan | INSMOD_TRAILING_PARAMETERS_REQUIRE_REVIEW, NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:48 | load | rmnet_shs | PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:49 | load | rmnet_shs | PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:52 | remove | rmnet_shs | BUILTIN_DRIVER_UNLOAD_IMPOSSIBLE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:53 | remove | rmnet_shs | BUILTIN_DRIVER_UNLOAD_IMPOSSIBLE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:56 | load | rmnet_perf | BUILTIN_MODULE_PARAMETERS_NOT_EQUIVALENT_TO_MODPROBE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:57 | load | rmnet_perf | BUILTIN_MODULE_PARAMETERS_NOT_EQUIVALENT_TO_MODPROBE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:60 | load | rmnet_perf | BUILTIN_MODULE_PARAMETERS_NOT_EQUIVALENT_TO_MODPROBE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:61 | load | rmnet_perf | BUILTIN_MODULE_PARAMETERS_NOT_EQUIVALENT_TO_MODPROBE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:64 | load | rmnet_perf | PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:65 | load | rmnet_perf | PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:68 | remove | rmnet_perf | BUILTIN_DRIVER_UNLOAD_IMPOSSIBLE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:69 | remove | rmnet_perf | BUILTIN_DRIVER_UNLOAD_IMPOSSIBLE, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:72 | load | rmnet_offload | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:73 | load | rmnet_offload | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:76 | remove | rmnet_offload | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER, PROPERTY_MAY_BE_TRUE_DURING_BOOT |
| PROPERTY_CONDITIONAL | etc/init/netmgrd.rc:77 | remove | rmnet_offload | NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER, PROPERTY_MAY_BE_TRUE_DURING_BOOT |

## Blockers and next steps
- 44 original .ko must be replaced or accounted for with ABI-compatible builds and verified built-in behavior; do not reuse them against kernel 4.19.325.
- Confirm exact charger driver, 600/800/1000 battery profile and kernel DT bindings before device testing.
- Validate early-init audio chain, QCA WLAN, fingerprints and RMNET built-ins with actual module loading and init semantics in a reversible, separately approved hardware test.
- Preserve OEM AVB/SELinux; never bypass release blockers by deleting service loads or making permissive builds.

Evidence: logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json
Source reports: logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json, logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json, logs/compat-lab/kernel/init-module-trigger-context-v1.json, logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json
