# M6 milestone: bounded 100% source checks, NOT device-release completion

Date 2026-11-22 UTC+07. Target is Xiaomi 17 HyperOS4 **CNXM Android17** to Redmi K40S/POCO F4 `munch`; base remains CNXM. All investigations read-only on PC; no ROM/phone modifications.

## 100% milestone 1 — three implicit audio dependencies

**100% (3/3) completed for pinned source-to-trial-linked-symbol evidence ONLY; 0/3 verified on device.**

| Stock early-init transitive dependency | Pinned Kbuild/config evidence | Linked kernel v2 System.map symbols | Runtime |
|---|---|---|---|
| `audio_swr_ctrl.ko` | `CONFIG_SOUNDWIRE_MSTR_CTRL=y`, `swr-mstr-ctrl.o` | `swrm_probe`, `swrm_remove` | UNKNOWN |
| `audio_mbhc.ko` | `CONFIG_SND_SOC_WCD_MBHC=y`, `CONFIG_SND_SOC_WCD_MBHC_ADC=y`, `wcd-mbhc-v2.o` and `wcd-mbhc-adc.o` | `wcd_mbhc_init`, `wcd_mbhc_deinit`, `wcd_mbhc_adc_init` | UNKNOWN |
| `audio_wcd9xxx.ko` | `CONFIG_SND_SOC_WCD9XXX_V2=y`, `CONFIG_WCD9XXX_CODEC_CORE_V2=y`, `wcd9xxx-soc-init.o`, `wcd9xxx-core-init.o` | `wcd9xxx_soc_init`, `wcd9xxx_core_init`, `wcd9xxx_irq_drv_init` | UNKNOWN |

Exact source: `LineageOS/android_kernel_xiaomi_sm8250` commit `6b34d24765327d746074c8e53b5ad0d24a51acc7`, five original Git blobs SHA1 independently checked and embedded in `research/kernel-m6-audio-pinned-v1.json`. Image provenance `3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5`; v2 source report `logs/compat-lab/kernel/m6-three-audio-extra-source-symbol-v2.json`. Older v1 report had an incorrect `noImageBuilt:false` field; v2 explicitly corrects it to `true` without rewriting v1. Both require runtime validation. Source evidence cannot prove module load order, successful probe, audio HAL, DSP firmware, or compatibility with stock 4.19.157 `.ko`.

## 100% milestone 2 — five original init names outside audited vendor KO filenames

**100% (5/5) source-disposition classification only; 3/5 linked/configured *candidates*, 0/5 proven runtime-equivalent.**

| Name | Static source finding | Follow-up / NO GO |
|---|---|---|
| `pronto_wlan.ko` | Property-triggered original `/system/lib/modules/pronto/pronto_wlan.ko con_mode=5` | Actual original `/system` KO existence not confirmed; firmware mode path untested |
| `qca_cld3_wlan.ko` | `CONFIG_QCA_CLD_WLAN=y`, `hdd_wlan_startup` linked | Vendor modprobe semantics, firmware and hardware startup unproven |
| `rmnet_core.ko` | `CONFIG_RMNET=y`, `rmnet_vnd_newlink` linked | Built-in, module command cannot be assumed equivalent |
| `rmnet_ctl.ko` | `CONFIG_RMNET_CTL=y`, `rmnet_ctl_register_client` linked | Modem control path and init command behavior untested |
| `rmnet_offload.ko` | Exact `CONFIG_RMNET_OFFLOAD` not declared and `rmnet_offload_init` symbol not found | Conditional load/remove still unresolved; alternative IP accelerator drivers are not automatically equivalent |

Source audit confirms 10 actual vendor init references to these names, original seven init RC source SHA-256 checks and kernel output hashes. The file is `logs/compat-lab/kernel/m6-nonstock-five-init-module-source-triage-v1.json`. No init line was deleted or edited.

## Quality gates and release status

- **91/91 configured offline QA checks executed**; this is not 91/91 release PASS. Many intentionally return source-only, UNKNOWN, INCOMPATIBLE or HARDWARE_NO_GO. The QA overall verdict is **BLOCKED**, with eight release blockers.
- Original vendor 44 `.ko` were built for kernel 4.19.157 and cannot directly load into trial 4.19.325. Original `modules.dep` preview: 131 dependency edges; 26 original `early-init` names require 29 transitive entries (including these three). Their runtime behavior remains unverified.
- Trial charging DTBO still lacks 15 JEITA/step-charge/BQ2597x property names. Exact battery variant and driver thresholds are not validated.
- Original OEM vbmeta does not trust the research boot images, Android17 Runtime APEX/e2fsck and SELinux/CTS are not runtime-proven.

### Eight release blockers currently reported by the actual QA

1. Official libvintf/checkvintf integration — INCOMPATIBLE.
2. SELinux official source and CTS neverallow compliance — UNKNOWN.
3. APEX APK platform trust and Android17 linker — SOURCE_LEVEL_ONLY.
4. Donor schedulerservice runtime/ABI — LOW_RISK_STATIC_ONLY.
5. Complete APEX and device-matrix runtime match — UNKNOWN.
6. Android17 netbpfload kernel minimum with stock 4.19.157 — FAIL.
7. Full Vietnamese / international apps / China debloat — UNKNOWN.
8. Hardware boot test — NOT_ATTEMPTED.

These eight are the defined QA release blockers. Additional charging, stock module ABI and OEM AVB vetoes are enforced as hardware NO GO gates, not counted as additional items in the eight-name release list.

## Next verifiable milestones (not yet 100%)

- P0: identify original real device DTB/DTBO selection and battery 600/800/1000 table, then prove charger driver semantics, not just source bytes.
- P0: obtain actual `/system` original module evidence for pronto, determine offload and stock module-loader semantics, verify all audio dependency driver builds against the exact kernel branch; source object presence alone is not enough.
- P0: independent enforcement/CTS, official VINTF with SKU/APEX runtime and Android17 kernel minimum without spoofing version acceptance.
- P1: verified AVB bootchain/security plan with backup/restore and separately approved **reversible** hardware testing; do not flash donor hardware images or unsafely transplant battery curves.

**Decision: SOURCE MILESTONES 3/3 AND 5/5 COMPLETE; PHYSICAL ROM RELEASE NO_GO / NOT FLASHABLE.**

Reproducibility: `node tools/compat-lab/audit-m6-three-audio-extras.js --verify`; `node tools/compat-lab/audit-m6-five-nonstock-init-names.js --verify`; `node tools/compat-lab/qa-gates.js`.
