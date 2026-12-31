# Bộ ứng viên flash v1 — HyperOS 4 (Xiaomi 17, Android 17) cho Redmi K40S / POCO F4 (`munch`)

**ĐÂY LÀ BỘ THỬ NGHIỆM, CHƯA TỪNG KHỞI ĐỘNG TRÊN MÁY NÀO. QA của dự án vẫn ở trạng thái BLOCKED. Lần thử đầu có thể không lên được màn hình chính. Trợ lý KHÔNG tự chạy lệnh nào dưới đây; đây là hướng dẫn để chủ máy tự quyết định và tự thực hiện.**

> **CẬP NHẬT 2026-11-24 (CP-0539): KHÔNG ÁP DỤNG NGUYÊN TRẠNG CHO MÁY HIỆN TẠI.** Đọc trực tiếp từ máy cho thấy máy đang cài ROM KiProject (boot, dtbo, vendor_boot, vbmeta, system, system_ext, vendor, product trùng SHA256 với bản tham chiếu), không phải ROM gốc. Quy trình dưới đây giả định `dtbo`/`vendor_boot`/`vendor`/`odm` trên máy là bản gốc — điều đó hiện KHÔNG đúng. Muốn thử bộ này phải ghi thêm bốn phân vùng gốc đó trước; chưa có quy trình đã rà cho việc này.

Danh sách file, kích thước và SHA256: `MANIFEST.json` (kiểm lại bằng `node tools/compat-lab/assemble-candidate-flash-v1.js --verify`, chạy từ thư mục gốc dự án).

## 1. Bộ này gồm gì

| Phân vùng | File (tính từ thư mục gốc dự án) | Ghi chú |
|---|---|---|
| `vbmeta` | `work/compat-lab/candidate-flash-v1/vbmeta-verification-disabled.img` | vbmeta rỗng, tắt xác minh |
| `vbmeta_system` | `work/compat-lab/candidate-flash-v1/vbmeta_system-verification-disabled.img` | như trên |
| `boot` | `work/compat-lab/bootlab-v1/out/boot-kernel-v2-PC-LAB-NOT-FLASH.img` | kernel 4.19.325 (LineageOS + bản vá `uname`) + ramdisk gốc |
| `system` | `work/compat-lab/test-images-v1/out/system.img` | system Android 17 của donor + patchset |
| `system_ext` | `work/compat-lab/test-images-v1/out/system_ext.img` | + APEX VNDK30 của munch |
| `mi_ext` | `work/compat-lab/test-images-v2/out/mi_ext.img` | |
| `product` | `work/compat-lab/test-images-v3/out/product.img` | mật độ 440, overlay phần cứng munch |

**Giữ nguyên trên máy, không flash:** `dtbo`, `vendor_boot`, `vendor`, `odm` (bản gốc). `dtbo` gốc được giữ có chủ ý để giữ nguyên bảng sạc của nhà sản xuất.

**Tuyệt đối không đụng tới:** modem, `xbl`, `abl`, `persist` và mọi phân vùng không nêu ở trên.

## 2. Rủi ro phải chấp nhận trước khi thử

1. **Mất toàn bộ dữ liệu trên máy** (bắt buộc xóa `userdata`).
2. **Mất Verified Boot**; ứng dụng ngân hàng, ví, Play Integrity có thể từ chối. Dự án không cam kết các ứng dụng này.
3. **Có thể không khởi động** (treo logo hoặc tự khởi động lại). Các điểm chưa kiểm chứng: chương trình BPF của Android 17 trên kernel 4.19 backport; quyền SELinux lúc chạy; HAL AIDL bắt buộc của Android 17; 44 module kernel của vendor gốc không nạp được trên kernel mới.
4. **Sạc**: driver sạc của kernel mới chưa từng chạy với cây thiết bị gốc. Trong lần thử đầu **không cắm sạc khi không trông máy**; nếu máy nóng bất thường thì rút sạc và quay về ROM gốc.
5. Dù khởi động được, dự kiến **không dùng được**: hồng ngoại, VoLTE/VoWiFi, NFC, Dolby; camera, giao diện tiếng Việt đầy đủ và Google Play chưa được xử lý trong bộ này.
6. **KHÔNG BAO GIỜ khóa lại bootloader** khi đang cài bộ này: máy có thể thành cục gạch không cứu được bằng fastboot.

## 3. Điều kiện trước khi bắt đầu

