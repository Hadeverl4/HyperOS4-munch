# M3 Q1 — Audit sạc munch: kernel Lineage v5 vs mã nguồn Xiaomi munch-s-oss (tĩnh, 2026-12-07)

**Trạng thái: PASS_STATIC có điều kiện.** Chưa đo trên máy; bằng chứng cuối cùng phải là bước Q6.1 (boot tạm, đo dòng sạc, nhiệt độ pin).

## Driver munch mà kernel v5 build (từ `.config` của `/k/out-v5`)
`CONFIG_QPNP_SMB5_MUNCH` (smb5-lib-munch, qpnp-smb5-munch, step-chg-jeita-munch, battery, pmic-voter), `CONFIG_FUEL_GAUGE_BQ27Z561_MUNCH`, `CONFIG_CHARGER_LN8000_MUNCH`, `CONFIG_BQ2597X_CHARGE_PUMP_STANDALONE_MUNCH`, `CONFIG_PD_POLICY_MANAGER_MUNCH` (pd_policy_manager_munch + cp_qc30_munch; đây chính là "USB PD policy munch" mà KiProject gọi `USB_PD_POLICY_MUNCH`), `CONFIG_QPNP_FG_GEN4`.
`qcom_cas/` **không** dùng cho munch (đính chính so sánh nhầm ban đầu).

## So khớp mã nguồn (Lineage → Xiaomi; diff bỏ khoảng trắng; bản đầy đủ ở `charging-diff/*.xiaomi-to-lineage.diff`)
| File | Dòng khác (bỏ WS) | Hằng số #define khác |
|---|---:|---:|
| step-chg-jeita-munch.c | 42 | 0 |
| qpnp-smb5-munch.c | 65 | 0 |
| smb5-lib-munch.c | 355 | 10 |
| bq27z561_fg_munch.c | 141 | 2 |
| pd_policy_manager_munch.c / .h | 1305 / 19 | 10 / 10 |
| cp_qc30_munch.c | 708 | 0 |
| bq2597x_charger_munch.c | 412 | 0 |
| ln8000_charger_munch.c | 523 | 0 |

## Hằng số an toàn khác nhau (Xiaomi 2022 → Lineage)
| Hằng số | Xiaomi | Lineage | Chiều |
|---|---:|---:|---|
| `MAX_THERMAL_LEVEL` (ngưỡng mức nhiệt dừng sạc nhanh PD; bảng DT có 16 mức) | 14 | 13 | Lineage dừng sớm hơn = thận trọng hơn |
| `CAPACITY_TOO_HIGH_THR` (ngưỡng % dừng charge pump) | 99 | 95 | thận trọng hơn |
| `SHUTDOWN_DELAY_VOL` (mV) | 3300 | 3410 | tắt máy sớm hơn khi pin yếu = thận trọng hơn |
| `TAPER_DONE_FFC_MA_LN8000` (mA) | 1300 | 2500 | kết thúc FFC ở dòng cao hơn = sạc FFC ngắn hơn |
| `IBUS_TARGET_COMP_MA` | 300 | 100 | bù dòng IBUS thấp hơn |
| `VBAT_HIGH_FOR_FC_HYS_MV` | 5 | 100 | trễ lớn hơn, ít dao động |
| Chế độ bypass (`BYPASS_*`, `enable_bypass`) | có | **không** | Lineage bỏ tính năng sạc bypass |
| Chu kỳ kiểm (`CHARGING_PERIOD_S` / `NOT_CHARGING_PERIOD_S`) | 300 / 1200 | 20 / 60 | Lineage kiểm thường xuyên hơn |

Bảng DT `qcom,thermal-mitigation*` và `qcom,thermal-fcc-*` (16 mức) cùng `jeita-step-cfg-munch.dtsi` có trong cây Lineage. Mã nguồn Xiaomi munch-s-oss **không** công bố DTS munch, nên không đối chiếu DT được ở đây. Các audit cũ (CP m6–m8: dtbo sạc, JEITA tuple) vẫn là bằng chứng cho phần DT. Theo kế hoạch Q2, dtbo dùng bản **gốc munch**.

So chuỗi log riêng của từng bản với kernel gốc OS1.0.15: không phân định được (kernel gốc gần như không chứa chuỗi riêng của bản nào).

## Kết luận
- Driver sạc munch của Lineage là bản Xiaomi đã được chỉnh. Các hằng số bảo vệ đều bằng hoặc **thận trọng hơn** bản Xiaomi 2022; mất tính năng sạc bypass.
- Không có lý do kỹ thuật để thay bằng driver Xiaomi 2022 (cũ hơn và không có DTS đi kèm).
- **Điều kiện trước khi flash kernel mới:**
  1. Q6.1 `fastboot boot` tạm.
  2. Đo `/sys/class/power_supply/battery/{current_now,temp,voltage_now}` khi sạc bằng củ sạc 67W gốc, 15 phút.
  3. Dừng ngay nếu nhiệt độ pin > 45 °C hoặc dòng vượt bảng.
