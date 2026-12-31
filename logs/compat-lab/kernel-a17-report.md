# Kernel 4.19.157 với userspace Android 17 — 2026-11-20

**Kết luận: cấu hình "kernel gốc 4.19.157 + system Android 17 của donor" KHÔNG thể khởi động xong. Đây là lỗi chặn cứng mới, tìm thấy bằng phân tích tĩnh trên PC (không thao tác lên điện thoại).**

## 1. Lỗi chặn cứng: `netbpfload` yêu cầu kernel ≥ 5.10

- Nguồn AOSP android17 (`packages/modules/Connectivity` `347fbd34b368…`, `bpf/loader/NetBpfLoad.cpp`, dòng 1569–1587): "25Q2 bumps the kernel requirement up to 5.4" (`return 6`), "25Q4 … up to 5.10" (`return 7`), "26Q4 … up to 5.15". Android 17 thuộc mốc sau 25Q4, nên kernel dưới 5.10 làm `netbpfload` thoát với mã lỗi.
- **File thực thi thật trong donor** có đúng các đoạn kiểm tra này: `bin/netbpfload` trong `com.android.tethering.capex` (SHA256 file `c6b2fdb0f68a…f28db5f5`, 102.536 byte) chứa chuỗi `Android 25Q2 requires kernel 5.4.`, `Android 25Q4 requires kernel 5.10.`, `Android 26Q4 requires kernel 5.15.` — `logs/compat-lab/kernel/donor-netbpfload-strings.json`.
- Hậu quả theo `netbpfload.rc` của donor: `exec_start bpfloader` rồi `wait_for_prop bpf.progs_loaded 1` ("this will hang if bpfloader fails"); dịch vụ có `reboot_on_failure`. Tức là máy treo hoặc khởi động lại liên tục, `netd` không bao giờ chạy.
- Cùng file còn cảnh báo `Android V+ requires 4.19 kernel to be 4.19.236+` (bản gốc là 4.19.157); riêng mục này chỉ ghi log.

Chưa xác minh: cách `isAtLeast25Q4` được tính trong bản dựng của Xiaomi (định nghĩa nằm ngoài các file đã lấy), và chưa chạy thật. Nhưng chuỗi lỗi có mặt trong file thực thi của donor và donor là Android 17.

## 2. ROM tham chiếu KiProject né việc này thế nào (suy đoán có cơ sở, chưa chứng minh)

KiProject dùng kernel tùy biến 4.19.325 có KernelSU + SUSFS. SUSFS có chức năng giả mạo chuỗi phiên bản kernel (`uname`); các bản port kiểu này thường kết hợp backport BPF và giả phiên bản để qua `netbpfload`. Mình chưa kiểm chứng KiProject làm đúng như vậy. Giả mạo phiên bản không cung cấp tính năng kernel thật: chương trình BPF cần tính năng của 5.10 vẫn có thể nạp thất bại.

## 3. Khoảng cách cấu hình kernel (chỉ để tham khảo)

`tools/compat-lab/kernel-a17-gap.py`: so cấu hình 4.19.157 gốc với yêu cầu **vô điều kiện** của kernel 5.10 trong `compatibility_matrix.7.xml` (mức thấp nhất donor hỗ trợ): 253/267 đạt, 14 không đạt — `NET_ACT_BPF`, `NET_CLS_MATCHALL`, `NET_SCH_TBF`, `NET_ACT_POLICE`, `XFRM_MIGRATE`, `TRACE_GPU_MEM`, `HIDRAW`, `RD_LZ4`, `ANDROID_PARANOID_NETWORK` (đang bật, cần tắt), `AS_IS_LLVM`, `LD_IS_LLD`, `HID_PLAYSTATION`, `PLAYSTATION_FF`, `SONY_FF`. Khác phiên bản kernel nên đây không phải phán quyết của libvintf (`logs/compat-lab/kernel/munch-4.19-vs-a17-fcm7-5.10.json`). Ngoài ra kernel gốc dùng ION, không có dmabuf heaps và BTF.

`checkvintf` trước đó báo COMPATIBLE vì thiết bị khai FCM 5 nên chỉ bị so với yêu cầu kernel của Android 11; phép so đó không phản ánh yêu cầu của các module Android 17.

## 4. Đọc image EROFS mới: không thấy vấn đề

- Các trường định dạng trong superblock của `system.img`/`system_ext.img` mới (`feature_compat 0x3`, `feature_incompat 0x1`, `blkszbits 12`, khoảng cách LZ4 65535, không thiết bị phụ, không tiền tố xattr) **trùng hệt** `system_a.img` gốc của munch.
- Trình đọc cũ hơn (erofs-utils 1.7.1) kiểm và giải nén được cả hai image (exit 0).
- Kernel gốc có `CONFIG_EROFS_FS`, `_ZIP`, `_XATTR`, `_SECURITY`.
- Chưa mount bằng chính kernel 4.19.157.

## 5. Các hướng đi (cần người dùng quyết định; chưa làm gì)

| Hướng | Nội dung | Đánh đổi |
|---|---|---|
| A. Kernel tùy biến 4.19 | Dùng/dựng kernel 4.19 có backport BPF và báo phiên bản ≥ 5.10 (kiểu KiKernel) | Phải thay `boot`; kernel bên thứ ba hoặc tự dựng từ nguồn kernel munch; giả phiên bản không bảo đảm BPF chạy đúng; KiKernel kèm KSU/SUSFS/ép xung |
| B. Sửa `netbpfload` | Thay/vá file trong APEX tethering để bỏ kiểm tra | Phải ký lại APEX mainline; mất cập nhật module; BPF vẫn có thể hỏng trên 4.19 |
| C. Đổi donor | Dùng bản HyperOS dựa trên Android thấp hơn (yêu cầu kernel 4.19 còn được chấp nhận tới Android 15) | Không còn là HyperOS 4/Android 17 |
| D. Dừng | Kết luận Android 17 không khả thi trên kernel gốc của munch | — |

Mọi hướng A/B đều động tới `boot`/bảo mật thiết bị và cần đồng ý riêng trước khi thử trên máy.
