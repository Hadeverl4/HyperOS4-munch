# KiProject đã sửa gì ở phần system để chạy trên munch — so với system CN của dự án (2026-11-24)

**Chỉ đọc trên PC. Image KiProject (`work/reference-ki/partitions/`) được trích vào volume Docker `hyperos4-ki`; mã giải ra chỉ nằm trong thư mục tạm của phiên. Không sao chép mã của KiProject vào dự án.**

Mục đích: bộ ứng viên v2 đặt system CN của dự án lên tầng phần cứng KiProject (đã thấy khởi động được trên máy). Rủi ro lớn nhất còn lại là "KiProject có sửa gì trong system mà dự án không có?". Báo cáo này trả lời ở mức tĩnh.

## 1. Phương pháp

- So từng file `system`, `system_ext`, `product` của KiProject với donor CN (`OS4.0.6.0.XPCCNXM`), với ROM Global Xiaomi 17 (`OS4.0.3.0.XPCMIXM`) và với ROM gốc munch (`tools/compat-lab/ki-vs-project-system.py` → `logs/compat-lab/ki-vs-project-system-v1.json`, `ki-not-in-cn-nor-global-v1.json`).
- Đọc khác biệt nội dung của các file cấu hình, `init`, `build.prop`, VINTF, SELinux.
- So danh sách lớp trong `framework.jar`, `services.jar`, `miui-services.jar`, `miui-framework.jar`.

| Phân vùng | Giống hệt donor CN | Cùng đường dẫn, khác nội dung | Chỉ KiProject có | Chỉ CN có |
|---|---:|---:|---:|---:|
| `system` | 3.041 | 542 | 75 | 511 |
| `system_ext` | 1.845 | 470 | 273 | 1.068 |
| `product` | 1.029 | 225 | 596 | 406 |

Donor của KiProject là một bản HyperOS 4 khác (`OS4.0.2.0.XFRIDXM`, kiểu Global), nên phần lớn khác biệt là khác biệt giữa hai bản ROM, không phải bản vá của KiProject. Chỉ 8 file của KiProject trùng nội dung với một file ROM gốc munch.

## 2. Những gì KiProject làm giống dự án

| Hạng mục | KiProject | Dự án |
|---|---|---|
| Mapping SELinux 30.0 trong `system`, `system_ext` | có | có (patchset-v4) |
| APEX `com.android.vndk.v30` trong `system_ext/apex` | có | có |
| `<vendor-ndk><version>30` trong manifest `system_ext` | có | có (patchset-v3) |
| Ma trận tương thích thiết bị trong `system` | có | có |
| Bộ file `init` của `system` | cùng tên file với donor CN | — |

## 3. Những gì KiProject có mà image của dự án CHƯA có

| Hạng mục | Ảnh hưởng | Xử lý |
|---|---|---|
| `product/etc/selinux/mapping/30.0.cil` (SHA256 `87cd4032…ba71ef`, trùng file dự án đã chuẩn bị ở patchset-v4 nhưng chưa đưa vào image) | thiếu thì 4 nhóm quy tắc của vendor (`vendor_sys_qti_display`, `vendor_display_notch_prop`, `vendor_hal_systemhelper_hwservice`, `vendor_systemhelper_app`) không có hiệu lực → từ chối SELinux lúc chạy | đưa vào `product` v9; policy biên dịch kiểu `init` vẫn exit 0 (`logs/compat-lab/secilc-a17/init-cn-system-ki-vendor-product-mapping.txt`) |
| `product/etc/displayconfig/display_id_4630946736638489729.xml` (cấu hình độ sáng cho màn hình munch) | thiếu thì dùng đường cong độ sáng mặc định | đưa bản **gốc munch** vào `product` v9 (KiProject đổi một giá trị HBM; dự án giữ giá trị gốc) |
| `product/etc/init/init.miui.opconfig.rc`: bỏ `wait`/`mount` phân vùng `opconfig` (munch không có) | thiếu thì chờ hết hạn lúc khởi động | sửa tương tự trong `product` v9 |
| `system_ext/etc/init/init.miui.ext.rc`: đặt cứng số luồng `dex2oat` (4 / 2) | bản CN dùng thuộc tính không tồn tại trên munch → lệnh `setprop` lỗi, hệ thống dùng mặc định | chưa sửa (không chặn khởi động) |
| `system_ext/etc/init/perfservice.rc`: bỏ `swapon_all /vendor/etc/fstab.default` | lệnh lỗi vô hại | chưa sửa |
| `ro.product.property_source_order` đặt `product` lên đầu | chỉ đổi nguồn lấy tên máy/hãng | chưa sửa |

## 4. 32-bit

- Vendor KiProject: `ro.zygote=zygote64`, `abilist32` rỗng (chỉ 64-bit). Vendor gốc munch: `ro.zygote=zygote64_32`.
- System CN vẫn có `app_process32` và bộ dịch 32-bit "tango", nhưng tango chỉ bật khi vendor đặt `ro.vendor.mi_fake_32bit_support=true` (munch không đặt).
- Hệ quả: với **vendor KiProject** (bộ ứng viên v2) hệ thống chạy thuần 64-bit như KiProject. Với **vendor gốc** (bộ ứng viên v1) `init` sẽ nạp `init.zygote64_32.rc` và khởi động thêm Zygote 32-bit — thêm một rủi ro cho v1. Ứng dụng chỉ có bản 32-bit sẽ không cài được trên v2.

## 5. Hook của KiProject trong framework

`framework.jar` có thêm lớp `com.projectki.KiHooks` (17 điểm gọi), `services.jar` có `com.projectki.ServerHooks` (4 điểm gọi). Nội dung, đọc từ hằng chuỗi và điểm gọi:

| Hook | Tác dụng |
|---|---|
| `spoofProp*` trong `SystemProperties` | giả trạng thái bootloader/verified boot và giả kiểu máy cho một số game, Google Photos |
| `overrideSystemFeature` | bật các cờ "Pixel experience" cho Google Photos |
| `hideDevSetting` | giấu trạng thái tùy chọn nhà phát triển / ADB với ứng dụng |
| `filterHandlerDelay`, `filterCountdownMillis` | bỏ đồng hồ đếm ngược cảnh báo của SecurityCenter |
| `filterSecure`, `isNoSec` | tắt cờ cửa sổ bảo mật (cho phép chụp màn hình) |
| `fixCallRec` | bật ghi âm cuộc gọi |
| cài đặt `ki_*` | công tắc cho các mục trên, số nấc âm lượng |

Tất cả đều là tính năng tiện ích/giả mạo, điều khiển bằng `persist.sys.ki.*`. **Không hook nào liên quan tới khởi động hay phần cứng.** Dự án không sao chép các hook này (dự án không cam kết Play Integrity/ngân hàng và không giả mạo trạng thái máy).

## 6. Chưa kết luận được

1. Các tệp nhị phân lõi (`init`, `apexd`, `vold`, `gsid`, `update_engine`, `libfs_mgr`…) của KiProject khác bản CN ở nhiều byte dù gần như cùng kích thước; bản CN và bản Global của Xiaomi 17 thì trùng từng byte. Kiểm thêm:
   - Cả hai đều là system chung `missi` (KiProject: bản `QCPEGL` ngày 05/11/2026; CN: `QCPECN` ngày 26/10/2026).
   - Đếm lệnh máy trong các đoạn mã thực thi: `init` của KiProject dài hơn 52 lệnh, `apexd` và `libfs_mgr.so` dài hơn 12 lệnh, số lệnh PAC/BTI/LSE gần như y hệt; `surfaceflinger` cùng số lệnh (chỉ khác 16 byte). Tức là cùng mã nguồn, khác một đoạn nhỏ trong thư viện liên kết tĩnh dùng chung.
   - Chuỗi duy nhất KiProject có thêm trong các tệp này là `RSA modulus computation failed.`, nằm giữa các chuỗi của `libavb`. Bản CN không có chuỗi RSA nào của `libavb`. Vậy khác biệt là **biến thể cài đặt RSA của `libavb`** (thư viện kiểm chữ ký AVB/APEX), không phải bản vá riêng cho munch. Chưa xác định biến thể đó do Xiaomi dựng cho donor của KiProject hay do KiProject dựng lại.
   - **Tập lệnh CPU:** `init`, `apexd`, `libfs_mgr`, `surfaceflinger` của bản CN chỉ dùng PAC/BTI ở dạng lệnh "hint" (vô hại trên CPU cũ), không có `RETAA`/`BRAA` hay mã SVE — cùng dạng với `init` gốc của munch. Trên 4 tệp mẫu này không thấy lệnh nào Cortex-A77/A55 của munch không chạy được. Chưa quét toàn bộ thư viện.
2. Bản vá ở mức phương thức trong các `.jar` (không thêm lớp mới) không phát hiện được bằng so danh sách lớp.
3. `product` của KiProject thay nhiều overlay thiết bị (`DevicesAndroidOverlay`, `DevicesOverlay`, `MiuiFrameworkResOverlay`…); dự án dùng cách khác (3 overlay munch ưu tiên cao). Chưa so từng giá trị giữa hai cách.

## 7. Tập lệnh CPU của toàn bộ mã gốc (native) trong nền CN

Donor là máy đời 2026, munch dùng Snapdragon 870 (Cortex-A77/A55, ARMv8.2). Nếu system được dựng cho nền ARMv8.3 trở lên có bảo vệ nhánh, gần như mọi hàm sẽ kết thúc bằng `RETAA` — lệnh không tồn tại trên CPU của munch, và máy sẽ chết ngay ở `init`.

Công cụ `tools/compat-lab/elf-armv8-baseline-scan.py` đếm các lệnh xác thực con trỏ **không thuộc nhóm "hint"** (`RETAA`/`RETAB`, họ `BRAA`/`BLRAA`) trong mọi đoạn mã thực thi:

| Phạm vi | File | ELF AArch64 | ELF có lệnh PAC không-hint |
|---|---:|---:|---:|
| `system`, `system_ext`, `product`, `mi_ext` của donor CN | 9.219 | 2.447 | **0** |
| Phần ruột của 40 APEX (ART, runtime/bionic, mạng, media, Bluetooth, Wi‑Fi…) | 1.504 | 528 | **0** |

Kết quả: `logs/compat-lab/elf-armv8-baseline-scan-v1.json`, `elf-armv8-baseline-scan-apex-v1.json`.

Giới hạn: chỉ kiểm họ lệnh PAC (dấu hiệu mạnh nhất của nền ARMv8.3+); chưa giải mã SVE/SME/MTE hay các lệnh ARMv8.4–8.6 khác. Mã do ART sinh lúc chạy phụ thuộc thuộc tính của vendor (`dalvik.vm.isa.arm64.variant=kryo300` ở vendor KiProject), không phụ thuộc donor.

Ghi nhận thêm: nền CN dùng bộ module `com.android.*` do Xiaomi dựng (ART là APEX nén `com.android.art.capex`), còn KiProject dùng bộ `com.google.android.*` của Google. `com.android.runtime.apex` (bionic, linker) giống hệt ở hai bên. `system_ext/apex/com.android.art.compatible.apex` là một module tên riêng (`com.android.art.compatible`), không trùng tên với ART chính.