- Bootloader **đã mở khóa** (kiểm bằng lệnh ở bước 1; nếu chưa mở thì dừng — việc mở khóa là quy trình riêng của Xiaomi và cũng xóa dữ liệu).
- Đã sao lưu mọi dữ liệu cần giữ ra ngoài máy.
- Pin trên 60%.
- Trên PC có `fastboot` (Android platform-tools) và driver USB.
- Gói ROM gốc còn nguyên: `downloads/munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz` (MD5 `2f6342532f8800153457149a77bf82fe`) và các image gốc trong `work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/`.

## 4. Trình tự thử (chủ máy tự chạy, từ thư mục gốc dự án)

Đưa máy vào fastboot (tắt máy, giữ Nguồn + Giảm âm lượng), cắm USB.

**Bước 1 — chỉ đọc thông tin, chưa thay đổi gì:**

```powershell
fastboot getvar unlocked
```

```powershell
fastboot getvar current-slot
```

`unlocked: yes` mới làm tiếp.

**Bước 2 — vbmeta và boot (chế độ fastboot của bootloader):**

```powershell
fastboot flash vbmeta work/compat-lab/candidate-flash-v1/vbmeta-verification-disabled.img
```

```powershell
fastboot flash vbmeta_system work/compat-lab/candidate-flash-v1/vbmeta_system-verification-disabled.img
```

```powershell
fastboot flash boot work/compat-lab/bootlab-v1/out/boot-kernel-v2-PC-LAB-NOT-FLASH.img
```

**Bước 3 — chuyển sang fastbootd để ghi phân vùng logic:**

```powershell
fastboot reboot fastboot
```

Màn hình máy phải hiện `fastbootd`. Nếu không vào được fastbootd thì dừng và quay lui (mục 5).

```powershell
fastboot flash system work/compat-lab/test-images-v1/out/system.img
```

```powershell
fastboot flash system_ext work/compat-lab/test-images-v1/out/system_ext.img
```

```powershell
fastboot flash mi_ext work/compat-lab/test-images-v2/out/mi_ext.img
```

```powershell
fastboot flash product work/compat-lab/test-images-v3/out/product.img
```

Nếu một lệnh báo thiếu chỗ (`not enough space`), dừng lại, không thử cách khác khi chưa hiểu nguyên nhân; quay lui theo mục 5.

**Bước 4 — xóa dữ liệu (mất hết dữ liệu) và khởi động:**

```powershell
fastboot -w
```

```powershell
fastboot reboot
```

Lần khởi động đầu có thể mất vài phút. Nếu sau khoảng 10 phút vẫn chưa vào màn hình thiết lập, hoặc máy tự khởi động lại nhiều lần, coi như lần thử thất bại và quay lui.

Nếu máy lên được và nhận `adb`, thông tin hữu ích nhất để gửi lại là: `adb shell getprop ro.build.version.release`, `adb shell uname -r`, và `adb logcat -b all -d` (chỉ gửi log, đừng gửi dữ liệu cá nhân).

## 5. Quay về ROM gốc

Cách chắc nhất: dùng MiFlash với gói `.tgz` gốc ở chế độ **`flash_all`** (KHÔNG chọn `flash_all_lock`).

Hoặc thủ công trong fastboot của bootloader (giữ Nguồn + Giảm âm lượng), từ thư mục gốc dự án:

```powershell
fastboot flash boot work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img
```

```powershell
fastboot flash vbmeta work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vbmeta.img
```

```powershell
fastboot flash vbmeta_system work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vbmeta_system.img
```

```powershell
fastboot flash super work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/super.img
```

```powershell
fastboot -w
```

```powershell
fastboot reboot
```

`dtbo` và `vendor_boot` không bị bộ ứng viên thay đổi nên không cần ghi lại. Lưu ý: các lệnh ở bước 2 chỉ ghi vào khe (slot) đang hoạt động; khi quay lui cũng ghi vào đúng khe đó (mặc định của `fastboot`).

## 6. Trạng thái dự án

Các cổng tĩnh đã đạt trên PC: VINTF (`checkvintf` AOSP android17), biên dịch policy SELinux theo lệnh của `init`, cấu hình kernel, dung lượng `super`, liên kết thư viện của toàn bộ vendor (2.090 ELF). Tất cả là kiểm tra tĩnh; chưa có bất kỳ bằng chứng chạy thật nào. Chi tiết: `HANDOFF.md` và các báo cáo trong `logs/compat-lab/`.
