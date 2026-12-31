# M9 — 44 stock KO / 28 original init command source migration matrix

44/44 source-classified (29 audio source candidates, 3 non-audio builtin source candidates, 12 no exact source match in pinned audit). 28/28 original RC commands analyzed, all remain NOT APPROVED FOR AUTOMATIC REWRITE. All 44 original KO 4.19.157 incompatible with trial kernel 4.19.325. No phone test.

| Phase | Commands |
|---|---:|
| EARLY_INIT | 1 |
| BOOT | 6 |
| POST_FS | 4 |
| PROPERTY_CONDITIONAL | 17 |

28 actions contain 54 module references: 5 insmod, 23 modprobe, 6 remove; 4 builtin RMNET PERF/SHS removal requests and 4 perf insertion-parameter loads, plus 1 pronto factory-mode parameter request. 5.4-gki legacy search root requests: 10.

| Original RC source | Phase | Requested modules | Search path | Source migration blockers |
|---|---|---|---|---|
| etc/init/hw/init.target.rc:38 | EARLY_INIT | audio_q6_pdr, audio_q6_notifier, audio_snd_event, audio_apr, audio_adsp_loader, audio_q6, audio_native, audio_usf, audio_pinctrl_wcd, audio_pinctrl_lpi, audio_swr, audio_platform, audio_hdmi, audio_stub, audio_wcd_core, audio_wsa881x, audio_bolero_cdc, audio_wsa_macro, audio_va_macro, audio_rx_macro, audio_tx_macro, audio_wcd938x, audio_wcd938x_slave, audio_cs35l41, audio_tfa98xx, audio_machine_kona | /vendor/lib/modules | 26_AUDIO_REQUESTS_29_DEPENDENCY_CLOSURE; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/hw/init.target.rc:159 | BOOT | qca_cld3_wlan | /vendor/lib/modules | NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY; WLAN_VARIANT_KO_VS_GENERIC_BUILTIN_UNVERIFIED |
| etc/init/hw/init.target.rc:188 | BOOT | qca_cld3_qca6390, qca_cld3_qca6490 | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; WLAN_VARIANT_KO_VS_GENERIC_BUILTIN_UNVERIFIED |
| etc/init/netmgrd.rc:16 | BOOT | rmnet_ctl | /vendor/lib/modules | NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY |
| etc/init/netmgrd.rc:17 | BOOT | rmnet_core | /vendor/lib/modules | NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY |
| etc/init/netmgrd.rc:18 | BOOT | rmnet_ctl | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY |
| etc/init/netmgrd.rc:19 | BOOT | rmnet_core | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY |
| etc/init/exfat.rc:2 | POST_FS | exfat | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/init.fpc1540_ko.rc:2 | POST_FS | fpc1540 | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; FINGERPRINT_DRIVER_AND_VENDOR_HAL_UNVERIFIED |
| etc/init/init.gf_spi_ko.rc:2 | POST_FS | gf_spi | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; FINGERPRINT_DRIVER_AND_VENDOR_HAL_UNVERIFIED |
| etc/init/slad.rc:17 | POST_FS | sla | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/hw/init.qcom.rc:727 | PROPERTY_CONDITIONAL | pronto_wlan | /system/lib/modules/pronto | NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY; PRONTO_SYSTEM_FACTORY_MODULE_UNKNOWN |
| etc/init/netmgrd.rc:48 | PROPERTY_CONDITIONAL | rmnet_shs | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/netmgrd.rc:49 | PROPERTY_CONDITIONAL | rmnet_shs | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/netmgrd.rc:52 | PROPERTY_CONDITIONAL | rmnet_shs | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW; BUILTIN_RMNET_CANNOT_BE_REMOVED_BY_MODPROBE |
| etc/init/netmgrd.rc:53 | PROPERTY_CONDITIONAL | rmnet_shs | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW; BUILTIN_RMNET_CANNOT_BE_REMOVED_BY_MODPROBE |
| etc/init/netmgrd.rc:56 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; BUILTIN_RMNET_PERF_INSERTION_PARAM_NOT_EQUIVALENT |
| etc/init/netmgrd.rc:57 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; BUILTIN_RMNET_PERF_INSERTION_PARAM_NOT_EQUIVALENT |
| etc/init/netmgrd.rc:60 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; BUILTIN_RMNET_PERF_INSERTION_PARAM_NOT_EQUIVALENT |
| etc/init/netmgrd.rc:61 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; BUILTIN_RMNET_PERF_INSERTION_PARAM_NOT_EQUIVALENT |
| etc/init/netmgrd.rc:64 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/netmgrd.rc:65 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL |
| etc/init/netmgrd.rc:68 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules | OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW; BUILTIN_RMNET_CANNOT_BE_REMOVED_BY_MODPROBE |
| etc/init/netmgrd.rc:69 | PROPERTY_CONDITIONAL | rmnet_perf | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL; MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW; BUILTIN_RMNET_CANNOT_BE_REMOVED_BY_MODPROBE |
| etc/init/netmgrd.rc:72 | PROPERTY_CONDITIONAL | rmnet_offload | /vendor/lib/modules | NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY; OFFLOAD_EXACT_DRIVER_UNRESOLVED |
| etc/init/netmgrd.rc:73 | PROPERTY_CONDITIONAL | rmnet_offload | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY; OFFLOAD_EXACT_DRIVER_UNRESOLVED |
| etc/init/netmgrd.rc:76 | PROPERTY_CONDITIONAL | rmnet_offload | /vendor/lib/modules | NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY; MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW; OFFLOAD_EXACT_DRIVER_UNRESOLVED |
| etc/init/netmgrd.rc:77 | PROPERTY_CONDITIONAL | rmnet_offload | /vendor/lib/modules/5.4-gki | 5_4_GKI_SEARCH_ROOT_NOT_VERIFIED; NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY; MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW; OFFLOAD_EXACT_DRIVER_UNRESOLVED |

## Safety decision

Confirmed source config and linked symbols for built-in drivers are NOT equivalent to original insmod/modprobe return semantics, init unload/reload or insertion parameters. Original 26 audio actions expand to 29 dependencies; no proof of audio DSP/codec/HAL runtime. Generic WLAN built-in config is NOT proof two QCA KO variant paths work. /system pronto factory KO and old 5.4-gki paths remain unknown, not proved absent. Never delete RC commands or transplant original KOs.

Bounded 100% source inventory triage is not ROM completion or runtime compatibility. RELEASE NO GO. No firmware image, kernel, stock init, module or device modifications.
