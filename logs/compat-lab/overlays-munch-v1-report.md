# Overlay theo máy cho munch (v1) và `product` v3 — 2026-11-21

**KHÔNG ĐƯỢC FLASH. Overlay ký bằng khóa thử tự tạo; image chưa ký, chưa từng khởi động. Chỉ kiểm tra tĩnh trên PC; điện thoại không bị đụng tới.**

## 1. Cách làm

- So **giá trị** từng tài nguyên giữa overlay của donor và overlay cùng tên trong `product` gốc của munch (`tools/compat-lab/apktools/overlay-values.py` → `logs/compat-lab/content/overlay-values.json`).
- Với mỗi tên tài nguyên **có ở cả hai** và **khác giá trị mặc định**, lấy nguyên giá trị của munch (mọi cấu hình có trong overlay gốc, gồm `440dpi`) bằng cách giải mã overlay gốc với `apktool` rồi chép phần tử XML.
- Đóng vào ba overlay tĩnh **mới** (`aapt` + `zipalign` + `apksigner`), ưu tiên 3000 — cao hơn mọi overlay cùng đích trong `product`/`mi_ext` của donor (cao nhất hiện có: `android` 2000, `com.android.systemui` 1000, `com.miui.rom` 1000). **Không sửa overlay nào của donor.**
- Loại trừ có chủ ý: `string/config_dozeComponent` (tên thành phần phần mềm của SystemUI donor) và `array/TIME_STAMP`.

Script: `tools/compat-lab/apktools/build-munch-overlays.py`. Kết quả: `work/compat-lab/overlays-munch-v1/out/` (+ `report.json`).

## 2. Ba overlay

| File | Gói | Đích | Số tên / mục | SHA256 (đầu) |
|---|---|---|---|---|
| `MunchDeviceAndroidOverlay.apk` | `com.hyperos4munch.overlay.android` | `android` | 16 / 22 | `9f5cbae00ee58bb9…` |
| `MunchDeviceMiuiOverlay.apk` | `com.hyperos4munch.overlay.miui` | `com.miui.rom` | 21 / 21 | `cd39e3e76d322f20…` |
| `MunchDeviceSystemUIOverlay.apk` | `com.hyperos4munch.overlay.systemui` | `com.android.systemui` | 1 / 2 | `5955126382197216…` |

Giá trị chính (donor → munch):

- **Hình học màn hình** (`android`): `rounded_corner_radius` (+`_top`, `_bottom`) 190 → 106 px; `status_bar_height_default`/`_portrait` 150 → 80 px; `config_mainBuiltInDisplayCutout` `M 0,0 H -37 V 150 H 37 V 0 H 0 Z` → `M 0,0 H -27 V 80 H 27 V 0 H 0 Z`.
- **Độ sáng** (`android`): `config_autoBrightnessLevels`/`LcdBacklightValues`/`DisplayValuesNits` (133 → 108 điểm), `config_ambientBrighteningThresholds`, `config_screenBrightnessSettingMinimumFloat`/`DimFloat`/`DefaultFloat`, `config_brightness_ramp_rate_fast`/`_slow`, `config_adaptive_sleep_available` true → false.
- **Tinh chỉnh panel** (`com.miui.rom`): `config_backlightBit` 14 → 12, `config_hbmBacklightBit` 13 → 12, `config_hbm_maxnit` 500 → 400, bốn hệ số `config_GammaLinearConvert*`, ba mảng mức xám/độ sáng, `config_frontcamera_circle_black`, `config_touch_cover_protection_rect`, nhóm `config_nightLight*`, các tốc độ đổi độ sáng, `config_back_tap_touch_event_debounce`, `config_dynamicdebounce1`.
- **SystemUI**: `rounded_corner_content_padding` 100 → 52 px.

Kiểm tra: `apksigner verify` đạt; `aapt dump --values` của từng APK dựng ra khớp overlay gốc của munch ở mọi mục đã chép (0 sai lệch). Khi so mình bỏ qua hai khác biệt hình thức của công cụ: hậu tố cấu hình `-v4` mà `aapt` tự thêm, và cách đánh số khóa phần tử mảng.

## 3. `product` v3

`work/compat-lab/test-images-v3/out/product.img` — 4.297.646.080 byte, SHA256 `c2ed0cc716f5d77cf02d5aa46fdd56589335479b2e355024fac821332dd2313e`. Gồm thay đổi của v2 (mật độ 440, `munch.xml`) + ba overlay trong `overlay/`. 2.277/2.277 inode gốc giống hệt, thêm 4, thay 1, 0 khác biệt ngoài ý muốn. Bản v2 của `product` bị thay thế bởi v3 (file v2 vẫn giữ, chưa xóa).

Bộ thử nghiệm đầy đủ hiện tại: `system`/`system_ext` v1, `product` v3, `mi_ext` v2, `vendor`/`odm` gốc; `super`: 7,024/8,496 GiB, dư 1,470 GiB (`logs/compat-lab/test-images-v3-super-layout.json`).

## 4. Giới hạn

- **Chưa chứng minh overlay có hiệu lực**: việc hệ thống Android 17 chấp nhận overlay tĩnh ký bằng khóa thử trong `product`, tạo idmap và thực sự dùng các khóa này chỉ biết được khi chạy.
- **Cùng tên chưa chắc cùng nghĩa**: giá trị là của munch đời Android 14 áp lên tài nguyên cùng tên của Android 17/HyperOS 4 (ví dụ định dạng bảng độ sáng). Sai có thể dẫn tới độ sáng bất thường.
- **Chỉ phủ khóa chung**: các khóa chỉ có ở donor (ví dụ 1.770 tên còn lại của `DevicesOverlay`, `config_mainDisplayShape`) vẫn mang giá trị Xiaomi 17; 15 khóa chỉ có ở `DevicesOverlay` gốc của munch không được đưa vào vì SystemUI Android 17 có thể không còn dùng.
- Overlay của `Settings` và Bluetooth theo máy chỉ khác `TIME_STAMP`, nên không cần overlay mới.
