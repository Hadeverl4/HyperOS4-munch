# Mốc M15 — lần đường thư viện theo linker namespace (tĩnh) cho 11 ELF HAL gốc của munch

Ngày 2026-11-24 (Asia/Ho_Chi_Minh). **Phân tích tĩnh ở mức nguồn: ĐẠT. Chạy thật trên Android 17: CHƯA kiểm chứng. ROM KHÔNG flash được. Không ELF nào được chạy hay nạp; không sửa image nguồn; không thao tác lên điện thoại.**

## 1. Câu hỏi M14 để lại và câu trả lời

M14 thấy dịch vụ Wi‑Fi HIDL gốc nhập trực tiếp vtable `android::wifi_system::InterfaceTool`, mà `libwifi-system-iface.so` không có trong `system`/`system_ext` của donor Android 17.

**Trả lời:** tiến trình vendor không lấy thư viện này từ `/system`. `libwifi-system-iface.so` nằm trong `vndkcore.libraries.30.txt` và có sẵn trong APEX `com.android.vndk.v30` gốc của munch (`lib64/libwifi-system-iface.so`, SHA256 `6bbe8fd0de310ca3b30624c0af9ba7d7da1bf7705a6628035b06b444a13b304a`), xuất 6 ký hiệu `InterfaceTool`, gồm vtable `_ZTVN7android11wifi_system13InterfaceToolE`. Theo quy tắc linkerconfig của Android 17, namespace `default` của vendor nối sang namespace `vndk`, và namespace này tìm trong `/apex/com.android.vndk.v<ro.vndk.version>/${LIB}`. Việc donor thiếu file ở `/system/lib64` vì vậy không phải là thiếu nơi cung cấp — với điều kiện APEX VNDK30 được kích hoạt (đã có trong `system_ext` của image thử nghiệm v1).

Lưu ý: file M14 đem so là bản trong `/system/lib64` của ROM gốc (SHA `29aa3c84…`), khác file bản VNDK mà tiến trình vendor thực sự dùng.

## 2. Phương pháp

- **Quy tắc**: chép tay từ nguồn AOSP đã ghim `platform/system/linkerconfig` @ `f6b4bd983b909a907cf7e9fae8a6365d827638b6` (android17-release): `contents/namespace/vendordefault.cc`, `contents/namespace/vndk.cc`, `contents/section/vendor.cc` (lưu trong `work/compat-lab/aosp-a17-evidence/`).
  - `default` (vendor): `/odm/${LIB}`, `/vendor/${LIB}`, `/vendor/${LIB}/hw`, `/vendor/${LIB}/egl`; nối `vndk` cho tên thuộc danh sách VNDK-SP + VNDK-core; nối `system` cho tên LLNDK.
  - `vndk`: `/odm|/vendor/${LIB}/vndk-sp`, `/vndk`, `/apex/com.android.vndk.v30/${LIB}`; nối `system` cho LLNDK; nối ngược `default`.
  - `system`: `/system/${LIB}` và bionic trong APEX runtime.
- **Đầu vào** (đều gắn chỉ-đọc, container không mạng): 11 ELF đã ghim SHA của M13 (băm lại và so danh sách `DT_NEEDED` với M13); cây `vendor_a.img` gốc (SHA256 `8c2e52e2…a26f10d2`, 3.631 file); payload APEX VNDK30 gốc (APEX SHA256 `11f1adb9…`, 287 mục mỗi thư mục `lib`/`lib64`, 5 file danh sách); cây `system` và APEX runtime của donor.
- **Kiểm ký hiệu**: với mỗi ELF, lấy bao đóng `DT_NEEDED` theo quy tắc trên, rồi kiểm mọi ký hiệu động chưa định nghĩa (không tính weak) có được xuất bởi ít nhất một thư viện trong bao đóng (`llvm-readelf`, `llvm-nm`).
- Script: `tools/compat-lab/m15-extract.sh`, `tools/compat-lab/m15-linker-resolution.py`. Kết quả: `logs/compat-lab/kernel/m15-linker-namespace-resolution-v1.json`.

## 3. Kết quả

| ELF gốc | Lớp | NEEDED trực tiếp | Bao đóng | Thư viện không tìm thấy | Ký hiệu chưa định nghĩa | Ký hiệu không ai xuất |
|---|---|---:|---:|---:|---:|---:|
| `bin/hw/android.hardware.biometrics.fingerprint@2.1-service` | ELF64 | 12 | 17 | 0 | 82 | 0 |
| `bin/hw/android.hardware.wifi@1.0-service` | ELF64 | 18 | 24 | 0 | 324 | 0 |
| `lib64/hw/fingerprint.fpc.so` | ELF64 | 12 | 18 | 0 | 256 | 0 |
| `lib64/hw/fingerprint.goodix.so` | ELF64 | 13 | 28 | 0 | 74 | 0 |
| `lib/hw/fingerprint.fpc.so` | ELF32 | 12 | 18 | 0 | 256 | 0 |
| `lib/hw/fingerprint.goodix.so` | ELF32 | 13 | 28 | 0 | 77 | 0 |
| `lib64/libgoodixhwfingerprint.so` | ELF64 | 13 | 27 | 0 | 42 | 0 |
| `lib64/libwifi-hal.so` | ELF64 | 10 | 15 | 0 | 136 | 0 |
| `lib64/libwifi-hal-qcom.so` | ELF64 | 10 | 13 | 0 | 123 | 0 |
| `lib64/libcld80211.so` | ELF64 | 7 | 9 | 0 | 41 | 0 |
| `lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so` | ELF64 | 8 | 14 | 0 | 145 | 0 |

