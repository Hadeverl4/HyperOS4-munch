# Kernel dựng thử v1 (LineageOS lineage-24.0 + bản vá uname) — 2026-11-20

**KHÔNG ĐƯỢC FLASH. Chỉ có file `Image` và cấu hình, dựng để kiểm tra trên PC. Không có `boot.img`, `dtbo`, module; chưa từng khởi động. Điện thoại không bị đụng tới.**

## 1. Kết quả dựng

| Mục | Giá trị |
|---|---|
| Nguồn | `LineageOS/android_kernel_xiaomi_sm8250` @ `6b34d24765327d746074c8e53b5ad0d24a51acc7` (`lineage-24.0`), tarball SHA256 `794c27d0…59c4e62` |
| Cấu hình | `vendor/kona-perf_defconfig` + `xiaomi/sm8250-common.config` + `xiaomi/munch.config` + `tools/compat-lab/kbuild/hyperos4-a17.config` |
| Trình biên dịch | Debian clang 16.0.6, `LLVM=1 LLVM_IAS=1` (không phải toolchain của LineageOS) |
| Phiên bản | `4.19.325-cip136-st20-perf` |
| `Image` | 53.532.688 byte, SHA256 `e2000f338360093cbad68533c1787c5fe78b22709fb977851387314ba23b9553` |
| Cấu hình cuối | `work/compat-lab/kernel-build-v1/config`, SHA256 `9abb1b3d…e578f2e` |
| Môi trường | container `hyperos4-kbuild:local`, không mạng; log `logs/compat-lab/kernel/build-v1.log` (kết thúc bằng `BUILD_DONE`) |

## 2. Thay đổi mã nguồn duy nhất của dự án

`work/compat-lab/kernel-build-v1/uname.patch` (sinh bởi `tools/compat-lab/kbuild/apply-uname-patch.py`): thêm tùy chọn `CONFIG_BPFLOADER_UNAME_OVERRIDE` (mặc định tắt). Khi bật, `uname(2)` trả `CONFIG_BPFLOADER_UNAME_RELEASE` (`5.10.199`) **chỉ** cho tiến trình có euid 0 và tên là `netbpfload`, `bpfloader` hoặc `uprobestats`; mọi tiến trình khác thấy phiên bản thật. Đã xác nhận trong `Image`: có chuỗi `5.10.199` và ba tên tiến trình.

Giới hạn: bản vá chỉ giúp qua bước kiểm phiên bản của `netbpfload`; nó không thêm tính năng kernel. Vì báo 5.10, bộ nạp sẽ thử nạp cả các chương trình BPF dành cho kernel ≥ 5.10; chúng có nạp được trên bản backport này hay không là **chưa biết** cho tới khi chạy thật. Ghi chú nhỏ: hai mục Kconfig đang nằm trong khối `if NAMESPACES` (vẫn hoạt động vì `NAMESPACES=y`, nên chuyển ra ngoài ở lần sửa sau).

## 3. Kiểm tra tĩnh với kernel mới

| Kiểm tra | Kết quả |
|---|---|
| Yêu cầu vô điều kiện của kernel 5.10 trong matrix FCM 7 của donor | **267/267** đạt (kernel gốc: 253/267) — `logs/compat-lab/kernel/kernel-build-v1-vs-a17-fcm7-5.10.json` |
| `checkvintf` AOSP android17 trên image thử nghiệm v1 + `/apex` + kernel `4.19.325` với cấu hình mới | **COMPATIBLE**, exit 0 — `logs/compat-lab/checkvintf-a17/run-test-images-v1-kernel-v1.txt` |
| Có backport BPF trong `Image` | có `bpf_ringbuf_output`; cây nguồn có `ringbuf.c`, `btf.c`, `trampoline.c`, `bpf_iter.c` |

## 4. Driver so với 44 module `.ko` của vendor gốc (tra ký hiệu trong `System.map`)

Kernel mới khác phiên bản nên **không nạp được** các `.ko` gốc (dựng cho `4.19.157-perf`, `CONFIG_MODVERSIONS=y`). Vì vậy driver phải có sẵn trong kernel:

- **Có sẵn trong kernel**: âm thanh (q6/apr, bolero, wcd938x, wsa881x, tfa98xx, máy `kona`, usf, hdmi), Wi‑Fi `qca_cld3` (cấu hình `qca6390`), vân tay `fpc` và `goodix`, `exfat`, `rmnet_perf`/`rmnet_shs` (có ký hiệu), màn hình Xiaomi (`mi_disp_*`, `dsi_panel_mi`), cảm ứng FocalTech và `xiaomi_touch`.
- **Không thấy**: `cs35l41`, `llcc_perfmon`, `mpq-adapter`/`mpq-dmx`, `rdbg`, `gspca_main`, `lcd`, `fragmentize`, `sla`.

Chưa biết: `qca6490` (cấu hình chỉ nêu `qca6390`; cần xác định munch dùng chip nào); vendor gốc phản ứng thế nào khi lệnh nạp `.ko` thất bại; driver màn hình trong cây này (nhánh AOSP của LineageOS) có khớp HAL màn hình của vendor HyperOS gốc không — README của một kernel cùng họ cảnh báo dùng sai biến thể thì màn hình đen.

## 5. Còn thiếu để thành thứ có thể thử trên máy

- `boot.img` (kernel + ramdisk gốc), `dtbo`/DTB tương ứng (bản dựng này không dựng DTB), phương án AVB/vbmeta.
- Quyết định về biến thể driver màn hình (LineageOS/AOSP hay MIUI).
- Toàn bộ kiểm chứng lúc chạy: nạp BPF, SELinux, APEX, HAL.
- Đồng ý riêng của người dùng và kế hoạch sao lưu/khôi phục trước mọi thao tác flash.
