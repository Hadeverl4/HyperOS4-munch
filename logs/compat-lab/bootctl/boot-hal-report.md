# Boot HAL AIDL cho munch (munch-bootctl), 2026-12-08

Chủ máy chọn "Boot HAL trước" rồi "Đóng HAL vào vendor". CP-0784..0799.

## 1. Vấn đề

- Android 17 chỉ nhận boot HAL AIDL `android.hardware.boot.IBootControl/default`; HIDL 1.1 trở xuống bị bỏ.
  - vold ghi: `IBootControl HIDL versions 1.1 and earlier are no longer supported` → `not marking slot as successful`.
- Cả vendor KiProject (M4) lẫn vendor gốc munch (M3Base) chỉ có HIDL `android.hardware.boot@1.1`.
  - Hệ quả: slot a không bao giờ được đánh dấu thành công, mỗi lần khởi động từ flash tốn 1 lượt của ABL.
  - Hết lượt: ABL bỏ slot a, máy dừng ở fastboot.

## 2. Thiết kế

- `tools/compat-lab/bootctl/munch_bootctl.cpp`: server libbinder_ndk viết tay cho giao diện V1 đã đóng băng (11 hàm, hash `2400346954240a5de495a1debc81429dd012d7b7`).
- Mọi lệnh chuyển cho `/vendor/lib64/libboot_control_qti.so` của chính vendor.
  - Cùng hàm và cùng quy ước trả về như `android.hardware.boot@1.0-impl-1.1-qti.so` (đã disassemble), nên ABL thấy đúng các bit GPT như HAL gốc ghi.
- Chốt an toàn của bản port:
  - không cho chuyển sang slot khác;
  - không đánh dấu slot đang chạy là unbootable.
- Luôn đăng ký dịch vụ kể cả khi thư viện QTI lỗi. Lý do: HAL đã khai báo VINTF thì client chờ `waitForService`, nên thiếu dịch vụ là treo boot.
- SELinux không cần sửa:
  - A17 plat cho `hal_bootctl_server` add/find `hal_bootctl_service` và gọi servicemanager.
  - vendor 30.0 cho `hal_bootctl_default` ghi GPT/misc.
  - Nhãn `hal_bootctl_default_exec` chép từ `bin/hw/android.hardware.boot@1.1-service`, và thêm 1 dòng vào `vendor_file_contexts`.
- CLI `status` / `mark-successful` chạy được trong TWRP.
  - Với kernel Ki phải gọi qua `twrp cmd`, vì `baseband_guard` chặn ghi GPT từ tiến trình xuất phát từ `u:r:su/magisk/ksu`.
  - HAL do init khởi động không bị chặn.

## 3. Kết quả đến giờ

| Bước | Kết quả | CP |
|---|---|---|
| v1 dựng bằng NDK r28 (NEEDED chỉ liblog/libdl/libm/libc) | ĐẠT | 0785 |
| TWRP adb shell: `status` | ĐẠT, khớp fastboot | 0787 |
| TWRP adb shell: `mark-successful` | bị `baseband_guard` chặn (EPERM), GPT không đổi | 0787 |
| TWRP `twrp cmd`: `mark-successful` | rc 0; ABL `slot-successful:a yes`; lần boot Android sau giữ retry 5 | 0788 |
| v2 (chỉ báo 2 slot, rc có `interface aidl`) | dựng ĐẠT, chưa chạy trên máy | 0790 |
| checkvintf A17: Ki không HAL / Ki có HAL / vendor-q3 có HAL | cả ba COMPATIBLE | 0791 |
| Ảnh vendor-ki-bootctl-v1 (vendor Ki trên máy + HAL v2): 1,113,579,520 B, sha256 `330bd97f…`; 0 khác biệt ngoài dự kiến, HAL 0755 nhãn `hal_bootctl_default_exec` | ĐẠT (PC) | 0792 |
| Ảnh vendor-q3-v2 (vendor-q3-v1 + HAL v2): 1,093,296,128 B, sha256 `011ae45d…`; inode 4059→4062, 0 khác biệt ngoài dự kiến, nhãn đúng | ĐẠT (PC) | 0795 |
| Bộ flash: đích `M4Hal` / `M4Vendor` mới; `M3Base` dùng vendor-q3-v2. Dry run M4Hal, M4Vendor, M3Base, KiM4 | ĐẠT, chưa ghi gì lên máy | 0793, 0796 |
| Flash `M4Hal` (chỉ `vendor_a`) lúc 07:03, khởi động Android lại trong khoảng 40 giây | ĐẠT | 0798 |
| Dịch vụ trong Android: tiến trình `hal_bootctl_default`, đăng ký `IBootControl/default`; vold và update_engine dùng AIDL; vold gọi `markBootSuccessful` rc 0, log "Marked slot as booted successfully"; không crash | ĐẠT | 0799 |
| Chứng minh đầu-cuối: `set_active a` (xóa cờ) → boot → ABL `slot-successful:a yes` | chưa làm (cần đồng ý) | |

## 4. Việc tiếp

- ~~Thử dịch vụ trong Android trên M4~~: ĐẠT (CP-0799, log `logs/compat-lab/bootctl/m4hal-android-test-20261208.log`). Thủ tục đã dùng:
  - `.\tools\compat-lab\m3\flash-munch-base.ps1 -Target M4Hal -Execute` chỉ ghi `vendor_a` qua fastbootd, không wipe, không đụng boot chain.
  - Quay lui: `-Target M4Vendor -Execute` (vendor Ki gốc, giống hệt máy hiện tại).
  - Vào fastbootd từ flash không tốn lượt retry vì slot a đã successful.
- SELinux: chỉ thấy `hal_bootctl_default` bị từ chối `search` thư mục `/metadata/gsi`; HAL HIDL gốc cũng bị y hệt, vô hại. Dòng log "registered" của HAL không có trong logcat vì được ghi trước khi logd sẵn sàng; `service list` vẫn cho thấy dịch vụ đã đăng ký.
- Để chứng minh Android tự đánh dấu: `fastboot set_active a` (xóa cờ, cần đồng ý), khởi động, rồi `getvar slot-successful:a` phải là yes.