34 tên `DT_NEEDED` trực tiếp duy nhất (trùng số của M13) chia theo nơi cung cấp:

- **17 từ APEX VNDK30**: `android.hardware.biometrics.fingerprint@2.1.so`, `android.hardware.wifi@1.0`…`@1.4.so`, `libbase.so`, `libbinder.so`, `libc++.so`, `libcutils.so`, `libhardware.so`, `libhidlbase.so`, `libion.so`, `libnetutils.so`, `libnl.so`, `libutils.so`, `libwifi-system-iface.so`.
- **12 từ chính vendor**: `libQSEEComAPI.so`, `libcld80211.so`, `libgf_ca.so`, `libgf_hal.so`, `libgoodixhwfingerprint.so`, `libhidltransport.so`, `libhwbinder.so`, `libwifi-hal-ctrl.so`, `libwifi-hal.so`, `libwpa_client.so`, `vendor.xiaomi.hardware.fingerprintextension@1.0.so`, `vendor.xiaomi.hardware.fx.tunnel@1.0.so`.
- **2 LLNDK từ `system` của donor**: `liblog.so`, `libvndksupport.so`.
- **3 từ APEX runtime của donor**: `libc.so`, `libm.so`, `libdl.so`.

**Đối chứng âm** (`…-control-no-vndk30-v1.json`): giả lập không có APEX VNDK30 (như donor nguyên bản) → 17 thư viện không tìm thấy và mỗi ELF có 25–291 ký hiệu không ai xuất. Tức phương pháp bắt được lỗi, và APEX VNDK30 là điều kiện bắt buộc.

### LLNDK

Mọi tên trong `llndk.libraries.30.txt` của VNDK30 đều còn trong `llndk.libraries.txt` của donor Android 17 (không LLNDK nào bị bỏ). Donor có thêm 8 tên mới (`libapexsupport.so`, `libvendorsupport.so`, `libcamera_metadata.so`…).

### `linker.config.pb` (giải mã theo `build/soong` `linkerconfig/proto/linker_config.proto` đã ghim)

| | `provideLibs` | `requireLibs` | SHA256 |
|---|---:|---:|---|
| Gốc Android 14 | 42 | 23 | `84d4528c…c56455e7` |
| Donor Android 17 | 41 | 23 | `0cb3b9fe…67c6b35` |

Chỉ gốc cung cấp: `libOpenMAXAL.so`, `libOpenSLES.so`, `libamidi.so`, `libcamera2ndk.so`, `libstdc++.so`. Chỉ donor cung cấp: `libapexsupport.so`, `libcamera_metadata.so`, `libnpumanager.so`, `libvendorsupport.so`. Không tên nào trong 34 `DT_NEEDED` của 11 ELF nằm ở phần khác biệt này. Đây là cấu hình của phân vùng `system` (thư viện system cung cấp/yêu cầu qua APEX), không quyết định việc tiến trình vendor tìm VNDK.

## 4. Giới hạn — vì sao vẫn NO-GO phần cứng

- Chỉ lần theo `DT_NEEDED`. Các lần nạp bằng `dlopen` (HAL passthrough, `android.hardware.*-impl`, thư viện chọn theo cấu hình) không được xét.
- Quy tắc là bản chép tay từ AOSP; Xiaomi có thể đã sửa `linkerconfig` trong donor. Chưa chạy file thực thi `linkerconfig` của donor.
- Trùng tên ký hiệu không chứng minh tương thích ABI C++ (bố cục lớp, vtable), và phiên bản ký hiệu bị bỏ qua.
- `liblog.so`, `libvndksupport.so`, bionic là bản Android 17 phục vụ mã vendor đời Android 11: tương thích theo cam kết LLNDK, nhưng chưa thử.
- Chỉ xét 11 ELF vân tay/Wi‑Fi của M13, chưa phải toàn bộ vendor (3.631 file).
- Đăng ký HIDL thật, SELinux lúc chạy, firmware và driver vẫn chưa kiểm chứng.

## 5. Quyết định

`M15_STATIC_LINKER_NAMESPACE_RESOLUTION_SOURCE_ONLY_NOT_RUNTIME` — nguồn: ĐẠT (PASS_SOURCE_ONLY); chạy thật: HARDWARE_NO_GO. Khoảng trống `libwifi-system-iface` của M14 được giải thích ở mức nguồn. Các lỗi chặn khác (44 module `.ko` cũ, sạc +50 mV/JEITA, AVB, BPF trên kernel backport, khởi động thật) không đổi.
