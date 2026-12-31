# Bằng chứng chạy thật: ROM KiProject (HyperOS 4 / Android 17) trên munch của chủ máy — 2026-11-24

**ROM đang chạy là bản KiProject của bên thứ ba có sẵn trên máy, KHÔNG phải bộ image của dự án. Mọi thao tác ở đây là đọc qua `adb shell` với quyền `shell` (không root). Log thô chỉ nằm trong thư mục tạm của phiên; số serial và mã định danh không được ghi lại.**

## 1. Chuỗi sự kiện

1. Máy cài đúng ROM KiProject (đã so khớp SHA256 từng phân vùng), wipe trong TWRP, nhưng không lên: `odsign` thiếu `libstatspull.so` vì 31 APEX nén không được kích hoạt (file đánh dấu cũ `/metadata/apex/config/mount_before_data`). Chi tiết: `kiproject-boot-failure-analysis.md`.
2. Được chủ máy đồng ý, xóa `/metadata/apex` (CP-0541).
3. Lần khởi động kế tiếp: APEX giải nén, `odsign` và `odrefresh` xong; bị ngắt giữa chừng do giữ nút nguồn (CP-0542).
4. Lần khởi động sau đó: **lên màn hình chọn ngôn ngữ** (chủ máy xác nhận, CP-0543); `adb shell` dùng được sau khi bật gỡ lỗi USB.

## 2. Trạng thái hệ thống khi đang chạy (uptime ~7 phút)

| Mục | Giá trị đọc được |
|---|---|
| Android | 17, SDK 37, `OS4.0.2.0.XFRIDXM`, `mod_device=munch_id_global` |
| Kernel (nhìn từ `shell`) | `4.19.325-Ki-kernel-v1.6` — tiến trình thường thấy phiên bản thật |
| `sys.boot_completed` | 1; `system_server` khởi động 1 lần (không lặp) |
| Mount namespace | `ro.init.mnt_ns.count=2` (đúng thiết kế khi có APEX nén) |
| APEX | `/apex/com.android.vndk.v30`, `…os.statsd`, `…tethering`, `…wifi` đều có mặt |
| BPF | `netd` đang chạy (chỉ được khởi động sau khi bộ nạp BPF xong); `netbpfload` và `uprobestatsbpfload` có chạy; không có dòng lỗi BPF nào trong log |
| HIDL | `hwservicemanager` chạy, `hwservicemanager.disabled=false`; `lshal` liệt kê 469 dòng dịch vụ |
| VNDK | `ro.vndk.version=30` |
| Mã hóa dữ liệu | `ro.crypto.state=unsupported` (dữ liệu KHÔNG mã hóa) |
| Màn hình | 1080×2400, mật độ 440 |
| Gói ứng dụng | 402 |
| Ngôn ngữ | chủ máy chọn `vi-VN`; mặc định của ROM `en-GB` |

## 3. Phần cứng (đọc qua `dumpsys`, chưa thử thao tác thật)

| Phần | Kết quả |
|---|---|
| Sạc/pin | USB, đang sạc, 64%, 4,010 V, pin 39,8 °C, tối đa 5 V / 0,5 A (cổng PC) |
| Nhiệt | CPU 55–57 °C trong lúc tối ưu ứng dụng lần đầu |
| Wi‑Fi | bật, chưa kết nối mạng nào |
| Sóng di động | không có SIM; modem vẫn đo được tín hiệu WCDMA (−69 dBm) |
| Camera | 4 thiết bị camera được liệt kê |
| Cảm biến | 51 cảm biến phần cứng |
| Vân tay | `FingerprintProvider/defaultHIDL`, chưa đăng ký dấu nào |
| Âm thanh | luồng xuất `AudioOut_D` 48 kHz tồn tại (đang chờ) |
| NFC | `cmd nfc status` báo "Nfc is enabled" — trái với dự đoán tĩnh M17 trên donor `pudding`; ROM này dùng donor/ứng dụng NFC khác |
| Hồng ngoại | `dumpsys consumer_ir` không cho đầu ra hữu ích; chưa kết luận |

## 4. Log

- 144.227 dòng logcat. Không có `FATAL EXCEPTION`; không có `CANNOT LINK` hay `dlopen failed`.
- 914 dòng `avc: denied`. Nhóm lớn nhất: `kernel → device {write}` (158), các ứng dụng → `adbd_tradeinmode` (243 gộp), `vold → sysfs_memory` (35), vài dịch vụ vendor (`hal_mtdservice_default`, `vendor_qti_init_shell`) và tra cứu `hyperos_cust_feature_resolve_service`. Không dòng nào chặn khởi động.
- 2 dòng `Fatal signal … (init)` trong tiến trình tên `init` (chưa xác định là dịch vụ nào; hệ thống vẫn chạy).

## 5. Ý nghĩa cho dự án

Các câu hỏi dự án không trả lời được trên PC, nay có bằng chứng trên chính máy đích (với tổ hợp của KiProject):

- Android 17 **khởi động được** trên vendor Android 11-era của munch với kernel 4.19 backport + phiên bản giả cho bộ nạp BPF.
- `apexd` Android 17 kích hoạt VNDK30; HAL HIDL đăng ký được (469 dịch vụ); policy SELinux với mapping 30.0 nạp và hệ thống hoạt động ở chế độ enforcing với một số từ chối không chí mạng.
- Bộ nạp BPF không chặn khởi động.

Giới hạn: đây là kernel, vendor, `dtbo` và system của KiProject (donor của họ khác donor `pudding` CN của dự án; kernel kèm KernelSU/SUSFS; vendor của họ khác vendor CN gốc 14 MB). Kết quả không tự động chuyển sang bộ image của dự án. Chưa thử thao tác thật: gọi điện, dữ liệu di động, chụp ảnh, mở khóa vân tay, VoLTE, hồng ngoại, sạc nhanh.
