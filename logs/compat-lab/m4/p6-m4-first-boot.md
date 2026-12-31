# M4 P6 / Q6 bước 0: flash và khởi động lần đầu M4 v1-gl trên máy (2026-12-07)

Chủ máy đồng ý cụ thể ("Đồng ý flash M4", 19:05) và có mặt bên máy. CP-0763..0766.

## Trước khi flash (chỉ đọc, CP-0763)

- Máy đang chạy trạng thái CP-0690 (M2.8: system v2, system_ext v8, product v18 camera 6.7, mi_ext v4, boot/vendor/odm KiProject). Không có root nên không băm phân vùng; các dấu hiệu khớp: kernel `4.19.325-Ki-kernel-v1.6`, vendor patch 2025-04-01, camera 6.7.000070.0, `ro.miui.google.csp=true`, `munch_global`, vi-VN.
- `ro.crypto.state=unsupported`: `twrp wipe data` giữ `/data/media` đọc được.
- Pin 86%, sạc USB. Dry run M4 và M28 (quay lui): SHA256 đủ 8 file ĐẠT.

## Flash (CP-0764), log `logs/compat-lab/m4/p6-flash-M4-20261207-190715.log`

| Bước | Kết quả |
|---|---|
| `adb reboot fastboot` → TWRP fastbootd | `is-userspace: yes`, `current-slot: a` |
| `getvar all` | đã ghi log, serial che |
| `flash system` / `system_ext` / `product` (v1-gl) | OKAY mọi khối (19:08:25 → 19:11:50) |
| `resize-logical-partition mi_ext_a 1139179520` | OKAY |
| `reboot recovery`, `push` zip, `twrp install` | `mi_ext_a OK sha256 verified` |
| `twrp wipe data` (giữ `/data/media`), `rm -rf /metadata/apex` | Done |
| `adb reboot` | script exit 0 |

Boot chain, vendor và odm KiProject không bị đụng tới.

## Khởi động lần đầu (CP-0765, CP-0766)

Chủ máy báo tới màn thiết lập. Sau khi chủ máy bật Gỡ lỗi USB, đọc qua adb (uptime 12 phút):

- `sys.boot_completed=1`, SELinux **Enforcing**, Android 17 / SDK 37, slot `_a`, kernel `4.19.325-Ki-kernel-v1.6`.
- Bản dựng: `OS4.0.4.0.XPCMIXM` (Global), product build date 1795529476 = `product-v1-gl`, `munch_global`, `ro.miui.build.region=global`, `ro.rom.zone=2`, vi-VN, patch hệ thống 2026-11-01, patch vendor 2025-04-01.
- `ro.product.cpu.abilist=arm64-v8a`, `abilist32` rỗng, `zygote64`; có `/system/lib` và `/system/bin/linker` (lớp 32-bit ghép từ CN).
- Dịch vụ init: 78 đang chạy, **0 dịch vụ `restarting`**; các dịch vụ `stopped` là loại oneshot.
- HAL/tiến trình đang chạy: `android.hardware.audio.service` (vendor Ki là ELF32 theo `vendor-elf32-kiproject-v1.json`), `audioserver`, `media.codec`, `media.swcodec`, `media.hwcodec`, camera provider, `cameraserver`, GNSS, sensors, Bluetooth, NFC NXP. Không có root nên không đọc trực tiếp ELF class của tiến trình.
- APEX `com.android.vndk.v30` có `libuw.so` (shim unwinder, CP-0688).
- 51 cảm biến phần cứng, 4 camera, Wi-Fi bật, màn hình 60/90/120 Hz, SIM `LOADED`, baseband có phiên bản.
- Google: GMS, GSF, Play Store, Gboard có mặt; 424 gói.
- Pin 77% (sau flash), 39.6 °C khi đang sạc và tối ưu app lần đầu; thermal status 0.

### Crash từ lúc khởi động

- `com.google.android.dialer` 1 lần lúc 19:15: `WorkManager can't be accessed from direct boot` (trước khi mở khóa lần đầu). Lành tính, thường gặp.
- `com.android.camera` 6.7 (ngoại lệ K8) 1 lần lúc 19:20, native SIGABRT trong `/vendor/lib64/libanc_dc_base.so`: `DNNError: bad input shape for polyadic operator: {2}, {4}`. Thư viện AI của vendor KiProject; chưa rõ chủ máy có mở camera lúc đó không. Cần chủ máy thử camera.
- dropbox: 2 `system_app_crash`, 1 `system_app_native_crash`, 1 tombstone (chính 2 crash trên).

