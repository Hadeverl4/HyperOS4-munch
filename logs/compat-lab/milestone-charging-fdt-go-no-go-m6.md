# M6 milestone — Original munch charging DTBO and vendor_boot source bindings

Date 2026-11-22 (UTC+07). **M6 charging source-binding milestone DONE; device boot and ROM release remain NO GO.**

## Original input provenance

- Original munch source dtbo.img: 27 stock DTBO entries; per-entry SHA256 rechecked against independent earlier DTBO audit. The structurally closest match to experimental munch overlay is entry 16. Structural similarity does not establish actual board/overlay selection.
- Entry 16: 18 original charging property instances / 15 unique names — 12 battery JEITA FCC/FV, step charge, cold-step charge tables under fragment@118 and six zero-byte BQ2597x master/slave boolean flags under fragments@113 and @116. Raw values, paths, and BE 32-bit cells are recorded and source-byte compared in m6-charging-dtbo-raw-provenance-v1.json.
- The trial overlay is still missing all 15 original unique charging property names. No raw values or flags have been ported or guessed.

## FDT external fixups, resolved against OEM source base DTBs

- The stock DTBO entry16 fragments use target phandle placeholder 0xffffffff, not directly resolved targets.
- The associated external fixup symbols are fragment@113 -> qupv3_se15_i2c, fragment@116 -> qupv3_se11_i2c, fragment@118 -> soc.
- Original signed-firmware vendor_boot v3 file SHA256: a5d0bafe80d6beaf95fcf8b30d05ef845e06349ed437aaad27e7b23b8d0abeb4. DTB section 1,613,352 bytes, consisting of four contiguous valid FDT records.
- The first three SoC DTBs are Qualcomm Kona v2.1, v2 and v1. In all three, the symbols point respectively to /soc/i2c@884000 (phandle 1504), /soc/i2c@a8c000 (phandle 1492), and /soc (phandle 854). The fourth tiny 173-byte FDT contains no symbols and is not being treated as an additional complete SoC variant.
- This validates exact **source symbol-to-node resolution** in three original base DTBs; it does NOT prove runtime overlay application, kernel charger driver binding, active battery profile, real handset variant, or trial kernel support.

## Offline QA and safety decision

- The QA suite ran to completion with **87 offline gates**, **8 hard release blockers**, and **overall BLOCKED**.
- Three new M6 checks: original charging DTBO exact source records PASS_SOURCE_ONLY, unresolved charger fixup and battery profile device-boot veto HARDWARE_NO_GO, authentic original vendor_boot symbol-to-node source proof PASS_SOURCE_ONLY.
- Windows host lacked Python; QA now uses the pre-existing local hyperos4-compat-lab Docker image for the exact SELinux v4 --verify script only when host Python is missing, with network disabled, read-only bind mount and no remote pulls. Full QA execution exit 0, overall QA verdict still BLOCKED.
- **HARDWARE NO GO:** 15 charging names absent in trial DTBO, active battery calibration/variant unverified, 44 vendor .ko have 4.19.157 ABI against trial kernel 4.19.325, 28 stock init module commands unresolved, OEM-signed AVB does not trust lab boot images, Android17 Runtime APEX/fsck, SELinux/CTS and real runtime remain unresolved.
- NO flash, ADB, phone access, unlock, vbmeta changes, original firmware overwrite, or charging value transplant occurred.

## Engineering next steps

1. Identify actual K40S hardware DTB/DTBO selector and 600/800/1000 battery profile from official source artifacts; inspect charger driver binding and safety limits. Do not blindly merge tables.
2. Reconcile 44 incompatible .ko and 28 init module load/remove commands to trial kernel v2 built-ins and outputs, prioritizing charging, display, audio, Wi-Fi and RMNET.
3. Validate Android17 first-stage Runtime APEX/fsck, real source SELinux neverallow, VINTF/CTS and a reversible AVB/backup plan before considering a separately approved hardware test.

Evidence: logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json; logs/compat-lab/m6-charging-overlay-binding-v1.json; logs/compat-lab/m6-vendorboot-base-dtb-bindings-v1.json; logs/compat-lab/qa-gates.json.

Tools: tools/compat-lab/audit-m6-charging-dtbo.js, audit-m6-dtbo-overlay-bindings.js, audit-m6-vendorboot-base-dtb.js.
