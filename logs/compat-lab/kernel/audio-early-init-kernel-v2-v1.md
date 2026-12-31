# Stock munch early-init audio vs kernel v2 compiled built-in candidates

**Source-only, not a runtime/ABI compatibility pass.**

- Stock audio module requests in early-init: 26
- Kernel v2 techpack audio built-in archives inspected: 15
- Candidate mapping without object/symbol: 0
- All original .ko still target 4.19.157, whereas kernel v2 is 4.19.325.

| Stock .ko | Kernel v2 compiled object candidate | Evidence |
|---|---|---|
| audio_q6_pdr.ko | techpack/audio/dsp/audio_pdr.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_q6_notifier.ko | techpack/audio/dsp/audio_notifier.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_snd_event.ko | techpack/audio/soc/snd_event.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_apr.ko | techpack/audio/ipc/apr.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_adsp_loader.ko | techpack/audio/dsp/adsp-loader.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_q6.ko | techpack/audio/dsp/q6audio-v2.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_native.ko | techpack/audio/dsp/codecs/audio_native.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_usf.ko | techpack/audio/dsp/usf.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_pinctrl_wcd.ko | techpack/audio/soc/pinctrl-wcd.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_pinctrl_lpi.ko | techpack/audio/soc/pinctrl-lpi.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_swr.ko | techpack/audio/soc/soundwire.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_platform.ko | techpack/audio/asoc/platform_init.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_hdmi.ko | techpack/audio/asoc/codecs/msm_hdmi_codec_rx.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_stub.ko | techpack/audio/asoc/codecs/msm_stub.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_wcd_core.ko | techpack/audio/asoc/codecs/wcd9xxx-core-init.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_wsa881x.ko | techpack/audio/asoc/codecs/wsa881x.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_bolero_cdc.ko | techpack/audio/asoc/codecs/bolero/bolero-cdc.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_wsa_macro.ko | techpack/audio/asoc/codecs/bolero/wsa-macro.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_va_macro.ko | techpack/audio/asoc/codecs/bolero/va-macro.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_rx_macro.ko | techpack/audio/asoc/codecs/bolero/rx-macro.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_tx_macro.ko | techpack/audio/asoc/codecs/bolero/tx-macro.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_wcd938x.ko | techpack/audio/asoc/codecs/wcd938x/wcd938x.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_wcd938x_slave.ko | techpack/audio/asoc/codecs/wcd938x/wcd938x-slave.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_cs35l41.ko | techpack/audio/asoc/kona.o | INDIRECT_KONA_SYMBOL_AND_OBJECT_PRESENT |
| audio_tfa98xx.ko | techpack/audio/asoc/codecs/tfa9874/src/tfa98xx.o | OBJECT_IN_BUILTIN_ARCHIVE |
| audio_machine_kona.ko | techpack/audio/asoc/kona.o | INDIRECT_KONA_SYMBOL_AND_OBJECT_PRESENT |

## Important limitations
- A built-in object in the experimental kernel is source/link evidence only; not proof of ABI, firmware, device-tree or ALSA control compatibility.
- The original init still invokes modprobe for 26 4.19.157 modules. The command semantics and timeouts remain unresolved.
- The cs35l41 candidate is an indirect cs35l41_init function in compiled kona.o, not a standalone cs35l41.o replacement.
- Stock vendor audio HAL/ADSP calibration and module runtime must be compared independently before a hardware test.
- Do not drop init module commands, remove stock .ko, or force insecure AVB/SELinux during this study.
