# Lớp Google trên nền CN — sửa lại ở `product` v8 (2026-11-24)

**Chỉ làm trên PC; chưa chạy trên máy nào.**

## 1. Phát hiện

| Thành phần | Nền CN `OS4.0.6.0.XPCCNXM` | ROM Global `OS4.0.3.0.XPCMIXM` |
|---|---|---|
| Google Play services (`com.google.android.gms` 26.30.32) | **có sẵn**, nằm trong APEX `product/apex/com.google.android.gmssystem.prodvic.apex` | cùng một file APEX (SHA256 `fdf44ee6…51873fd` ở cả hai) |
| `product/etc/sysconfig/google.xml` | — | nội dung giống hệt bản CN |
| Danh sách quyền đặc quyền cho `com.android.vending` | 39 quyền | 39 quyền, cùng tập tên |
| Play Store (`com.android.vending`) | chỉ là vỏ 25 KB `GooglePlayServicesUpdater.apk` | `Phonesky.apk` thật, 100 MB, bản 52.6.26 |
| Google Services Framework | `system_ext/priv-app/GoogleServicesFramework` | `system_ext/priv-app/GoogleServicesFramework` |
| Cờ thị trường | `cn.google.services`, `com.google.android.feature.services_updater` (`etc/permissions/cn.google.services.xml`) | không có |

Các phiên trước không thấy Play services trong nền CN vì APK nằm bên trong APEX, nên `product` v4 đã thêm một bản `com.google.android.gms` thứ hai (từ NikGapps) kèm file quyền riêng. Bản thêm đó **trùng gói** với bản có sẵn.

## 2. Thay đổi ở `product` v8 (nguồn: `product` v7)

| Thao tác | Đường dẫn |
|---|---|
| Gỡ bản Play services trùng | `priv-app/PrebuiltGmsCoreVic/`, `etc/permissions/privapp-permissions-gmscore-munch.xml` |
| Gỡ vỏ Play Store | `priv-app/GooglePlayServicesUpdater/` |
| Thêm Play Store thật lấy từ ROM Global chính thức | `priv-app/Phonesky/Phonesky.apk` — SHA256 `4f96fff1…7d550833`, `apksigner verify` đạt, chứng chỉ Google `7ce83c1b…2905053` |

Không cần thêm file quyền: danh sách 39 quyền sẵn có của nền CN cho `com.android.vending` trùng với bản Global. Không sao chép file `oat` của bản Global.

Image: `work/compat-lab/globalization-v8/out/product.img`, 4.169.150.464 byte, SHA256 `35093facbe65b84d845fa5c082abcb9816541a2906be8c6f6703ef7b6310e991`; 2.365 → 2.358 inode, 0 khác biệt ngoài danh sách trên.

**Không dùng `product` v4–v7 trên máy** (còn bản Play services trùng).

## 3. Chưa làm / chưa biết

1. Cờ `cn.google.services` được giữ nguyên. Trên ROM CN, dịch vụ Google thường tắt cho tới khi người dùng bật "Dịch vụ Google cơ bản" trong Cài đặt; chưa kiểm hành vi này trên bản của dự án.
2. Chứng chỉ của Play Store thật khác chứng chỉ của vỏ CN (`f0fd6c5b…2d60db83`). Với dữ liệu đã xóa sạch thì không có xung đột chữ ký đã lưu; chưa kiểm trên máy.
3. Chưa thêm các thành phần Google khác của bản Global (GooglePartnerSetup, GoogleRestore, các overlay `GmsConfigOverlay*`, `default-permissions-google.xml`). Overlay `GmsCn*` của nền CN vẫn còn.
4. Gboard ở `product` v5 lấy từ NikGapps (chữ ký Google đã kiểm); ROM Global cũng có `app/LatinImeGoogle` — chưa so hai bản.
5. Chưa đánh giá quyền phân phối lại APK của Google.
