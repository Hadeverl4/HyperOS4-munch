# Munch stock vendor modules versus experimental kernel

READ-ONLY PC evidence, no flash/driver module loaded.

- Original vendor .ko: 44
- Trial kernel: 4.19.325, original vendor compiled for stock 4.19.157.
- Vendor init insmod/modprobe commands scanned: 28

## Observed .ko vermagic
| vermagic | count |
|---|---:|
| 4.19.157-perf-ge7d64d2c1baa SMP preempt mod_unload modversions aarch64 | 44 |

## Init module-loading commands
| File | Line | Command |
|---|---:|---|
| etc/init/exfat.rc | 2 | insmod /vendor/lib/modules/exfat.ko |
| etc/init/hw/init.qcom.rc | 727 | insmod /system/lib/modules/pronto/pronto_wlan.ko con_mode=5 |
| etc/init/hw/init.target.rc | 38 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules audio_q6_pdr audio_q6_notifier audio_snd_event audio_apr audio_adsp_loader audio_q6 audio_native audio_usf audio_pinctrl_wcd audio_pinctrl_lpi audio_swr audio_platform audio_hdmi audio_stub audio_wcd_core audio_wsa881x audio_bolero_cdc audio_wsa_macro audio_va_macro audio_rx_macro audio_tx_macro audio_wcd938x audio_wcd938x_slave audio_cs35l41 audio_tfa98xx audio_machine_kona |
| etc/init/hw/init.target.rc | 159 | exec_background u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/ qca_cld3_wlan |
| etc/init/hw/init.target.rc | 188 | exec_background u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/ qca_cld3_qca6390 qca_cld3_qca6490 |
| etc/init/init.fpc1540_ko.rc | 2 | insmod /vendor/lib/modules/fpc1540.ko |
| etc/init/init.gf_spi_ko.rc | 2 | insmod /vendor/lib/modules/gf_spi.ko |
| etc/init/netmgrd.rc | 16 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules rmnet_ctl |
| etc/init/netmgrd.rc | 17 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules rmnet_core |
| etc/init/netmgrd.rc | 18 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/5.4-gki rmnet_ctl |
| etc/init/netmgrd.rc | 19 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/5.4-gki rmnet_core |
| etc/init/netmgrd.rc | 48 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules rmnet_shs |
| etc/init/netmgrd.rc | 49 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/5.4-gki rmnet_shs |
| etc/init/netmgrd.rc | 52 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -r -d /vendor/lib/modules rmnet_shs |
| etc/init/netmgrd.rc | 53 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -r -d /vendor/lib/modules/5.4-gki rmnet_shs |
| etc/init/netmgrd.rc | 56 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -d /vendor/lib/modules rmnet_perf rmnet_perf_ingress_deag=N |
| etc/init/netmgrd.rc | 57 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -d /vendor/lib/modules/5.4-gki rmnet_perf rmnet_perf_ingress_deag=N |
| etc/init/netmgrd.rc | 60 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -d /vendor/lib/modules rmnet_perf rmnet_perf_opt_mode="udp" |
| etc/init/netmgrd.rc | 61 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -d /vendor/lib/modules/5.4-gki rmnet_perf rmnet_perf_opt_mode="udp" |
| etc/init/netmgrd.rc | 64 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules rmnet_perf |
| etc/init/netmgrd.rc | 65 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/5.4-gki rmnet_perf |
| etc/init/netmgrd.rc | 68 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -r -d /vendor/lib/modules rmnet_perf |
| etc/init/netmgrd.rc | 69 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -r -d /vendor/lib/modules/5.4-gki rmnet_perf |
| etc/init/netmgrd.rc | 72 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules rmnet_offload |
| etc/init/netmgrd.rc | 73 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -a -d /vendor/lib/modules/5.4-gki rmnet_offload |
| etc/init/netmgrd.rc | 76 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -r -d /vendor/lib/modules rmnet_offload |
| etc/init/netmgrd.rc | 77 | exec u:r:vendor_modprobe:s0 -- /vendor/bin/modprobe -r -d /vendor/lib/modules/5.4-gki rmnet_offload |
| etc/init/slad.rc | 17 | insmod /vendor/lib/modules/sla.ko |

## Missing-driver candidates from prior kernel report
| Name | Explicit init refs |
|---|---:|
| audio_cs35l41.ko | 1 |
| fragmentize.ko | 0 |
| gspca_main.ko | 0 |
| lcd.ko | 0 |
| llcc_perfmon.ko | 0 |
| mpq-adapter.ko | 0 |
| rdbg.ko | 0 |
| sla.ko | 1 |

**WARNING:** Not evidence of a bootable ROM, working charger or working hardware. Do not remove modules or disable verification without consent and a restore plan.
