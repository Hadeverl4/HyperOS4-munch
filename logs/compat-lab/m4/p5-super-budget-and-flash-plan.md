# M4 P5 — Ngân sách super và quy trình flash / quay lui (CHỈ TÀI LIỆU, CHƯA FLASH)

Ngày 2026-12-07. Mọi image dưới đây là image thử trên PC, **chưa từng chạy trên máy**. Không lệnh nào trong tài liệu này được chạy nếu chủ dự án chưa đồng ý cụ thể (P6).

## 1. Bộ image M4 v1-gl

| Phân vùng | File | Bytes | SHA256 |
|---|---|---:|---|
| system | `work/compat-lab/system-v1-gl/out/system.img` | 912,646,144 | `14f2a5ae71c72d22f90f8fdb04ebef33c957800e3b0d23f62a426dd34c7ff3a2` |
| system_ext | `work/compat-lab/system_ext-v1-gl/out/system_ext.img` | 769,851,392 | `d5d4cdb0d9782cfdf0d8c562a8003b1bec1233ea287e586e93e89e6e66d79e10` |
| product | `work/compat-lab/product-v1-gl/out/product.img` | 3,816,583,168 | `4dc5202091ae510c502f9728609b5cdd7d5cf62d9bbc0b438a56ea65b3b09fb6` |
| mi_ext | `work/compat-lab/mi_ext-v1-gl/out/mi_ext.img` (zip TWRP `mi_ext_v1_gl.zip`) | 1,139,179,520 | `422fa11095669deaaa5dab329870ac5fa5af092f6d27a841d1e245c9c83e4b52` (zip `d53bc698…6fe2`) |
| vendor, odm, boot, vendor_boot, dtbo, vbmeta* | KHÔNG đổi (KiProject đang có trên máy) | — | — |

## 2. Ngân sách nhóm `qti_dynamic_partitions_a` (tối đa 9,122,611,200 B = 8.496 GiB)

So với bộ M2.8 (system v2 / system_ext v8 / product v18 / mi_ext v4 — giả định là bộ đang trên máy; **chưa đọc lại từ máy**):

| Phân vùng | M2.8 (B) | M4 v1-gl (B) | Chênh |
|---|---:|---:|---:|
| system | 975,257,600 | 912,646,144 | −62,611,456 |
| system_ext | 855,195,648 | 769,851,392 | −85,344,256 |
| product | 3,242,008,576 | 3,816,583,168 | +574,574,592 |
| mi_ext | 168,828,928 | 1,139,179,520 | +970,350,592 |
| vendor (KiProject) | 1,113,554,944 | 1,113,554,944 | 0 |
| odm | 57,344 | 57,344 | 0 |
| **Tổng** | **6,354,903,040** | **7,751,872,512 (7.219 GiB)** | +1,396,969,472 |

- Còn trống **1,370,738,688 B (1.277 GiB)** → **VỪA** (chỉ xét kích thước).
- Mọi image chia hết cho 4096.
- Nếu các phân vùng `_b` có chiếm chỗ thì con số trên sai. Trước khi flash phải đọc `fastboot getvar all` (chỉ đọc) để kiểm kích thước thực tế.
- Super vật lý 9,126,805,504 B; backup nguyên super ở `work/m3-backup/2026-11-26/super.img`.

## 3. Điều kiện trước khi flash (P6)

1. Chủ dự án đồng ý cụ thể cho lần flash M4, **chấp nhận wipe data**. Lý do: app và chữ ký đổi từ CN sang Global (Contacts/Dialer/Mms…). `/data/media` (ảnh, file) được giữ khi dùng `twrp wipe data`, nhưng vẫn nên tự sao lưu.
2. Pin > 60%, cáp tốt, PC có driver fastbootd (WinUSB, đã làm ở M2).
3. Kiểm lại SHA256 của 4 image và zip trên PC ngay trước khi flash.
4. Có sẵn bộ quay lui (mục 5) và backup m3 (`work/m3-backup/2026-11-26`, `SHA256SUMS.pc` khớp).

## 4. Quy trình flash đề xuất (CHƯA CHẠY)

Máy đang ở TWRP 3.7.1_12, slot `_a`, bootloader đã mở khóa. **Không relock.**

```text
# A. fastbootd (từ TWRP: Advanced > Fastboot, hoặc adb reboot fastboot)
fastboot getvar is-userspace          # phải là yes
fastboot getvar current-slot          # a
fastboot flash system     work/compat-lab/system-v1-gl/out/system.img
fastboot flash system_ext work/compat-lab/system_ext-v1-gl/out/system_ext.img
fastboot flash product    work/compat-lab/product-v1-gl/out/product.img
fastboot resize-logical-partition mi_ext_a 1139179520   # fastbootd TWRP resize được nhưng không ghi được mi_ext_a
# B. TWRP
fastboot reboot recovery
adb push work/compat-lab/mi_ext-v1-gl/mi_ext_v1_gl.zip /tmp/
adb shell twrp install /tmp/mi_ext_v1_gl.zip            # zip tự kiểm size + SHA256 sau khi ghi
adb shell twrp wipe data                                # BẮT BUỘC (CN -> Global)
adb shell rm -rf /metadata/apex                          # bài học M2: xóa trạng thái APEX cũ
adb reboot
```

- Thứ tự: thu nhỏ trước (system, system_ext), rồi mới tăng (product, mi_ext). Kể cả không theo thứ tự này, phần trống hiện có khoảng 2.77 GB vẫn đủ.
- Lần khởi động đầu có thể lâu (dex2oat toàn bộ app Global).

## 5. Quay lui

- **Mức 1 — về M2.8 (đã chạy ổn trên máy):**
  - fastbootd: `system-v2/out/system.img`, `system_ext-v8/out/system_ext.img`, `product-v18/out/product.img`.
  - `resize-logical-partition mi_ext_a 168828928`, rồi zip `mi_ext-v4/mi_ext_v4.zip` trong TWRP.
  - Lại phải `twrp wipe data` (Global → CN).
- **Mức 2 — về đúng trạng thái 26/11:** dùng `work/m3-backup/2026-11-26/RESTORE.md` (nguyên super + boot/dtbo/vendor_boot/vbmeta).

## 6. Kiểm thử sau khi boot (P7)

- Khởi động xong, kiểm `getprop ro.product.mod_device` = `munch_global` và `ro.build.version.incremental` = `OS4.0.4.0.XPCMIXM`.
- Âm thanh (loa, tai nghe, cuộc gọi) — phụ thuộc audio HAL 32-bit (lớp CN được ghép).
- Video và codec (Codec2/OMX 32-bit), camera theo danh sách cũ, độ sáng (thanh trượt Settings tới 100%), NFC, IR, Bluetooth, GPS, SIM/VoLTE, 120 Hz.
- `adb logcat -b crash`, `dmesg | grep -i linker`: tìm dịch vụ 32-bit lỗi.

## 7. Rủi ro còn lại

- Lớp 32-bit CN trên system Global: P0 chỉ kiểm tĩnh (ELF closure, libc export). Hành vi lúc chạy chưa biết.
- Runtime APEX CN thay cho Global: apex_manifest giống, libc64 cùng Build ID. apexd chưa chạy thật.
- Camera 6.7 trên framework Global chưa thử.
- Play Integrity, Wallet và app ngân hàng không được đảm bảo.
- D: chỉ còn khoảng 44 GB. Nếu cần build lại, phải dọn `work/` trước.
