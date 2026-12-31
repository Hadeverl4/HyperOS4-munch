# Hướng A — kernel 4.19 có backport BPF: khảo sát — 2026-11-20

**Chỉ là nghiên cứu trên PC. Chưa tải mã nguồn kernel đầy đủ, chưa dựng kernel, chưa tạo `boot.img`, không thao tác lên điện thoại. Thay `boot` trên máy cần sự đồng ý riêng và kế hoạch sao lưu/khôi phục.**

## 1. KiProject vượt kiểm tra `netbpfload` bằng cách nào (bằng chứng tĩnh)

Phân tích `work/reference-ki/images/boot.img` (kernel SHA256 `d7851ef2ed67…a222f56`, `tools/compat-lab/inspect-ki-kernel.py`, kết quả `logs/compat-lab/kernel/ki-kernel-inspect.json`, cấu hình trích ra `logs/compat-lab/kernel/ki-kernel-extracted.config`):

- **Báo phiên bản giả theo tên tiến trình.** Kernel chứa đúng ba tên tiến trình `netbpfload`, `bpfloader`, `uprobestats` và chuỗi `5.15.404`, trong khi phiên bản thật là `4.19.325-Ki-kernel-v1.6`. Đây là dạng bản vá phổ biến: `uname` trả phiên bản giả cho riêng các tiến trình nạp BPF. Mình chỉ thấy chuỗi, chưa đọc được mã, nên điều kiện kích hoạt chính xác chưa rõ.
- **Có backport BPF thật**, không chỉ giả phiên bản: `bpf_ringbuf_*`, `bpf_probe_read_kernel`, `bpf_ktime_get_boot_ns`, `bpf_sk_storage_*`, `bpf_get_netns_cookie`, `btf_vmlinux`.
- Cấu hình khác bản gốc 358 mục; liên quan: bật `NET_ACT_BPF`, `HIDRAW`, `RD_LZ4`, `BPF_JIT_DEFAULT_ON`, `CGROUP_PIDS`, `CGROUP_DEVICE`; tắt `ANDROID_PARANOID_NETWORK`. Kèm theo `KSU`, `KSU_SUSFS` (root + che giấu) — **không cần cho mục tiêu của dự án và làm thay đổi bảo mật thiết bị**.

## 2. Nguồn kernel công khai đã xác minh là tồn tại

| Nguồn | Trạng thái (đã kiểm) | Điểm mạnh | Vấn đề |
|---|---|---|---|
| **MiCode `Xiaomi_Kernel_OpenSource`, nhánh `munch-s-oss`** (`9aba441cf6cd…`) | Có nhánh (git ls-remote) | Nguồn chính thức của Xiaomi cho munch; khớp vendor/driver gốc | Là 4.19.157 đời Android 12, không có backport BPF; phải tự backport khối lượng lớn |
| **LineageOS `android_kernel_xiaomi_sm8250`, nhánh `lineage-24.0`** (`6b34d2476532…`, cập nhật 09/2026) | Đã đọc `Makefile`, `kernel/sys.c`, `include/uapi/linux/bpf.h`, cấu hình munch | 4.19.325 (CIP); thư mục `kernel/bpf` có `ringbuf.c`, `btf.c`, `trampoline.c`, `bpf_iter.c`, `bpf_lsm.c`… (BPF gần mức 5.10); có `munch.config`; không root, không ép xung | `kernel/sys.c` **không** có bản vá giả phiên bản (LineageOS tự dựng userspace nên không cần) → vẫn phải thêm; bản AOSP, driver màn hình khác bản MIUI/HyperOS |
| **`liyafe1997/kernel_xiaomi_sm8250_mod`** (nhánh `android15-lineage22-mod`, `…-ebpf`) | Đã đọc README | Dựa trên kernel LineageOS 22.1; có **biến thể MIUI** cho vendor MIUI/HyperOS; hỗ trợ munch | README: dùng sai biến thể (AOSP trên MIUI/HyperOS) thì **màn hình đen**; kèm SukiSU/SUSFS; nền Android 15, chưa kiểm nhánh `-ebpf` |
| KiKernel v1.6 (trong ROM tham chiếu) | Chỉ có file nhị phân | Đã ghép cặp với một bản port Android 17 → munch | Không có nguồn để rà; kèm KSU/SUSFS và ép xung/hạ áp; README của ROM tự khai chưa thử khởi động bản đầy đủ |

