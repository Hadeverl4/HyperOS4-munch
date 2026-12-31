# M6 major milestone — K40S 44-module / init trigger dependency GO-NO-GO

Date: 2026-11-22 (Vietnam UTC+07). **MAJOR SOURCE RECONCILIATION DONE; NO FLASHABLE/BOOTABLE ROM.**

## Verified source inventory

- Original stock vendor module manifest: 44 `.ko` with original 4.19.157 `vermagic`; none directly ABI-compatible with trial kernel v2 4.19.325. Do not attempt to load original 44 KOs into the trial kernel.
- The previously source-audited `modules.dep` and `modules.load` previews each contain 44 entries. The new M6 analyzer reconstructed 131 dependency edges, found no cycles and identified 23 edges where `modules.load` lists a consumer before its dependency. **This is a historical source-list observation, not proof of failed loading or the actual loader execution order.** Original raw `modules.dep`/`modules.load` files are not currently mounted in the workspace; proof is limited to the previously audited manifest.
- Rechecked actual original SHA256 of seven stock `vendor/etc/init/*.rc` files and matched 28 module load/removal command texts and trigger lines. Trigger distribution: 1 EARLY_INIT, 6 BOOT, 4 POST_FS and 17 PROPERTY_CONDITIONAL. 54 module-name references.

## Critical source gap: audio early init

- The original single `early-init` vendor action explicitly names 26 audio modules. Its source dependency closure in `modules.dep` contains 29 modules.
- Three dependency-only modules not explicitly named in that command: `audio_swr_ctrl.ko`, `audio_mbhc.ko`, `audio_wcd9xxx.ko`.
- Prior kernel v2 source checks identified potential built-in candidates for 26 explicit audio names, but this is not proof that the three dependency-only modules, complete codec chain, DSP firmware or vendor audio HAL work at runtime. Blindly deleting the original `modprobe` call is not an acceptable fix.

## Other pre-boot/init risks

- RMNET PERF/SHS built-in with `CONFIG_RMNET_PERF=y` and `CONFIG_RMNET_SHS=y`: four original unload requests and four parameterized module-load requests are not semantically interchangeable with built-ins. The vendor `init` original has not been rewritten.
- Five init-requested module names do not appear in the audited 44 stock `.ko` filenames: `pronto_wlan`, `qca_cld3_wlan`, `rmnet_core`, `rmnet_ctl`, `rmnet_offload`. These may refer to another partition/module location or built-in drivers; absence from the 44-vendor list is NOT proof absence on device.
- 34/44 stock `.ko` files are explicitly named by init; another 10 are not directly named there. Presence in `modules.load` does not prove it is automatically executed.
- Kernel, charger driver, Wi-Fi, display/touch, fingerprint, modem and audio compatibility still require separate validation. Source config or linked object is not functional proof.

## Safety / QA

- Offline QA executed **89 gates**, **8 hard release blockers**, **overall BLOCKED**.
- New M6 gates: source inventory/131-edge/28-trigger provenance `PASS_SOURCE_ONLY`; early audio dependency/44 ABI/RMNET semantics `HARDWARE_NO_GO`.
- Windows Python and Docker daemon are unavailable in this environment. The QA now requires an independent Node.js SELinux V4 mapping byte-for-byte source re-derivation from the pinned V2 and donor 34 mappings (all 5 outputs matched); original Python verify is also called when installed. **This is not SELinux neverallow or CTS PASS.**
- No modified firmware or boot images, kernel binary, original vendor init, original module files, vbmeta, phone data, or device bootloader. No connected-device test.

## Engineering priorities

1. P0: validate whether the 29-module audio dependency closure has equivalent compiled/in-kernel drivers and exact probe/firmware/codec support, with real load order determined by source and later runtime logs.
2. P0: reconcile original boot-triggered WLAN/RMNET and post-fs fingerprint modules, including module source paths across partitions and built-in command semantics. Avoid changing init until driver build and rollback plan exist.
3. P0: complete safe charging DTBO driver binding, battery profile/temperature tables and kernel driver mapping from the prior M6 charging milestone.
4. P1: AOSP Android17 first-stage APEX/fsck, source SELinux/CTS and vendor VINTF, OEM AVB and explicit backup/recovery with separate consent before any hardware experiment.

## Evidence

- `logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json` and `.md`
- `logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json`
- `logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json`
- `logs/compat-lab/kernel/init-module-trigger-context-v1.json`
- `logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json`
- `logs/compat-lab/qa-gates.json`
- `tools/compat-lab/audit-m6-module-init-dependencies.js`
- `tools/compat-lab/verify-selinux-v4-portable.js`

**DECISION: NO_GO_44_KO_ABI_AND_INIT_BUILTIN_SEMANTICS_UNVERIFIED.** Not a device release candidate.
