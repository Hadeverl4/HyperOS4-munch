# Image thử nghiệm v2 (`product`, `mi_ext`) và so overlay — 2026-11-21

**KHÔNG ĐƯỢC FLASH. Image thử nghiệm chưa ký, chưa từng khởi động, dựng để kiểm tra trên PC. Điện thoại không bị đụng tới.**

## 1. Đã dựng

Thư mục `work/compat-lab/test-images-v2/out/` (cùng cách dựng và kiểm như v1: `tools/compat-lab/imgbuild/rebuild.py`).

| Image | Thay đổi so với donor | Kích thước | SHA256 |
|---|---|---|---|
| `product.img` | thay `etc/build.prop` (2 dòng), thêm `etc/device_features/munch.xml` | 4.297.625.600 | `6603ee12ff1ca30bc46ced05fc8aa7be9ec633a7711ad85e780313d1fdc7feb4` |
| `mi_ext.img` | thay `etc/build.prop` (1 dòng) | 168.828.928 | `afbecc0b5c41ca4cd86fa5b3f10df5bbdb68d13698487fe237b558a949037124` |

- `product/etc/build.prop`: `persist.miui.density_v2` và `ro.sf.lcd_density` 520 → **440** (giá trị của munch gốc; KiProject cũng dùng 440).
- `product/etc/device_features/munch.xml`: chép nguyên từ `product` gốc của munch (SHA256 `20fe6300…a89b51f`). Donor chỉ có `pudding.xml`; HyperOS tra file này theo tên máy.
- `mi_ext/etc/build.prop`: `ro.product.mod_device` `pudding` → **`munch`**.

Tính nguyên vẹn: `product` 2.277/2.277 inode gốc giống hệt (thêm 1), `mi_ext` 190/190; 0 khác biệt ngoài file overlay. Tập tính năng EROFS như v1 (`sb_csum mtime` + `lz4_0padding`). `product/etc/vintf` không đổi nên kết quả `checkvintf` của v1 vẫn áp dụng.

Bố cục `super` với bộ v1 (`system`, `system_ext`) + v2 (`product`, `mi_ext`) + `vendor`/`odm` gốc: 7,024 GiB trên 8,496 GiB, dư 1,470 GiB → vừa (`logs/compat-lab/test-images-v2-super-layout.json`).

Chưa đổi: tên sản phẩm/fingerprint của pudding, vùng `cn`, locale `zh-CN`, các thuộc tính Bluetooth/camera/telephony theo phần cứng donor.

## 2. File tính năng theo máy

`pudding.xml` (donor) có 321 khóa, `munch.xml` (gốc) có 271; chung 259, trong đó 7 khác giá trị (so ở mức phần tử trực tiếp); 62 khóa chỉ có ở donor (tính năng mới của HyperOS 4 mà file munch đời Android 14 không biết → sẽ dùng mặc định); 12 khóa chỉ có ở munch. Rủi ro: ứng dụng HyperOS 4 có thể cần một số khóa mới để chạy đúng; chưa kiểm khóa nào là bắt buộc.

## 3. Ngôn ngữ trong các APK chính của donor (`aapt dump configurations`)

| APK | Số ngôn ngữ | Tiếng Việt |
|---|---|---|
| `MiuiHome` | 72 | có |
| `MISettings`, `MiuiCamera`, `MIUIContactsT`, `MIUIFileExplorer` | 80 | có |
| `MIUISecurityCenter`, `MIUIThemeManager` | 11 | **không** |

Hai ứng dụng cuối là biến thể Trung Quốc; muốn có tiếng Việt cần bản quốc tế của chúng. Chưa kiểm `Settings`/`SystemUI` trong `system_ext` và các APK còn lại.

## 4. Overlay theo máy: donor so với munch gốc (so theo TÊN tài nguyên)

69 overlay trùng tên, 16 chỉ có ở donor, 6 chỉ có ở munch (`AospGoogleWifiResOverlay`, `GoogleExtServicesConfigOverlayCn`, `MiuiCarrierConfigOverlay`, ba chế độ điều hướng cử chỉ).

| Overlay | Đích | Tài nguyên donor / munch / chung |
|---|---|---|
| `DevicesAndroidOverlay.apk` | `android` | 25 / 20 / 20 |
| `DevicesOverlay.apk` | `com.android.systemui` | 1.778 / 24 / 8 |
| `MiuiFrameworkResOverlay.apk` | `com.miui.rom` | 78 / 46 / 41 |
| `AospFrameworkResOverlay.apk` | `android` | 52 / 37 / 28 |
| `SettingsRroDeviceHideStatusBarOverlay.apk` | `com.android.settings` | 11 / 2 / 2 |
| `SettingsRroDeviceTypeOverlay.apk` | `com.android.settings` | 8 / 4 / 1 |
| `MiuiBtRRODeviceConfigOverlay.apk`, `SettingsRroDeviceConfigOverlay.apk` | — | 2 / 1 / 1 |

Kết luận: **không thay nguyên file được.** Overlay của donor phủ nhiều tài nguyên hơn hẳn (nhất là `DevicesOverlay`: 1.778 so với 24); thay bằng bản munch sẽ mất cấu hình giao diện Android 17, còn giữ bản donor thì các giá trị theo phần cứng (lỗ khoét, bo góc, hình dạng màn hình, độ sáng) là của Xiaomi 17. Cách đúng là dựng overlay mới ghép theo từng khóa — việc này cần công cụ dựng APK tài nguyên và ký; chưa làm. Chi tiết từng tên: `logs/compat-lab/content/overlay-comparison.json`.

## 5. Còn lại

- Ghép overlay theo máy (20 khóa chung của `DevicesAndroidOverlay` là điểm bắt đầu hợp lý).
- Quyết định về vùng/locale và bản quốc tế của `SecurityCenter`/`ThemeManager`.
- Camera, gỡ ứng dụng CN (cần phân tích phụ thuộc), Play Store.
- Toàn bộ kiểm chứng lúc chạy; flash cần đồng ý riêng và kế hoạch sao lưu/khôi phục.