## 3. Rủi ro riêng của việc đổi kernel trên vendor gốc

- **Module kernel trong vendor gốc**: `vendor_a` gốc có 44 file `.ko` (âm thanh `audio_*`, Wi‑Fi `qca_cld3_qca6390/6490`, vân tay `fpc1540`/`gf_spi`, `lcd`, `exfat`…) dựng cho `4.19.157-perf`. Kernel phiên bản khác sẽ không nạp được chúng (vermagic) trừ khi các driver đó được dựng sẵn trong kernel. Vendor của KiProject có danh sách `.ko` gần như y hệt (thiếu `sla.ko`) nên chưa rõ họ xử lý thế nào.
- **Driver màn hình MIUI khác AOSP** (theo README của liyafe1997): chọn sai là màn hình đen.
- **`dtbo`/`vendor_boot`**: kernel mới có thể cần `dtbo` tương ứng; README trên khuyên giữ `dtbo` gốc.
- **Giả phiên bản không thay thế tính năng**: chương trình BPF của Android 17 cần tính năng thật. Bản LineageOS có backport rộng nên khả năng đạt cao hơn kernel gốc + giả phiên bản, nhưng chưa có kiểm chứng nào.
- 14 mục cấu hình mà kernel gốc thiếu so với yêu cầu 5.10 (xem `kernel-a17-report.md`) cũng phải được bật trong kernel mới.

## 4. Đề xuất

Nền tốt nhất về độ tin cậy và khả năng rà soát: **kernel LineageOS `lineage-24.0`** (BPF backport sẵn, 4.19.325, không root) + **một bản vá nhỏ, tự viết, rà được** để `uname` báo ≥ 5.10 cho `netbpfload` (kiểu commit "Only fake uname on very first call of netbpfload" của các cây nabu/Samsung) + bật các mục cấu hình còn thiếu. Điểm phải giải quyết trước khi dựng: tương thích với **vendor HyperOS gốc** (driver màn hình, 44 module `.ko`). Nếu không giải quyết được trên nền LineageOS thì phương án thay thế là biến thể MIUI của `liyafe1997` (tắt SukiSU/SUSFS nếu cấu hình cho phép).

Việc có thể làm tiếp trên PC, theo thứ tự:

1. Tải nguồn `lineage-24.0` (ghim commit) và đối chiếu: driver màn hình/đèn nền/cảm ứng của munch so với `munch-s-oss`; driver nào trong 44 `.ko` đã được dựng sẵn.
2. Viết bản vá `uname` cho `netbpfload` và danh sách thay đổi cấu hình.
3. Dựng thử kernel trong Docker (chỉ để xác nhận dựng được và trích cấu hình), rồi chạy lại `checkvintf` với cấu hình kernel mới.
4. Không tạo `boot.img` để flash cho tới khi có đồng ý riêng.

## Nguồn tham khảo

- [e Foundation nabu kernel: "Fake uname to 4.19 for bpfloader/netd"](https://gitlab.e.foundation/e/devices/android_kernel_xiaomi_nabu/-/commit/fa9295930b2768e755d76e166623b2c444388a5a)
- [e Foundation nabu kernel: "Only fake uname on very first call of netbpfload"](https://gitlab.e.foundation/e/devices/android_kernel_xiaomi_nabu/-/commit/ac13095c5f3ca72ef11fed15e364775319def91e)
- [Evolution-X kernel_samsung_universal9830 commit history](https://git.evolution-x.org/Evolution-X-Devices/kernel_samsung_universal9830/commits/branch/bka/kernel)
- [AOSP NetBpfLoad.cpp](https://android.googlesource.com/platform/packages/modules/Connectivity/+/9fecf5dee1/bpf/loader/NetBpfLoad.cpp)
- [MiCode Xiaomi_Kernel_OpenSource](https://github.com/micode/xiaomi_kernel_opensource)
- [LineageOS android_kernel_xiaomi_sm8250](https://github.com/LineageOS/android_kernel_xiaomi_sm8250)
- [liyafe1997/kernel_xiaomi_sm8250_mod release notes](https://newreleases.io/project/github/liyafe1997/kernel_xiaomi_sm8250_mod/release/20250403)
