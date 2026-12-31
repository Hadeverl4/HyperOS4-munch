# Vendor module init action trigger contexts

**READ ONLY. Not proof of successful boot or guaranteed bootloop.**

- POST_FS: **4** commands
- PROPERTY_CONDITIONAL: **17** commands
- EARLY_INIT: **1** commands
- BOOT: **6** commands

| File: command line | trigger | modules | risk flag |
|---|---|---|---|
| etc/init/exfat.rc:2 | on post-fs | exfat | BOOT_PHASE_ACTION |
| etc/init/hw/init.qcom.rc:727 | on property:vendor.wifi.ftmd.load=true | pronto_wlan | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/hw/init.target.rc:38 | on early-init | audio_q6_pdr, audio_q6_notifier, audio_snd_event, audio_apr, audio_adsp_loader, audio_q6, audio_native, audio_usf, audio_pinctrl_wcd, audio_pinctrl_lpi, audio_swr, audio_platform, audio_hdmi, audio_stub, audio_wcd_core, audio_wsa881x, audio_bolero_cdc, audio_wsa_macro, audio_va_macro, audio_rx_macro, audio_tx_macro, audio_wcd938x, audio_wcd938x_slave, audio_cs35l41, audio_tfa98xx, audio_machine_kona | BOOT_PATH_EARLY_HIGH_PRIORITY, LEGACY_KO_ABI_MISMATCH |
| etc/init/hw/init.target.rc:159 | on boot | qca_cld3_wlan | BOOT_ACTION |
| etc/init/hw/init.target.rc:188 | on boot | qca_cld3_qca6390, qca_cld3_qca6490 | BOOT_ACTION |
| etc/init/init.fpc1540_ko.rc:2 | on post-fs | fpc1540 | BOOT_PHASE_ACTION |
| etc/init/init.gf_spi_ko.rc:2 | on post-fs | gf_spi | BOOT_PHASE_ACTION |
| etc/init/netmgrd.rc:16 | on boot | rmnet_ctl | BOOT_ACTION |
| etc/init/netmgrd.rc:17 | on boot | rmnet_core | BOOT_ACTION |
| etc/init/netmgrd.rc:18 | on boot | rmnet_ctl | BOOT_ACTION |
| etc/init/netmgrd.rc:19 | on boot | rmnet_core | BOOT_ACTION |
| etc/init/netmgrd.rc:48 | on property:persist.vendor.data.shs_ko_load=1 | rmnet_shs | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:49 | on property:persist.vendor.data.shs_ko_load=1 | rmnet_shs | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:52 | on property:persist.vendor.data.shs_ko_load=0 | rmnet_shs | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_UNLOAD_INCOMPATIBILITY |
| etc/init/netmgrd.rc:53 | on property:persist.vendor.data.shs_ko_load=0 | rmnet_shs | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_UNLOAD_INCOMPATIBILITY |
| etc/init/netmgrd.rc:56 | on property:persist.vendor.data.perf_ko_load=3 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_PARAMETERS_INIT_REVIEW |
| etc/init/netmgrd.rc:57 | on property:persist.vendor.data.perf_ko_load=3 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_PARAMETERS_INIT_REVIEW |
| etc/init/netmgrd.rc:60 | on property:persist.vendor.data.perf_ko_load=2 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_PARAMETERS_INIT_REVIEW |
| etc/init/netmgrd.rc:61 | on property:persist.vendor.data.perf_ko_load=2 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_PARAMETERS_INIT_REVIEW |
| etc/init/netmgrd.rc:64 | on property:persist.vendor.data.perf_ko_load=1 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:65 | on property:persist.vendor.data.perf_ko_load=1 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:68 | on property:persist.vendor.data.perf_ko_load=0 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_UNLOAD_INCOMPATIBILITY |
| etc/init/netmgrd.rc:69 | on property:persist.vendor.data.perf_ko_load=0 | rmnet_perf | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT, BUILTIN_UNLOAD_INCOMPATIBILITY |
| etc/init/netmgrd.rc:72 | on property:persist.vendor.data.offload_ko_load=1 | rmnet_offload | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:73 | on property:persist.vendor.data.offload_ko_load=1 | rmnet_offload | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:76 | on property:persist.vendor.data.offload_ko_load=0 | rmnet_offload | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/netmgrd.rc:77 | on property:persist.vendor.data.offload_ko_load=0 | rmnet_offload | MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT |
| etc/init/slad.rc:17 | on post-fs-data | sla | BOOT_PHASE_ACTION, LEGACY_KO_ABI_MISMATCH |

## Boot compatibility implications
- EARLY_INIT audio module chain should be reconciled before focusing only on performance RMNET property toggles.
- BOOT rmnet_ctl/core actions may run during boot despite kernel builtin options; check actual vendor modprobe exit behavior.
- PROPERTY_CONDITIONAL performance RMNET actions can also fire during startup if trigger properties are set; not safe to classify as late-only.
- POST_FS fingerprint and SLA module actions still reference original stock 4.19.157 modules; presence of kernel builtin flags is not runtime proof.

No init.rc or driver was modified. Source file hashes and exact line numbers are recorded in JSON.
