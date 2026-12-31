# Mốc M16 — quét tĩnh linker namespace cho TOÀN BỘ ELF trong vendor/odm gốc của munch

Ngày 2026-11-24 (Asia/Ho_Chi_Minh). **Phân tích tĩnh ở mức nguồn: ĐẠT. Chạy thật trên Android 17: CHƯA kiểm chứng. ROM KHÔNG flash được. Không ELF nào được chạy hay nạp; không sửa image nguồn; không thao tác lên điện thoại.**

## 1. Phạm vi và phương pháp

- Mở rộng M15 từ 11 ELF lên **mọi ELF động** (ARM/AArch64, `ET_EXEC`/`ET_DYN`, có bảng động) trong cây `vendor_a.img` gốc (SHA256 `8c2e52e2…a26f10d2`) và `odm` gốc: **2.090 ELF** (240 file thực thi, 1.850 thư viện chia sẻ). `odm` gốc không có ELF động nào.
- Cùng bộ quy tắc chép từ nguồn AOSP android17 `linkerconfig` đã ghim như M15 (`default` của vendor → `vndk` → `system`), bổ sung cho namespace `system`: `/system/${LIB}`, `/system_ext/${LIB}`, bionic trong APEX runtime; thư viện mà `linker.config.pb` của donor khai là lấy từ APEX (`requireLibs`) được chấp nhận theo tên.
- Với mỗi ELF: lấy bao đóng `DT_NEEDED`, rồi kiểm mọi ký hiệu động chưa định nghĩa (không tính weak) có được ít nhất một thư viện trong bao đóng xuất ra.
- Script: `tools/compat-lab/m16-vendor-sweep.py` (container `hyperos4-kbuild:local`, không mạng; dữ liệu trong volume `hyperos4-m15`). Kết quả: `logs/compat-lab/kernel/m16-vendor-static-linker-sweep-v1.json` (SHA256 `4fc38056…b16952ee`).

## 2. Kết quả chính

| Chỉ số | Bộ lai (có APEX VNDK30) | Đối chứng âm (ẩn VNDK30) |
|---|---:|---:|
| ELF được quét | 2.090 | 2.090 |
| ELF có thư viện không tìm thấy | **0** | 2.053 |
| File thực thi có ký hiệu không ai xuất | **0** / 240 | 190 |
| Thư viện chia sẻ có ký hiệu không ai xuất | **0** / 1.850 | 1.451 |
| ELF sạch hoàn toàn | **2.090** | 37 |
| Tham chiếu ký hiệu chưa định nghĩa đã kiểm | 209.520 (trên 2.080 ELF) | như trên |
| Tên thư viện bị thiếu | 0 | 189 |

Ý nghĩa: ở mức khai báo tĩnh, toàn bộ vendor gốc của munch chỉ dựa vào `system` qua LLNDK và APEX VNDK30 — đúng thiết kế Treble — và bộ lai (vendor munch + VNDK30 munch + system/system_ext/runtime của donor Android 17) đáp ứng đủ mọi phụ thuộc đó. Đối chứng âm cho thấy phương pháp bắt được lỗi và APEX VNDK30 là điều kiện bắt buộc cho gần như toàn bộ vendor.

Hai thư viện được chấp nhận theo tên (không kiểm file vì nằm trong APEX của donor, và chỉ được thư viện `system` của donor yêu cầu, không phải vendor trực tiếp): `libcom.android.tethering.connectivity_native.so` (qua `libandroid_net.so`, 36 ELF gốc liên quan) và `libandroidicu.so` (qua `libmedia.so`, 4 ELF).

Lần chạy đầu của công cụ báo 40 ELF "thiếu thư viện"; đó là thiếu sót của mô hình namespace `system` (chưa tính `/system_ext/${LIB}` và thư viện từ APEX), không phải lỗi của bộ lai. Sau khi sửa mô hình, con số là 0.

## 3. LLNDK: ABI gốc Android 14 → donor Android 17

- Mọi thư viện trong `llndk.libraries.30.txt` đều có file trong donor (cả 32 và 64 bit).
- Bốn thư viện LLNDK có ký hiệu bị bỏ ở donor (mỗi kiến trúc): `libEGL.so` (6), `libmediandk.so` (8), `libnativewindow.so` (1), `libclang_rt.asan-*` (2). **Không ELF nào của vendor nhập các ký hiệu bị bỏ đó** (0 file bị ảnh hưởng).
- Chưa so được bionic (`libc`/`libm`/`libdl`) vì chưa trích bionic của ROM gốc; tuy vậy mọi ký hiệu vendor cần từ bionic đều được bionic của donor xuất (nằm trong kết quả 0 ký hiệu thiếu).

## 4. Ứng viên `dlopen` (chẩn đoán theo chuỗi `*.so` trong ELF)

1.223 tên thư viện được nhắc tới trong các ELF vendor:

| Nơi có | Số tên |
|---|---:|
| Trong chính vendor | 891 |
| Trong APEX VNDK30 | 187 |
| LLNDK | 12 |
| Chỉ có ở `system` donor, không phải LLNDK | 2 (`libandroid.so`, `libdmabufheap.so` — ROM gốc cũng vậy) |
| Có ở `system` gốc nhưng mất ở donor | **0** |
| Không có ở đâu | 131 |

131 tên "không có ở đâu" cũng không có trong `system` của ROM gốc, nên không phải thoái lui do đổi sang donor: phần lớn là thư viện chạy trên DSP (`*_skel.so`), driver GPU của hãng khác (`libGLES_mali.so`, `libPVROCL.so`), và plugin tùy chọn (`libcodec2_soft_*`, `libOmxMux.so`). Danh sách đầy đủ trong JSON (`dlopenNowhereTop`). Đây là suy đoán theo chuỗi, không phải danh sách `dlopen` thật.

## 5. Giới hạn — vì sao vẫn NO-GO phần cứng

- Trùng tên ký hiệu không chứng minh tương thích ABI C++ (bố cục lớp, vtable, ngữ nghĩa hàm); phiên bản ký hiệu bị bỏ qua.
- Quy tắc là bản chép tay từ AOSP; chưa chạy `linkerconfig` của donor (Xiaomi có thể đã sửa).
- Thư viện nạp bằng `dlopen` chỉ được ước lượng qua chuỗi.
- Hành vi của LLNDK/bionic Android 17 với mã vendor đời Android 11 (thuộc tính hệ thống, binder, HIDL qua `hwservicemanager`) chưa thử.
- Liên kết được không có nghĩa là HAL đăng ký được, driver kernel đáp ứng, hay SELinux cho phép.

## 6. Quyết định

`M16_FULL_VENDOR_STATIC_LINKER_SWEEP_SOURCE_ONLY_NOT_RUNTIME` — nguồn: ĐẠT (PASS_SOURCE_ONLY); chạy thật: HARDWARE_NO_GO. Rủi ro "vendor Android 11/14 không liên kết được với system Android 17" được loại ở mức tĩnh cho toàn bộ vendor. Các lỗi chặn còn lại không đổi: 44 module `.ko` cũ, sạc +50 mV/JEITA, AVB, BPF trên kernel backport, SELinux/HAL lúc chạy, khởi động thật.
