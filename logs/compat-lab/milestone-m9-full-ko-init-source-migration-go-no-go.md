# M9 major milestone — 44 OEM stock KO and 28 original vendor init actions, full source migration preflight

Date: 2026-11-23 (Asia/Ho_Chi_Minh). **Bounded source inventory triage DONE; kernel/ROM boot and runtime compatibility NOT READY. NO FLASH.**

## What has actually been completed

- **44/44** authentic K40S stock kernel module names and original `.ko` SHA256/4.19.157 module vermagic records source-audited and placed in an actionable decision matrix. **0/44 old vendor KO binaries are directly ABI compatible with trial 4.19.325**. The fact that a built-in candidate exists does not make an old `.ko` portable.
- **28/28** original vendor `init` load/removal commands rechecked against exact bytes and SHA256 of **7 authentic vendor RC files**, original triggers and line numbers, spanning **54 module references**. The source-only decisions deliberately approve **0/28** commands for automatic edits/removal.
- Source evidence for **32/44 stock KO driver candidates**: **26 original early-init audio objects plus 3 audio transitive dependencies**, all source-pinned to the exact trial kernel; **3 additional directly configured and linked built-ins** `CONFIG_EXFAT_FS=y`, `CONFIG_RMNET_PERF=y`, `CONFIG_RMNET_SHS=y`. These are source candidates only, **not 32 working modules**.
- Remaining **12 stock KOs with no exact pinned built-in equivalence evidence in this audit** (not proof drivers are absent): `fpc1540.ko`, `fragmentize.ko`, `gf_spi.ko`, `gspca_main.ko`, `lcd.ko`, `llcc_perfmon.ko`, `mpq-adapter.ko`, `mpq-dmx-hw-plugin.ko`, `qca_cld3_qca6390.ko`, `qca_cld3_qca6490.ko`, `rdbg.ko`, `sla.ko`.

## Boot/early-init and module-command pitfalls now pinned per action

| Original phase | Actions | Primary risk |
|---|---:|---|
| EARLY_INIT | 1 | Single source command names 26 audio modules; source dep closure 29; codec DSP firmware probe and HAL unknown |
| BOOT | 6 | QCA WLAN variant module names and RMNET core/CTL built-in commands are not proven modprobe equivalents |
| POST_FS | 4 | exfat is kernel built-in, but old insmod call is not equivalent; fingerprint and SLA module/HAL behavior unknown |
| PROPERTY_CONDITIONAL | 17 | Runtime-triggered RMNET PERF/SHS load/unload/parameters, offload unknown and factory-mode `pronto_wlan` path |

- Original command split is **5 `insmod`, 23 `modprobe`**, including **6 remove requests**. Of these, **4 `rmnet_perf`/`rmnet_shs` remove requests cannot unload a built-in kernel implementation**. Another **4** requests dynamically specify `rmnet_perf` insertion parameters; built-in config does not automatically reproduce this behavior. A separate `pronto_wlan` factory-mode insmod uses `con_mode=5`, but the corresponding `/system` file's existence has not been proven.
- **10 original init actions explicitly search `/vendor/lib/modules/5.4-gki`**, 17 search `/vendor/lib/modules`, and 1 references `/system/lib/modules/pronto`. These are **original RC text locations**, not evidence that those source directories exist or contain valid modules for the current target.
- `qca_cld3_qca6390.ko` and `qca_cld3_qca6490.ko` are two distinct stock entries. Generic trial `CONFIG_QCA_CLD_WLAN=y` and linked HDD startup symbol do not establish their exact variant behavior. Original `rmnet_offload` direct source support and system `pronto_wlan` remain unresolved, not declared absent.

## Reproducible files

- Source triage: `logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json`.
- Per-action readable table: `logs/compat-lab/kernel/m9-module-init-migration-decision-v1.md`.
- Read-only generator and verifier: `node tools/compat-lab/audit-m9-ko-init-migration.js --verify`. It independently regenerates **both** exact reports from historical vendor inventory / 7 original RC source hashes / M6 pinned audio+five nonvendor names / kernel v2 Image, config and System.map. No published M6 files were overwritten.
- Whole-project `node tools/compat-lab/qa-gates.js`: **98 QA gate records, 8 release blockers, overall `BLOCKED` / explicitly not flashable.** M9 adds the verified `PASS_SOURCE_ONLY` inventory gate and the `HARDWARE_NO_GO` ABI/module lifecycle gate. QA gate count is not ROM completion percent.
- Trial and OEM firmware source images, all original `init.rc` files, the 44 original KO binaries and actual phone were left unchanged. No kernel binary rebuild, old module ABI rewrite, AVB bypass, unlock or flash was executed.

## Real next critical engineering tasks

1. For **12 unproven stock KOs** gather exact source build flags and linked probes/other supported drivers for fingerprint, WLAN two variants, display, multimedia, SLA; do not infer runtime from names.
2. For the **single EARLY_INIT audio** action, prove device tree/audio HAL/DSP firmware dependency resolution with valid trial kernel-built drivers and a recoverable test plan, rather than removing the modprobe command.
3. Design and review **per-command init migration semantics** for **4 builtin RMNET unload + 4 parameter insertions**, 10 legacy `5.4-gki` fallback requests, `pronto_wlan` factory path. No edits to original vendor init until approved and rollback ready.
4. Preserve M8 battery-profile and +50mV maximum-voltage HARDWARE_NO_GO; clear official VINTF/SELinux/CTS/Android17 APEX/AVB/first-stage separately; only afterward consider an explicitly authorized, backup-backed physical boot test.

**M9 release decision: `NO_GO_44_LEGACY_KO_ABI_AND_28_ORIGINAL_INIT_SEMANTICS_UNVERIFIED`.** 100% inventory source classification is bounded by the 44 KO and 28 init actions. It does NOT mean the ROM is 100% or 60% flash-ready.
