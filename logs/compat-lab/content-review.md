# Rà `build.prop` và nội dung `product`/`mi_ext` của donor cho munch — 2026-11-20

**Chỉ là kiểm kê trên PC từ image nguồn (gắn chỉ-đọc). Chưa sửa image nào, chưa gỡ hay thêm ứng dụng. Dữ liệu thô: `logs/compat-lab/content/` (danh sách thư mục) và `logs/compat-lab/content/props/` (10 file `build.prop`).**

## 1. Thuộc tính (`build.prop`)

Thứ tự nguồn của donor: `ro.product.property_source_order=odm,vendor,product,system_ext,system`. Vì `odm` và `vendor` là của munch, các thuộc tính nhận dạng chung (`ro.product.device`, `model`, `brand`…) sẽ lấy từ munch. Những thuộc tính dưới đây nằm ở `product`/`mi_ext`/`system` của donor và **vẫn mang giá trị của Xiaomi 17**:

| Thuộc tính (nơi đặt) | Donor | Gốc munch | Ghi chú |
|---|---|---|---|
| `ro.sf.lcd_density`, `persist.miui.density_v2` (product) | 520 | 440 | Sai mật độ → giao diện to bất thường; phải đổi |
| `ro.product.product.name` (product) | `miproduct_pudding` | `munch_cn` | Tên sản phẩm |
| `ro.product.build.fingerprint`, `ro.build.description` (product) | `Xiaomi/pudding/…` | — | Nhận dạng bản dựng; ảnh hưởng kiểm tra chứng nhận |
| `ro.product.mod_device` (mi_ext) | `pudding` | (munch) | HyperOS dùng để chọn tính năng/cập nhật theo máy |
| `ro.miui.build.region` (mi_ext), `ro.product.locale` (system, product) | `cn`, `zh-CN` | `cn`, `zh-CN` | Cần đổi nếu quốc tế hóa |
| `ro.config.WlanAntTunerPolicy`, `persist.vendor.camera.*`, `vendor.camera.support.mivi` (mi_ext/system) | theo pudding | — | Phụ thuộc phần cứng; cần rà từng mục |
| `ro.product.ab_ota_partitions`, `ro.vendor.build.ab_ota_partitions` | danh sách phân vùng của pudding | — | Chỉ liên quan OTA; không dùng OTA của donor |
| `bluetooth.profile.*`, `ro.bluetooth.leaudio_offload.supported=true` (system_ext/product) | bật LE Audio offload, aptX Adaptive R2.2 | — | Phần cứng Bluetooth của munch có thể không hỗ trợ; cần đối chiếu với vendor |
| `ro.telephony.default_network`, `telephony.lteOnCdmaDevice` (system) | `33,33`, `1` | — | Cần đối chiếu với cấu hình modem của munch |
| `ro.product.cpu.pagesize.max=16384` (product) | 16 KiB | — | Kernel 4.19 của munch là 4 KiB; thuộc tính chỉ mô tả khả năng tối đa, cần kiểm tác động |

Chưa kiểm: file tính năng theo máy trong `product/etc/device_features/` (HyperOS đọc theo tên máy); nội dung `mi_ext/product/etc/cust_features`, `vendor/etc/cust_features`.

## 2. Nội dung `product` của donor

| Thư mục | Số mục | Dung lượng | So với gốc munch |
|---|---|---|---|
| `app` | 81 | 1.795 MB | 83 |
| `priv-app` | 37 | 1.826 MB | 35 |
| `overlay` | 85 | 83 MB | 75 |
| `data-app` | 31 | 1.201 MB | — |
| `media` | — | 267 MB | — |

`mi_ext` của donor: 82 file, 7 APK; có `product/overlay`, `product/etc/cust_features`, `vendor/etc/cust_features`, `system/priv-app/SystemHelper`.

### Phụ thuộc phần cứng — rủi ro chức năng cao

