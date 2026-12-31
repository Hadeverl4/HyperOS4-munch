# Kernel dựng thử v1 so với vendor HyperOS gốc của munch — 2026-11-20

**Phân tích tĩnh trên PC (so chuỗi, cây thiết bị, script init). Không có kết quả lúc chạy. Không tạo `boot.img`/`dtbo.img`, không thao tác lên điện thoại.**

## 1. Nạp module của vendor

- Vendor gốc nạp `.ko` bằng `exec … /vendor/bin/modprobe -a -d /vendor/lib/modules …` (trong `init.target.rc`, `netmgrd.rc`) và `insmod` (`exfat.rc`, `init.fpc1540_ko.rc`, `init.gf_spi_ko.rc`, `slad.rc`). Với `init`, một lệnh `exec`/`insmod` thất bại chỉ ghi log, không dừng khởi động.
- Với kernel 4.19.325, cả 44 `.ko` gốc (dựng cho `4.19.157-perf`, `MODVERSIONS=y`) sẽ không nạp được. Chức năng tương ứng phải đến từ driver dựng sẵn — xem `kernel-build-v1-report.md` mục 4: âm thanh, Wi‑Fi, vân tay, exFAT, màn hình, cảm ứng **có**; `sla`, `fragmentize`, `llcc_perfmon`, `mpq`, `rdbg`, `gspca`, `lcd`, `cs35l41` **không**.
- Chưa biết: dịch vụ nào của vendor phụ thuộc cứng vào `sla.ko` (`slad`) hay `fragmentize.ko`; hành vi của HAL âm thanh khi driver là dựng sẵn thay vì module.

## 2. Wi‑Fi

- Vendor có firmware cho cả hai: `firmware/wlan/qca_cld/qca6390` và `qca6490`, và `init.target.rc` gọi nạp cả `qca_cld3_qca6390` lẫn `qca_cld3_qca6490`.
- Kernel dựng thử: `CONFIG_QCA_CLD_WLAN=y`, `CONFIG_QCA_CLD_WLAN_PROFILE="qca6390"`; chuỗi `qca6390`, `qca6490`, `cnss2` đều có trong `Image`.
- LineageOS hỗ trợ munch bằng chính cây này với cấu hình `qca6390`, nên nhiều khả năng munch dùng QCA6390 — suy luận, chưa xác minh trên máy.

## 3. Màn hình

Các nút sysfs mà file thực thi của vendor gốc tham chiếu (`logs/compat-lab/kernel/vendor-scan/vendor-display-sysfs-refs.txt`): `/sys/class/drm/card0-DSI-1/disp_param`, `panel_info`, `doze_brightness`; `/sys/class/backlight/panel0-backlight/brightness`, `brightness_clone`.

So chuỗi giữa kernel gốc (trích từ `boot.img` gốc, 4.19.157) và `Image` dựng thử (`logs/compat-lab/kernel/stock-vs-trial-interfaces.json`):

- **Có ở cả hai**: `disp_param`, `panel_info`, `doze_brightness`, `brightness_clone`, `fod_ui`, `dim_layer`, `hbm`, `dc_status`, `thermal_hbm_disabled`, `mi_disp`, `sde_connector`, `xiaomi-touch`, `touch_dev`, `fts_ts`, `bq2597x`, `ln8000`, `bq27z561`, `quick_charge_type`, `thermal_message`, `us_prox`, `ir-spi`, `aw8692`.
- **Chỉ có ở kernel gốc**: `dsi_panel_mi` (tên hàm/tệp; kernel mới vẫn có `mi_disp`).
- **Không có ở cả hai**: `mi_display`, `disp-DSI` (vendor có nhắc 1 lần nhưng kernel gốc cũng không có).

Nhận định: cây LineageOS này giữ bộ nút màn hình kiểu Xiaomi mà vendor gốc dùng, nên rủi ro "màn hình đen do khác biến thể" thấp hơn mình lo ban đầu. Đây chỉ là trùng tên chuỗi; chưa so hành vi hay định dạng dữ liệu của từng nút.

## 4. Cây thiết bị (dtbo)

`tools/compat-lab/compare-dtbo.py` → `logs/compat-lab/kernel/dtbo-stock-vs-built.json`.

- `dtbo.img` gốc có 27 mục; mục 16 là `Qualcomm Technologies, Inc. xiaomi munch`, `qcom,board-id = <50 0>`.
- Overlay dựng ra (`work/compat-lab/kernel-build-v1/dt/munch-sm8250-overlay.dtbo`): cùng model, cùng `board-id <50 0>`; có panel của munch `qcom,mdss_dsi_l11r_38_08_0a_dsc_cmd` như bản gốc.
- Khác biệt tên nút: bản gốc có thêm 3 panel `l10a_*` và nguồn `vci_l10a`; bản dựng có thêm `l81a`, `nt36672e`, `arglass 90hz`, `irda-regulator`.
- Khác biệt tên thuộc tính: bản gốc có thêm 24 thuộc tính, gồm các bảng sạc theo dung lượng (`qcom,jeita-fcc-ranges-600/800/1000`, `qcom,step-chg-ranges-*`, `qcom,cold-step-chg-ranges-*`), cờ `ti,bq2597x,bus-ocp/ovp-*`, và vài thuộc tính panel `mi,mdss-dsi-gir-*`, `mi,mdss-fac-brightness-max-level`. Bản dựng có thêm 13 thuộc tính (ví dụ `qcom,vdd-wlan-3antenna-config`).

Hệ quả: hai cây thiết bị không tương đương ở phần **sạc** và vài tham số panel. Dùng `dtbo` gốc với kernel mới thì driver LineageOS có thể bỏ qua các thuộc tính nó không biết; dùng `dtbo` mới thì mất các bảng sạc riêng của bản gốc. Cả hai lựa chọn đều chưa kiểm chứng; sạc là phần liên quan an toàn pin nên cần xem kỹ trước khi thử trên máy.

## 5. Tóm tắt rủi ro còn lại (theo mức)

| Mức | Vấn đề |
|---|---|
| Cao | Chương trình BPF của Android 17 có nạp được trên kernel backport không; cấu hình sạc (dtbo) khác bản gốc |
| Trung bình | `sla.ko`/`fragmentize.ko` không có trong kernel; HAL âm thanh với driver dựng sẵn; chip Wi‑Fi suy luận là QCA6390 |
| Thấp hơn dự kiến | Nút sysfs màn hình trùng với kernel gốc; lệnh nạp module thất bại không chặn `init` |

Mọi mục trên chỉ có thể khép lại bằng thử nghiệm trên máy, việc đó cần đồng ý riêng và kế hoạch sao lưu/khôi phục.
