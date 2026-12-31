# M7 major milestone — authentic munch overlay identity, real charger driver and battery-profile drift

2026-11-22, Vietnam UTC+07. **M7 SOURCE-AND-BYTE COMPARISON DONE. HARDWARE/ROM BOOT: NO GO. NOTHING FLASHABLE.**

## What M7 actually resolved

1. **Authentic overlay identification, not only structural similarity.** All 27 OEM `dtbo.img` entries were individually SHA256 checked, structurally parsed and compared against the earlier inventory. Only entry index **16** has root model `Qualcomm Technologies, Inc. xiaomi munch` and only entry 16 declares `qcom,board-id = <50 0>`. The trial overlay also declares `munch` and `<50 0>`. The Android DTBO table entry `id=0/rev=0`; the board identity 50 is inside the FDT, **not** a bootloader entry ID. This verifies stock-source selection candidates, not which DTBO a particular physical handset bootloader applies.
2. **Correct munch charger driver lineage.** Seven independent SHA1-verifiable Git source blobs at `LineageOS/android_kernel_xiaomi_sm8250`, pinned commit `6b34d24765327d746074c8e53b5ad0d24a51acc7`: `drivers/power/supply/qcom/step-chg-jeita-munch.c`, `drivers/power/supply/ti/bq2597x_charger_munch.c`, their Kbuild Makefiles, `qpnp-smb5-munch.c`, `munch-sm8250.dtsi` and included `jeita-step-cfg-munch.dtsi`. Trial kernel config contains `CONFIG_QPNP_SMB5_MUNCH=y` and `CONFIG_BQ2597X_CHARGE_PUMP_STANDALONE_MUNCH=y`. Exact linked `System.map` symbols for `smb5_probe`, `bq2597x_charger_probe`, `read_range_data_from_node` were found. Build/source presence is not probe, hardware or thermal-behavior proof.
3. **Real battery-profile selection semantics identified in source.** The munch-specific driver reads `POWER_SUPPLY_PROP_RESISTANCE_ID`, computes `batt_id_ohms / 1000`, then selects a child of `qcom,battery-data` using `of_batterydata_get_best_profile`. Both OEM stock and trial DTBOs contain a `qcom,psyche` child with `qcom,batt-id-kohm = <100>` and `qcom,battery-type = "L10A_profile"`. This is an intentionally included `munch` battery DTS source despite the node's historic `psyche` name. **No real handset battery ID was measured**, so this node's runtime activation remains unverified.

## Critical true source drift (no value copying approved)

| Profile data directly used by examined munch step/JEITA driver | OEM vs trial | Differing 32-bit cells |
|---|---|---:|
| `qcom,jeita-fcc-ranges` | DIFFERENT | 2 / 18 |
| `qcom,jeita-fv-ranges` | DIFFERENT | 8 / 18 |
| `qcom,step-chg-ranges` | DIFFERENT | 10 / 15 |
| `qcom,cold-step-chg-ranges` | DIFFERENT | 1 / 6 |
| `qcom,max-voltage-uv` | DIFFERENT | 1 / 1 |

The original and trial `qcom,batt-id-kohm`, `qcom,battery-type` and `qcom,fastchg-current-ma` were byte-identical (3/8 tracked keys). All **five directly declared numeric source fields** in the pinned Lineage `jeita-step-cfg-munch.dtsi` byte-match trial DTBO — so the trial contains its own declared configuration, not an unintended serialization change. **None of the four standard charging tables byte-match OEM stock.** This is a real OEM-versus-Lineage configuration incompatibility requiring engineering and thermal safety review, not necessarily a corrupted file.

## Reinterpret the older 15 missing property names precisely

- Of the 15 OEM-only unique charging property names, **12** are `...-600/-800/-1000` suffix tables under the same `qcom,psyche` source node; the node also has four **unsuffixed** standard charging tables. The examined munch `step-chg-jeita-munch.c` directly reads all four standard names and none of the twelve exact suffixed names. Do **not** claim the suffix tables are globally unused or automatically safe to omit: only this named driver reader was examined, and other source/runtime paths need checking.
- The remaining **three unique names** are zero-byte TI BQ2597x boolean flags on both stock master and slave nodes (**six instances**). Specifically, `ti,bq2597x,bus-ocp-disable`, `ti,bq2597x,bus-ocp-alarm-disable`, and `ti,bq2597x,bus-ovp-alarm-disable` are present in stock but absent in both trial charger nodes. The pinned munch BQ driver reads them via `of_property_read_bool`; the included trial DTS lists them inside block comments. **These are explicit *disable* switches affecting protection/alarm features. DO NOT blindly copy the stock flags into the trial:** doing so can weaken bus over-current/over-voltage protection. No actual effect on the physical circuit was tested.
- Five total OEM battery-data-related FDT node paths were found, covering 21 charging range property instances; source includes legacy battery children as well as `qcom,psyche`. Existence of a child profile is not proof of actual battery selection.

## Reproducible evidence and safety

- Board/profile inventory `logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json` — 27 original records and exact source FDT hashes, repeatable `--verify`.
- Charger C/Kbuild/config/FDT evidence `logs/compat-lab/m7-munch-charger-profile-source-compat-v2.json` — original and trial 8 tracked property digests, 5 cell-level drift summaries, 7 Git blobs, trial kernel Image and System.map. V1 is retained as history; V2 corrects the BQ node count by excluding `__local_fixups__` pseudo-paths.
- Full QA **94 gates**, **8 release blockers**, overall **BLOCKED**. M7 adds: exact OEM board-id source `PASS_SOURCE_ONLY`, charger driver/source lineage `PASS_SOURCE_ONLY`, OEM-versus-trial charging profile and BQ safety `HARDWARE_NO_GO`. No release blocker was removed or reclassified as PASS.
- All source firmware images, trial ROM/images, kernel binary, original/init rc, OEM AVB and physical phone were left unchanged. No charging values or disable flags were ported. No root, unlock, flash or USB connection.

## Next work to advance actual flash readiness

1. Establish original physical device board-id, correct battery resistance/profile and chosen DTBO at runtime **by separately approved read-only evidence**; verify source DTS overlays merge and power-supply profile selector. Do not assume OEM `qcom,psyche` runtime active.
2. Review charging range tuple differences and driver limit checks against documented hardware and reversible validation plan; preserve electrical and thermal protections and avoid unsafe copying/overrides.
3. Resolve 44 stock vendor modules 4.19.157 vs trial kernel 4.19.325 and 28 original init module load actions; validate Wi-Fi/audio/modem/display before boot.
4. Resolve Android17 APEX/first-stage mount, official VINTF/SELinux compliance, OEM AVB trust, actual handset recovery/backup, then seek separate informed consent for any physical boot/flash experiment.

**Release decision:** `NO_GO_CHARGER_DRIVER_SOURCE_PROVEN_PROFILE_RUNTIME_AND_SAFETY_NOT_PROVEN`. M7 PC source milestone DONE; ROM NOT FLASHABLE. No percentage of entire ROM flash readiness is inferred from 94 QA checks.