- **`MiuiCamera`, `MiuiExtraPhoto`, `CameraTools_beta`**: ứng dụng camera của Xiaomi 17 đi với HAL camera và cảm biến của máy đó; với vendor munch có thể không mở được. Đây thường là phần khó nhất của một bản port.
- **Overlay theo máy**: `DevicesAndroidOverlay.apk`, `DevicesOverlay.apk`, `MiuiFrameworkResOverlay.apk`, `MiuiBtRRODeviceConfigOverlay.apk`, `SettingsRroDeviceConfigOverlay.apk`, `SettingsRroDeviceSystemUiOverlay.apk`, `SettingsRroDeviceTypeOverlay.apk`, `SettingsRroDeviceHideStatusBarOverlay.apk`, `MiuiSystemUIResOverlay.apk` — chứa cấu hình màn hình, tai thỏ/lỗ khoét, bo góc, độ sáng, Bluetooth của pudding. `product` gốc của munch có overlay cùng tên; cần so nội dung rồi mới quyết định thay.
- `MiSound`, `MiAONServiceW`, `VoiceTrigger`, `UwbResCommon*`, `MiuiCit`: gắn với phần cứng âm thanh/AON/UWB/kiểm tra nhà máy của donor.

### Ứng dụng chỉ dành cho thị trường Trung Quốc (ứng viên gỡ khi quốc tế hóa)

- `data-app` (cài sẵn, gỡ được): `BaiduIME`, `iFlytekIME`, `wps-lite`, `MIUIHuanji`, `MIUIVirtualSim`, `SmartHome`, `MIUIXiaoAiSpeechEngine`, `VoiceAssistProxy`, `XMRemoteController`, `MIUIMiDrive`, `OS4VipAccount`, `MIUIEmail`…
- `app`/`priv-app`: `SogouIME`, `MSA`, `AnalyticsCore`, `MIUISuperMarket`, `MINextpay`, `UPTsmService`, `MITSMClient`, `PaymentService`, `HybridPlatform`, `XMSFKeeperCN`, `XiaomiSimActivateServiceCn`, `MiLinkOS4Cn`, `MiSightServiceCn`, `MIUIBrowser`, `MIUIYellowPage`, `MIUIFindDeviceCN`, `MiGameCenterSDKService`, `MiniGameService`, `XiaoaiRecommendation`, `VoiceAssistAndroidT`, `AIService`, `MIUIAiasstService`.

Chưa xác định phần nào trong số này bị thành phần hệ thống khác phụ thuộc cứng; gỡ nhầm có thể gây treo khi khởi động.

### Dịch vụ Google

- Có `GmsCore`, `GooglePlayServicesUpdater`, `ConfigUpdater`, `WebViewGoogle64`, `GoogleExtShared`, và các overlay `GmsCn*` (cấu hình GMS kiểu Trung Quốc). Không thấy Play Store hay Google Services Framework trong danh sách `app`/`priv-app` của `product` (có thể nằm ở phân vùng khác — chưa kiểm).
- `ro.miui.has_gmscore=1`. Việc bật đầy đủ Google (Play Store, đăng nhập) cho bản quốc tế cần gói bổ sung và overlay khác; dự án không cam kết Play Integrity, Wallet hay ứng dụng ngân hàng.

### Ngôn ngữ

`ro.product.locale=zh-CN`. Chưa kiểm ứng dụng HyperOS trong donor có sẵn tài nguyên tiếng Việt/tiếng Anh hay không; đây là điều kiện tiên quyết của mục tiêu đa ngôn ngữ và cần kiểm từng APK.

## 3. Danh sách việc nếu làm tiếp trên PC (chưa làm)

1. Lớp phủ thuộc tính cho `product`/`mi_ext`: mật độ 440, tên sản phẩm, `mod_device`, vùng/locale.
2. So từng overlay theo máy giữa donor và munch gốc; lập danh sách thay thế.
3. Kiểm tài nguyên ngôn ngữ trong các APK chính (`MiuiHome`, `MiuiSystemUI`, `Settings`, `MIUISecurityCenter`).
4. Phân tích phụ thuộc trước khi gỡ ứng dụng CN.
5. Camera: đối chiếu `MiuiCamera` của donor với HAL camera của munch; phương án dự phòng là ứng dụng camera từ ROM gốc munch.

Mỗi mục trên đều làm thay đổi `product.img`/`mi_ext.img`, nên sẽ cần dựng lại hai image này (hiện đang dùng nguyên bản donor).
