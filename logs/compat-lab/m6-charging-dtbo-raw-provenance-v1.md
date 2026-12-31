# M6 charging DTBO raw provenance — SOURCE ONLY
Date: 2026-11-22 UTC+07. Not flashable.

## Verified
- Read original K40S dtbo.img without modification; 27 FDT entries individually match previously recorded SHA256.
- Closest structural match entry 16 has 18 charging property instances, 15 distinct names.
- Battery-data fragment@118: 12 JEITA FCC/FV, step and cold-step tables for 600/800/1000 variants, raw hexadecimal and BE 32-bit cells captured.
- Charger fragments@113 and @116: three zero-length boolean BQ2597x flags on master and slave each. Boolean property presence is not numeric zero.
- All 15 distinct names absent from trial DTBO. The JSON records full node paths, values, lengths and cell sequences.

## Hard limits
- The closest DTBO does not prove which actual battery/panel variant is selected on-device.
- Exact battery thresholds are not ported and runtime driver, charger and temperature behavior remain unverified.
- M6 decision: NO_GO_CHARGER_VALUES_NOT_PORTED_AND_NOT_RUNTIME_VERIFIED.
- No flash, bootloader, phone, ROM images or firmware modified.

## Next
Validate source DT overlay targets/driver bindings and board/battery selection; reconcile 44 incompatible vendor .ko and 28 init commands. AVB and runtime remain blockers.

Evidence: logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json
Script: tools/compat-lab/audit-m6-charging-dtbo.js