## Chủ máy thử M4 (~2 giờ, CP-0767, CP-0768)

Chủ máy trả lời:
- **Ổn:** gọi/SMS/4G, âm thanh, vân tay; Wi-Fi, Bluetooth, NFC, GPS, Google/Play.
- **Camera 6.7 lỗi:**
  - góc rộng không có thuật toán chỉnh méo (góc cong);
  - zoom không xa được;
  - crash khi chụp chân dung;
  - crash hoặc lỗi ở chế độ khác;
  - ảnh/video bị lỗi.
- **Giật/lag** khi so với M2.8.

Đọc qua adb (chỉ đọc, uptime 2:19):
- Không tự khởi động lại, 0 dịch vụ `restarting`. dropbox không có ANR, watchdog hay `data_app_crash`.
- Crash mới duy nhất: camera lúc 21:05:42, `DNNError: bad input shape for polyadic operator: {2}, {4}`.
  - Backtrace `libanc_dc_base.so` ← `libwa_depth.so` (xử lý chiều sâu/chân dung, vendor KiProject).
  - **Cùng lỗi đã có từ 11-25** (`logs/compat-lab/camera/tomb2.txt`) và M2.8b (race `libwa_depth`/`libanc_dc_base` khi rời chế độ chân dung). Lỗi có sẵn, không phải do M4.
  - Main log đã cuộn (dòng cũ nhất 21:08) nên không thấy lỗi camera "không crash".
- Vân tay: HAL sống (HAL deaths 0); lúc đọc có 0 vân tay đăng ký (acquire 30, reject 6). Chủ máy báo vân tay ổn.
- Mạng: voice/data `IN_SERVICE`, LTE.
- Pin 97%, sạc USB máy tính 500 mA, 32.1 °C, thermal status 0. RAM khả dụng 2.5/7.8 GB.
- Mượt:
  - SystemUI 50,173 khung hình: janky 1.80% (legacy 13.08%), p90 20 ms, p99 69 ms, missed vsync 419. Renderer Skia (Vulkan), launcher Impeller (Vulkan), màn hình 120 Hz.
  - Trần tần số CPU thấp hơn tối đa phần cứng: cpu4 2,054,400 / 2,419,200 kHz, cpu7 2,361,600 / 3,187,200 kHz (governor schedutil, `powermode=enhance`, `low_power=0`).
  - Khả năng cao trần do thermal/perf của vendor KiProject đặt khi đang sạc; chưa xác minh. Giật launcher đã ghi từ M2.5, nên chưa kết luận M4 tệ hơn.

Nhận định:
- Lỗi camera gắn với cặp app 6.7 (K8) + thư viện thuật toán vendor KiProject: chỉnh méo góc rộng (`libwa_widelens_undistort`), zoom, chiều sâu.
- M3Base thay vendor bằng vendor gốc munch (vendor-q3), nên camera phải đánh giá lại ở đó; sửa trên M4 ít giá trị.
- Giật/lag cần trace (perfetto) nếu còn sau M3Boot/M3Base, vì cả kernel lẫn vendor đều đổi.

## Kết luận

M4 v1-gl **khởi động và chạy** trên máy thật: dịch vụ ổn định, phần cứng cơ bản có mặt. Đây chỉ là bằng chứng ban đầu; chưa thử: gọi điện/SMS/dữ liệu di động, âm thanh loa/mic, camera chụp/quay, vân tay, NFC, IR, Bluetooth ghép nối, GPS, sạc đầy, ngủ/thức, độ ổn định lâu.

Quay lui nếu cần: `tools\compat-lab\m4\flash-m4.ps1 -Set M28 -Execute` (cũng xóa dữ liệu app, giữ ảnh/file).

Q6 bước tiếp: chủ máy thử M4 cơ bản, rồi `flash-munch-base.ps1 -Target M3Boot -Execute` (cần đồng ý riêng).
