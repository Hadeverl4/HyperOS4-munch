# HyperOS 3 Xiaomi.eu reference study — Xiaomi 17 (pudding)

**Status:** IN PROGRESS (download and source audit); no ROM transplant approved.

## Decision and constraints

- The *product* is HyperOS 4 Android 17, donor China OS4.0.6.0.XPCCNXM on Redmi K40S/POCO F4 (munch).
- HyperOS 3 Android 16 source pair is **research-only** to reveal a Xiaomi.eu-style internationalization delta for the same device/version.
- Xiaomi 17 Android 17 Global remains a secondary reference for Android 17 languages and international app resources; NOT the system baseline.
- Xiaomi.eu is a third-party distribution. Do not run bundled installer scripts, reuse its proprietary code indiscriminately, or presume patch redistributability. Only transfer approved, compatible configurations or independently created translations/overlays.
- No flash, bootloader, AVB/SELinux bypass, erase, phone modifications, or overwriting existing product v2/v3.

## Matched pair (Android 16 / same build)

| Property | Xiaomi 17 China stock | Xiaomi.eu |
| --- | --- | --- |
| Version | OS3.0.319.0.WPCCNXM | OS3.0.319.0.WPCCNXM |
| ZIP | pudding-ota_full-OS3.0.319.0.WPCCNXM-user-16.0-95932c9372.zip | xiaomi.eu_PUDDING_OS3.0.319.0.WPCCNXM_16_b571666022.zip |
| Expected length, bytes | 8076213155 | 8434839207 |
| Published digest | MD5 95932c93728a7c883375278e52dc9402 | SHA256 1e8683e584689da58c4b83cfce775b4500ad1a6458461b8efc1167228154ceb5 |
| Research source | Xiaomi cdnorg.d.miui.com OTA | Xiaomi.eu SourceForge official mirror |
| Verified so far | Live HTTP HEAD length + 206 byte-range | Live HTTP HEAD length + 206 byte-range |
| Entire ZIP checksum | PENDING | PENDING |

- Published Xiaomi China build and MD5: https://xmfirmwareupdater.com/hyperos/pudding/stable/OS3.0.319.0.WPCCNXM/
- Published Xiaomi.eu ZIP/SHA256: https://sourceforge.net/projects/xiaomi-eu-multilang-miui-roms/files/xiaomi.eu/HyperOS-STABLE-RELEASES/HyperOS3.0/xiaomi.eu_PUDDING_OS3.0.319.0.WPCCNXM_16_b571666022.zip/download

## Required evidence-based comparison

| Dimension | Questions for 3 China -> 3 Xiaomi.eu | Safe Android17 handling |
| --- | --- | --- |
| Language | Which package resource tables/overlay locales changed to include vi? Are Vietnamese strings complete? | Check strings and resource schema in Android17 separately; create independent localization where permitted |
| Google | Which GMS/GSF/Store/account components, privapp rights and sysconfig rules changed? | Match Android17 package names, API 37 requirements, signature, sharedUID, permission XML; check for duplicates |
| CN cleanup | Which package IDs and services disappeared; which remained as dependencies? | Candidate-only removals until framework/DEX/IPC and runtime checks |
| International UX | ThemeManager/SecurityCenter/settings/region/keyboard features & changed props | Do not replace platform apps across Android version with mismatched signer/sharedUID |
| System patches | Differences in init, SELinux, overlay, framework, libc or services | Descriptive comparison only; never binary-port Android16 patches to Android17 |

## Procedure

1. Finish the matched downloads with byte-range guards. Treat segment files and assembled partial ZIPs as **untrusted**.
2. Confirm entire China MD5 and Xiaomi.eu SHA256, then scan archive directory, not executing any scripts. Script: `tools/compat-lab/audit-hyperos3-pair.py`. Output: `logs/compat-lab/hyperos3-pudding-china-vs-eu-zip-audit.{json,md}`.
3. Since stock China OTA may contain `payload.bin` and the Xiaomi.eu ZIP may use partition images, do not interpret archive-level file-name differences as changes to APKs. Normalize extracted/read-only partitions before comparing app data.
4. Inventory package IDs, APK certificates, `sharedUserId`, version/SDK, `resources.arsc` language coverage, privileged permission XML, RRO, build properties, app dependencies and init.
5. Produce a package-by-package diff labeled `KEEP`, `CANDIDATE_TRANSLATE`, `CANDIDATE_INTERNATIONAL_APP`, `CANDIDATE_REMOVE`, `UNKNOWN_KEEP`. A removal is never approved solely by its absence in the Xiaomi.eu ROM.
6. Map findings to Android17 original CNXM sources. Integrate only reversible independently reviewed overlays into a **new** image, once tests prove compatibility, preserving original images.

## Current development proof and blockers

- Main CNXM port has QA 62 checks / 8 release blockers at CP-0265; these values are historical baseline until QA rerun.
- Original donor apps needing Vietnamese coverage: Android framework, Settings, SystemUI, SecurityCenter and ThemeManager in the scanned set.
- Original CN candidate review count: 21; **zero approved removals**.
- Android17 trial GmsCore and `vi-VN` overlay exists, but Android runtime/boot behavior not verified.
- Boot/AVB/kernel/HAL/SELinux and device validation are still separate blockers.
- This document is planning/evidence scope, **NOT** a finding that Xiaomi.eu changes have been diffed or that a flashable ROM exists.
