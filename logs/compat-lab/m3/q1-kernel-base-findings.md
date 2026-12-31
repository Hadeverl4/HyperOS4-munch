# M3 Q1 — Kết quả chọn nền kernel (2026-12-07)

Chỉ phân tích tĩnh trên PC; chưa build kernel mới, chưa đụng máy.

## Nguồn đã đối chiếu
- **LineageOS** `android_kernel_xiaomi_sm8250` @ `6b34d247` (4.19.325): nền của kernel v5. Thư mục build `/k/bsrc-v5` (đã có patch uname BPF + `munch_profile`). `/k/bsrc-v2` đã xóa ở Q0, nên các build sau dựa trên `bsrc-v5`.
- **Xiaomi** `MiCode/Xiaomi_Kernel_OpenSource` `munch-s-oss` @ `9aba441c` (4.19.157, ngày 2022-08-19, Android S). Biên nhận: `downloads/third-party/xiaomi-munch-s-oss-source.json`. Thư mục `techpack/display` của nhánh này **chỉ là stub**: Xiaomi không công bố mã display.
- **Kernel gốc** OS1.0.15.0 (Image trong `boot.img` của tgz fastboot, `4.19.157-perf-ge7d64d2c1baa`) và 44 module trong `vendor/lib/modules`. vendor_boot gốc không chứa module nào (ramdisk chỉ 2,347 byte).

## Các bước và số liệu
1. `vendor-kernel-iface-scan.py`: vendor gốc dùng 1,751 đường dẫn /sys, /proc, /dev; 560 tên không thấy trong mã nguồn Lineage (heuristic).
2. `xiaomi-driver-gap.py`: trong 560 tên đó, mã nguồn Xiaomi chỉ có 10 (`disp_param`, `disp_pcc`, `mipi_reg`, `oled_pmic_id`, `wp_info`, `thermal_hbm_disabled`, UFS `dump_*_desc`, `ir_spi`, `sla`).
3. `real-kernel-gap.py`: chỉ 101 tên thật sự có trong kernel gốc hoặc module gốc. 459 tên còn lại là đường dẫn chung của vendor MIUI cho máy khác, munch vốn không có (ví dụ nhóm `qcom-battery` fastchg_mode, smart_chg, batt_sn…).
4. Tìm từng từ bằng tay (GNU grep) với các nhóm quan trọng: heuristic ở bước 1 báo thiếu quá tay. Lineage **đã có**:
   - sạc Xiaomi `qcom_cas/qpnp-smb5.c` + `smb5-lib.c` (`pd_verifed`…), cùng driver `step-chg-jeita-munch.c` và profile pin munch;
   - thermal `board_sensor_temp` (thermal_core);
   - `cpu-boost` (`input_boost_freq`…);
   - display Xiaomi `dsi_panel_mi.c`, `dsi_display_mi.c`, `mi_disp_lhbm.c` (backend `dsi_panel_set_disp_param`: dimming, HBM, FOD; `thermal_hbm_disabled`).

## Khoảng trống còn lại
| Nhóm | Tên | Có ở Lineage | Có ở Xiaomi OSS | Xử lý |
|---|---|---|---|---|
| Display sysfs cho HAL displayfeature của MIUI | `disp_param` (RW) và các node của `/sys/class/drm/card0-*` | backend có, **thiếu node sysfs** | node có trong `drm_sysfs.c`, backend là stub | **Tự viết node** `disp_param` trong `drm_sysfs.c`, gọi backend Lineage (kernel v6) |
| Display phụ | `mipi_reg`, `oled_pmic_id`, `wp_info`, `disp_pcc`, `disp_count` | không | chỉ có frontend | Bỏ (hiệu chỉnh màu/đọc thanh ghi; không ảnh hưởng chức năng chính) |
| migt (bộ lập lịch Xiaomi, thời HyperOS) | `migt_*`, `*_affinity_uidlist`, `mi_viptask`, `fas_power_mod` | không | không | Chấp nhận thiếu: dịch vụ perf ghi lỗi rồi bỏ qua; không ảnh hưởng an toàn |
| Thông điệp nhiệt từ framework | `balance_mode`, `screen_off_flag`, `market_download_limit` | không | không | Chấp nhận thiếu: `mi_thermald` dùng mặc định; theo dõi nhiệt độ khi thử Q6 |
| Rung | `lra_calibration`, `f0_cali` | không | không | Chấp nhận (hiệu chỉnh rung lúc sản xuất) |
| Sạc | `cc_toggle` | không | không | Chấp nhận thiếu (bật/tắt CC của USB-C từ dịch vụ MIUI) |
| Mạng SLA (tăng tốc mạng Xiaomi) | `sla`, `sla_voip_state` | không | `net/sla` | Bỏ (KiProject cũng bỏ dịch vụ SLA) |

## Quyết định
- **Nền kernel: Lineage v5 (4.19.325)**, đúng phương án đề xuất. Mã nguồn Xiaomi 4.19.157 không bổ sung được gì đáng kể: nó thiếu chính những phần khó (display techpack, migt, thông điệp nhiệt), mà dùng làm nền thì còn mất các tính năng Android 17 Lineage đã backport.
- **Kernel v6** = v5 + node `disp_param` (tự viết, gọi `dsi_display_set_disp_param` có sẵn) + gate cấu hình như v5.
- **Ưu tiên an toàn:** audit sạc (Q1 bước cuối). So `qcom_cas` của Lineage với `cas_qcom` của Xiaomi cho munch: bảng JEITA, dòng sạc tối đa, ngưỡng nhiệt pin.
