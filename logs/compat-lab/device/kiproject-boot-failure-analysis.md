# Vì sao ROM KiProject không lên trên máy này — bằng chứng chạy thật đầu tiên (2026-11-24)

**Chỉ đọc từ máy qua `adb` trong TWRP. Không ghi, không xóa, không flash, không khởi động lại. Log thô (bugreport ~26–36 MB mỗi cái) chỉ nằm trong thư mục tạm của phiên, không lưu vào dự án vì có thể chứa mã định danh máy; file trong `logs/compat-lab/device/` đã được lược mã định danh. Số serial không được ghi lại.**

## 1. Trạng thái máy

- TWRP 3.7.1_12, khe `_a`, `verifiedbootstate=orange` (đã mở khóa), `hwc=CN`, pin 63%.
- Máy đang cài **đúng ROM KiProject** (so khớp nội dung): `boot`, `dtbo`, `vendor_boot`, `vbmeta`, `vbmeta_system` trùng bản tham chiếu; SHA256 của `system_a`, `system_ext_a`, `vendor_a`, `product_a` đọc trên máy bằng đúng các hash trong `logs/reference-ki-image-hashes.json`. ROM tự nhận là `OS4.0.2.0.XFRIDXM`, `mod_device=munch_id_global`.

## 2. Nguồn bằng chứng tìm thấy trên máy

| Nguồn | Nội dung |
|---|---|
| `/cache/recovery/ki-firststage.log` (178 KB) | log kernel của một lần khởi động thường, tới lúc nạp SELinux → `ki-firststage-redacted.log` |
| `/cache/mqsas/UnhealthyBootLog/bm_*.zip` (4 gói) | bugreport do bộ giám sát khởi động của Xiaomi ghi ở mốc 20, 300, 600, 900 giây |
| `/metadata/apex/` (gắn chỉ-đọc, `noload`) | trạng thái APEX lưu qua các lần cài |

## 3. Diễn biến lần khởi động thất bại (từ bugreport mốc 600 giây)

Chạy được:

- Kernel `4.19.325-Ki-kernel-v1.6` khởi động, first-stage `init` gắn `system`, `system_ext`, `product`, `vendor`, `odm`, `mi_ext` (EROFS) thành công.
- SELinux policy được nạp; `init` giai đoạn hai, `vold`, `keystore2`, `servicemanager`, `hwservicemanager`, `vndservicemanager` chạy.
- `apexd` kích hoạt 10 APEX không nén, **trong đó có `com.android.vndk.v30@1` từ `/system_ext/apex`** — bằng chứng chạy thật rằng `apexd` Android 17 chấp nhận APEX VNDK30.
- Không có kernel panic, không có `FATAL EXCEPTION`.

Hỏng:

- **`/system/bin/odsign` không liên kết được, lặp lại ~130 lần (5 giây một lần):** `CANNOT LINK EXECUTABLE "/system/bin/odsign": library "libstatspull.so" not found`. `libstatspull.so` nằm trong APEX `com.android.os.statsd`.
- APEX đó là dạng **nén** (`com.google.android.os.statsd_compressed.apex`). Cả **31 APEX nén đều không được kích hoạt**: `apexd-bootstrap` báo `Cannot directly mount compressed APEX …`, còn `apexd` chính thì kết thúc ngay (`OnStart done, duration=0`) mà không có dòng `Processing compressed APEX` nào.
- `odsign` không xong thì Zygote không bao giờ được khởi động (bugreport không có dòng nào của tiến trình Zygote) → máy đứng ở logo, bộ giám sát ghi quá hạn 300/600/900 giây.
- `netbpfload` chưa tới lượt chạy trong lần khởi động này, nên **chưa có bằng chứng nào về BPF**.

## 4. Nguyên nhân gốc

- Thuộc tính lúc khởi động: `ro.init.mnt_ns.count=1`, `apexd.config.compressed_apex=true`.
- Trên `/metadata` có file đánh dấu **`/metadata/apex/config/mount_before_data`** (0 byte) và `/metadata/apex/images/active` rỗng.
- Theo nguồn AOSP android17 đã ghim (`init/apex_init_util.cpp`, `init/mount_namespace.cpp`, `apexd/apexd.cpp`): khi `/metadata/apex` đã tồn tại, `init` chỉ nhìn file đánh dấu này để quyết định "APEX gắn được trước `/data`"; nếu có, `init` dùng **một** mount namespace và `apexd` **bỏ qua** bước kích hoạt dựa trên `/data` (`if (!IsMountBeforeDataEnabled()) ActivateApexesOnStart();`). APEX nén chỉ giải nén được vào `/data/apex/decompressed`, nên chúng không bao giờ được kích hoạt.
- AOSP chỉ tạo file đánh dấu khi ROM **không có** APEX nén (`CanMountBeforeDataOnNextBoot`). ROM hiện tại có 31 APEX nén, vậy file này là **tàn dư của một ROM cài trước đó**; wipe trong TWRP không xóa phân vùng `/metadata` (16 MB, tách riêng).

Kết luận: ROM KiProject không lên trên máy này **không phải vì kernel, VNDK hay SELinux**, mà vì trạng thái APEX cũ còn sót trong `/metadata`.

## 5. Ý nghĩa cho bản port của dự án

- Donor `pudding` của dự án cũng có **31 APEX nén** (`.capex`) và dùng cùng `apexd`/`init` Android 17, nên bộ ứng viên v1 sẽ vấp đúng lỗi này nếu `/metadata/apex` còn file đánh dấu. Quy trình thử phải xóa `/metadata` (hoặc ít nhất `/metadata/apex`).
- Đã có bằng chứng chạy thật cho: gắn EROFS, nạp policy với mapping 30.0, kích hoạt VNDK30, `hwservicemanager` chạy — trên tổ hợp Android 17 + vendor munch + kernel 4.19 backport của KiProject.

## 6. Cách khắc phục đề xuất (CHƯA làm; cần chủ máy đồng ý)

Xóa thư mục `/metadata/apex` (chỉ gồm 1 file đánh dấu rỗng, 1 file danh sách rỗng và thư mục phiên rỗng) rồi khởi động lại. Khi `/metadata/apex` không tồn tại, `init` coi là lần khởi động đầu và, vì có APEX nén, sẽ dùng hai mount namespace như thiết kế → `apexd` giải nén vào `/data`. Rủi ro: không đụng tới firmware hay bootloader; dữ liệu đã được wipe. Không bảo đảm máy lên tới màn hình chính — sau lỗi này có thể còn lỗi khác (ví dụ BPF), nhưng lần thử sẽ cho log mới.
