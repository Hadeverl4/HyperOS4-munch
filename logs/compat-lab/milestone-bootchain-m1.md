# M1: Chuỗi boot thử nghiệm trên PC — xác minh cấu trúc

Ngày: 2026-11-21 (UTC+07)
Trạng thái: **M1 PC-ONLY DONE; ROM RELEASE BLOCKED / NOT FLASHABLE.**

## Các đầu ra đã xác minh

| Hạng mục | Kết quả |
|---|---|
| HyperOS 4 CNXM | Vẫn là nền gốc Xiaomi 17 pudding Android 17, đích Redmi K40S/POCO F4 munch |
| Product v5 | EROFS fsck PASS; Gboard ký bởi Google; 2.284 inode cũ giữ nguyên, chỉ thêm 2 path; chưa boot |
| Kernel 4.19.325 v2 | Image 53.534.736 byte, SHA256 3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5; RMNET_PERF và RMNET_SHS là built-in |
| Boot nguồn | Android boot header v3; kernel 50.628.624 byte, ramdisk 18.670.984 byte; kernel 4.19.157 |
| Boot lab mới | Image chưa ký 72.216.576 byte, SHA256 eefb1bc57fdedf1a8eff17d1065ccf4157eb1ff2baf00523d18fc512a5cbe204 |
| Ramdisk nguồn | Copy nguyên byte từ stock boot: SHA256 32d413ed1eb88a8e202bc763be8e8fcbcf59d1eb4caa540b127e77d47d74817e; ramdisk vẫn là bản stock Android 14 |
| Header | Giữ boot v3, chỉ 2 byte trong trường kernel_size thay đổi; kernel v2 được trình đọc boot độc lập nhận diện bằng SHA256 chính xác |
| AVB | Salted SHA256 của boot gốc khớp descriptor OEM; boot lab thay kernel không khớp và KHÔNG có footer/chữ ký AVB; không ghi sửa vbmeta |
| 26 audio early-init | Đối chiếu 15 thư viện Kbuild: 24 module có đối tượng nguồn build-in trực tiếp; 2 qua đối tượng Kona và symbol đã liên kết; 0 thiếu ứng viên build-in theo bản đồ nguồn này |
| QA | 71 cổng, 8 điều kiện chặn phát hành; tổng thể BLOCKED |

## Dấu mốc lớn đã đạt

Trước M1 chỉ có các logical partition image và kernel Image rời. Hiện tại đã có một image Android boot v3 *dành riêng cho phòng thử nghiệm PC* với kernel thử nghiệm 4.19.325 và ramdisk stock giữ nguyên. Đầu ra đã được đọc ngược bằng công cụ boot độc lập, xác minh hash, đối chiếu header và kiểm tra ranh giới AVB.

Dù có ứng viên mã nguồn được biên dịch cho cả 26 mục âm thanh, điều này KHÔNG chứng minh ABI, firmware DSP, service HAL, lệnh modprobe gốc, chất lượng âm thanh hay kết quả khởi động. Module stock 4.19.157 không được xem là có thể nạp vào kernel 4.19.325.

Các nguồn vendor_boot, dtbo, vbmeta và vbmeta_system đã giữ nguyên, có SHA256 trong manifest. Không chạy fastboot, không unlock/relock, không flash, không bỏ SELinux/AVB.

## Đường dẫn bằng chứng

- Boot thử PC: work/compat-lab/bootlab-v1/out/boot-kernel-v2-PC-LAB-NOT-FLASH.img
- Manifest boot/ramdisk: work/compat-lab/bootlab-v1/out/boot-v2-structural-report.json
- Parser độc lập: logs/compat-lab/bootlab-independent-kernel-v2.json
- AVB độc lập: logs/compat-lab/bootlab-avb-validation-v1.json
- Độ phủ audio build-in: logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json
- Init boot trigger: logs/compat-lab/kernel/init-module-trigger-context-v1.json
- Báo cáo QA: logs/compat-lab/qa-gates.json
- Bộ dựng: tools/compat-lab/build-boot-v2-lab.js
- Bộ so sánh AVB: tools/compat-lab/verify-bootlab-avb.py
- Audio: tools/compat-lab/audit-early-audio-builtin.py

## Vì sao ROM chưa được flash

1. Boot lab không có chữ ký OEM và **không được xác thực bởi vbmeta stock** (flags AVB gốc = 0). Không tạo bất kỳ bản tắt xác minh nào.
2. Ramdisk hiện giữ nguyên từ Android 14; chưa xác minh tương thích Android 17 init, mount, vendor_boot, fstab và SELinux.
3. Các lệnh modprobe thuộc early-init vẫn yêu cầu 26 module stock 4.19.157; dù 26 đối tượng source candidate có trong kernel v2, tương đương chức năng và thời điểm đăng ký driver chưa được chứng minh.
4. Kernel/DTBO còn khoảng cách tính năng sạc step/JEITA/BQ2597x và các variant panel; không thể ghép tùy ý dữ liệu nhiệt/sạc.
5. HAL, APEX/VNDK, BPF runtime, mạng, vân tay, Google, tiếng Việt toàn diện và AVB/khôi phục vẫn cần nghiệm thu thực tế.
6. Chưa hề boot trên K40S. Không có bằng chứng ROM ổn định.

## Milestone tiếp theo M2 — chỉ kiểm tra an toàn trên PC

- Rà các lệnh early-init module âm thanh, thứ tự driver init, HAL audio, SELinux và tính tương đương với kernel 4.19.325; tránh xóa modprobe mù quáng.
- Đối chiếu stock/candidate DTBO riêng cho pin, sạc, JEITA, màn hình; không sử dụng các thông số nhiệt không xác minh.
- Phân tích ramdisk và vendor_boot gốc so với Android 17 init, mount và Verified Boot trust chain; thiết kế phương án restore trước mọi thử nghiệm trên điện thoại.
- Chỉ cân nhắc thao tác thiết bị sau khi có kế hoạch khôi phục và sự cho phép cụ thể của người dùng.

**M1 chốt ở mức nguồn/boot cấu trúc; 8 release blockers KHÔNG thay đổi.**
