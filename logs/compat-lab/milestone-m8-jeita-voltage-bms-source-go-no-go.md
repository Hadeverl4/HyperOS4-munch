# M8 major milestone — battery ID selection and direct OEM-vs-trial JEITA/step-charging safety drift

Date: 2026-11-23 (Asia/Ho_Chi_Minh). **M8 read-only, pinned source range audit DONE; ROM BOOT/FLASH NO GO.**

## Critical source finding

The authentic OEM Munch `qcom,psyche` profile declares **qcom,max-voltage-uv = 4,440,000 µV (4.440 V)**, while the trial Munch LineageOS-kernel profile declares **4,490,000 µV (4.490 V)**. The **trial setting is 50,000 µV (50 mV) higher** than OEM for this *declared candidate profile*. That is not proof of real charged cell voltage, selected profile or safety. **Do not transplant or enable either configuration on hardware without signed-off charger/battery validation.**

All four direct `step-chg-jeita-munch.c` source reader properties in `qcom,psyche` differ OEM-to-trial. In total **21 of 57 32-bit cells differ** across four tables:

| Three-cell source table | Original / trial tuples | Changed 32-bit cells | Main material differences |
|---|---:|---:|---|
| `qcom,jeita-fcc-ranges` | 6 / 6 | 2 / 18 | Boundary 479/480 versus 480/481 in warm interval; same current values |
| `qcom,jeita-fv-ranges` | 6 / 6 | 8 / 18 | All six FV values adjusted, e.g. 4,415,000→4,450,000 µV for early ranges and 4,440,000→4,480,000 µV for warm range |
| `qcom,step-chg-ranges` | 5 / 5 | 10 / 15 | Higher OCV changeover points and increased current in three later stages: 7.92→8.22 A, 6.60→6.90 A, 5.28→5.58 A |
| `qcom,cold-step-chg-ranges` | 2 / 2 | 1 / 6 | Last high threshold 4,420,000→4,450,000 µV; current value unchanged |

`qcom,max-voltage-uv` differs by one additional 32-bit cell, **in addition to** the 21 changed cells across range tables.

## Driver ABI and data-shape semantics (source-only)

- Pinned kernel: `LineageOS/android_kernel_xiaomi_sm8250` commit `6b34d24765327d746074c8e53b5ad0d24a51acc7`. Two additional Git blobs (range header and batterydata selector) were SHA1 verified and saved at `research/kernel-m8-jeita-reader-pinned-v1.json`; original seven charger source blobs remain pinned from M7.
- `struct range_data` is **signed** `int low_threshold`, signed `int high_threshold`, unsigned `u32 value`. `read_range_data_from_node` checks a multiple-of-3 input, low<=high, ascending/nonoverlap order, then clamps to max threshold/value. `MAX_STEP_CHG_ENTRIES=6`; the separate `cold_step_chg_cfg` array capacity is **2** (`MAX_COLD_STEP_CHG_ENTRIES=2`). The common range-reader's explicit count guard uses **6**, not **2**, so it is unsafe to infer that it protects the cold array's smaller capacity. **Both actual OEM and trial source cold tables contain exactly 2 tuples**.
- The four original and four trial tables all pass this **bounded source tuple/order/count** check, and the script's source clamp projection predicts no input clamping for any of these tables. This does not prove driver loaded, actual battery matched, thermal sensors accurate or safe electrical limits.
- Both candidate profiles specify `qcom,batt-id-kohm=100` and parent `qcom,batt-id-range-pct=15`, hence the isolated profile is within **85–115 kΩ** in an illustrative source matching calculation. The driver reads real `POWER_SUPPLY_PROP_RESISTANCE_ID` and chooses the closest child of the `qcom,battery-data` parent within tolerance. No physical battery resistance, chosen overlay, actual selected node, charger probe or charging behavior has been measured.

## Source provenance and reproducibility

- `logs/compat-lab/m8-charging-jeita-tuple-and-battery-selector-v1.json`: decoded all 4 source/OEM and trial tables from actual original/trial FDT bytes, persisted each triple, per-tuple changed-fields, static source validation and projected clamps, five M7 pinned SHA/FDT references. The script `tools/compat-lab/audit-m8-jeita-tuple-safety.js --verify` byte-regenerates the report and fails closed.
- `node tools/compat-lab/qa-gates.js`: **96 configured QA gates**, **8 unchanged release blockers**, overall **BLOCKED**. M8 added one `PASS_SOURCE_ONLY` format/source battery selector gate and one non-bypassable-in-release `HARDWARE_NO_GO` voltage/charging table drift gate. Running these gates does **not** make ROM 96% complete or flashable.
- No JEITA data was copied from OEM to trial, no trial charger cap or BQ disable flag was modified, no kernel/firmware/image rewrite, no ADB/USB or device actions occurred.

## Risk and engineering decision

**NO_GO_OEM_VS_TRIAL_JEITA_TUPLE_DRIFT_PHYSICAL_BATTERY_NOT_VERIFIED.** Exact source code and valid table syntax do not establish compatibility or battery safety. Changing charging thresholds, especially raising maximum cell voltage, is forbidden without independent physical battery variant confirmation, validated electrical/thermal safety characterization and explicit separate test approval.

**Next priorities:** source-audit all battery selector/charger driver paths that could reference suffix `-600/-800/-1000` profiles; obtain separately approved read-only hardware BMS/board identity evidence when appropriate; reconcile legacy 44 stock `.ko` versus kernel 4.19.325 and 28 init actions; finish official A17 VINTF/CTS/AVB/first-stage. No flash until blocker clearance, rollback/backup validation and informed permission.
