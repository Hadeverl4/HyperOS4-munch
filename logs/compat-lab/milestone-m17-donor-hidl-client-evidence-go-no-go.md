# Mốc M17 — framework Android 17 của donor còn mã client cho các HAL HIDL của vendor munch không?

Ngày 2026-11-24 (Asia/Ho_Chi_Minh). **Bằng chứng tĩnh theo chuỗi: mã có được đóng gói hay không. Không chứng minh mã chạy được hay tính năng hoạt động. ROM KHÔNG flash được. Không chạy mã nào; không sửa image nguồn; không thao tác lên điện thoại.**

## 1. Phương pháp

- **Phía vendor**: 113 gói HAL HIDL khai báo trong manifest VINTF của vendor munch (`manifest.xml` + thư mục `manifest/`; mọi file đều đọc được), cùng 5 HAL AIDL (chưa phân tích).
- **Quét donor**: mỗi giao diện HIDL để lại chuỗi nhận dạng dạng `gói@X.Y::ITên` trong mọi file dex và thư viện dùng nó. `tools/compat-lab/m17-hidl-client-scan.py` quét `system`, `system_ext`, `product`, `mi_ext` và **39 payload APEX** của donor (giải nén tạm trong container): 5.692 file, 2.293 mục trong zip, 6,79 GB, 0 lỗi. Loại khỏi "client": chính thư viện/jar giao diện của gói, và các file chỉ chứa danh sách tên HAL (`libdumputils.so`, `lshal`…).
- **Bổ sung cho client native** (`tools/compat-lab/m17-native-needed-consumers.py`): mã native gọi qua thư viện giao diện nên không tự chứa chuỗi nhận dạng; với các gói chỉ thấy thư viện giao diện, tìm file ELF **khác** trong `system`/`system_ext` của donor có nhắc tên thư viện `gói@X.Y.so` (3.008 ELF; chưa quét APEX ở bước này).
- Dữ liệu: `logs/compat-lab/kernel/m17-donor-hidl-client-evidence-v2.json` (SHA256 `31dca06f…1925b08d6`), `m17-native-soname-consumers-v1.json`, tổng hợp `m17-combined-hidl-client-summary-v1.json` (SHA256 `4c2db4a5…879147da`). Bản `v1` của lần quét đầu (chưa lọc nhiễu) được giữ để truy vết; dùng `v2`.

## 2. Kết quả tổng

| Nhóm | Có client theo chuỗi nhận dạng | Có client native theo tên thư viện | Không thấy client |
|---|---:|---:|---:|
| HAL chuẩn `android.*` (36) | 28 | 5 | **3** |
| HAL riêng Qualcomm/Xiaomi/khác (77) | 29 | 11 | **37** |

### HAL chuẩn: 33/36 còn client trong donor

Còn client (kèm nơi tìm thấy tiêu biểu): Wi‑Fi `wifi@1.4`, `wifi.supplicant@1.3`, `wifi.hostapd@1.2` (`service-wifi.jar` trong APEX `com.android.wifi`); sóng di động `radio@1.2/1.5`, `radio.config@1.1` (`framework.jar`, `telephony-common.jar`); camera `camera.provider@2.4` (`cameraserver`, `services.jar`); vân tay `biometrics.fingerprint@2.1`; `gnss@1.0/1.1/2.1`; `sensors@1.0`; `audio@6.0`, `soundtrigger@2.3`; `bluetooth@1.0`, `bluetooth.audio@2.0` (APEX `com.android.bt`); `graphics.composer@2.4`, `graphics.allocator@3.0/4.0`; `health@2.1`; `keymaster@4.0`; `usb@1.2`; `thermal@1.0/2.0`; `boot@1.1`; `media.c2@1.0`, `media.omx@1.0`, `cas@1.2`; `neuralnetworks@1.3`; `nfc@1.2`, `secure_element@1.2`; `tetheroffload.*@1.0`. Client native: `atrace`, `audio.effect@6.0`, `drm@1.3`, `gatekeeper@1.0` (`gatekeeperd`), `graphics.mapper@3.0/4.0`.

**Không thấy client nào:**

| HAL | Hệ quả dự kiến |
|---|---|
| `android.hardware.ir@1.0` | **Cổng hồng ngoại của munch nhiều khả năng không dùng được** (Android 17 chỉ còn client AIDL) |
| `android.hardware.memtrack@1.0` | Thống kê bộ nhớ đồ họa theo tiến trình thiếu; ít ảnh hưởng người dùng |
| `android.hardware.dumpstate@1.1` | Phần vendor trong báo cáo lỗi thiếu; ít ảnh hưởng |

### HAL riêng: 37/77 không thấy client

Đáng chú ý về chức năng:

- **Thoại qua LTE/Wi‑Fi (IMS)**: `vendor.qti.hardware.radio.ims`, `…radio.qtiradio`, `…data.iwlan`, `…data.connection`, `…radio.lpa` — donor chỉ còn thư viện giao diện, không file nào dùng. Tầng điện thoại Qualcomm của donor nhiều khả năng đã chuyển hẳn sang AIDL → **VoLTE/VoWiFi và các mở rộng Qualcomm (kể cả eSIM LPA) có rủi ro cao không hoạt động** với vendor HIDL của munch. Gọi thoại/dữ liệu cơ bản đi qua `android.hardware.radio@1.5` vẫn còn client.
- **NFC**: client `android.hardware.nfc@1.2` tìm thấy nằm trong `Nfc_st.apk` (ứng dụng NFC cho chip ST của Xiaomi 17), còn vendor munch khai `vendor.nxp.hardware.nfc@2.0` (chip NXP) và gói này không có client → **NFC có rủi ro cao không hoạt động**.
- **Dolby**: `vendor.dolby.hardware.dms@2.0` không có client.
- **Thanh toán/xác thực kiểu Trung Quốc**: `vendor.xiaomi.hardware.mlipay`, `vendor.qti.hardware.soter`, `vendor.rongcard.hardware.eid`, `…otrpagent`, `…cacert` — không client (ít liên quan mục tiêu quốc tế).
- **Vị trí Qualcomm**: `vendor.qti.gnss@1.2–4.0` không client phía system (định vị cơ bản qua `android.hardware.gnss@2.1` vẫn còn client; các tính năng IZat mở rộng có thể mất).
- Còn lại chủ yếu là HAL nội bộ vendor (`display.allocator/mapper`, `dsp`, `vpp`, `capabilityconfigstore`, `btconfigstore`, `camera.postproc`, `factory`, `cit*`…): việc system không gọi chúng là bình thường hoặc chỉ ảnh hưởng công cụ kiểm tra nhà máy.

Các HAL riêng **còn** client trong donor gồm: `vendor.xiaomi.hardware.displayfeature`, `…fingerprintextension`, `…touchfeature`, `…micharge`, `…misys`, `…mtdservice`, `…tidaservice`, `…vsimapp`, `vendor.qti.hardware.radio.qcrilhook`, `…radio.uim*`, `…radio.am`, `vendor.qti.hardware.wifi.supplicant/hostapd`, `vendor.qti.hardware.bluetooth_audio`, `vendor.qti.hardware.perf`, `…iop`, `…qseecom`, `…display.composer`, `vendor.display.config`, `vendor.display.color`…

## 3. Giới hạn

- Có chuỗi = mã được đóng gói. Không chứng minh đường mã HIDL còn được gọi (Android 17 thường ưu tiên AIDL rồi mới lùi về HIDL), cũng không chứng minh đúng phiên bản nhỏ mà vendor phục vụ là đủ.
- Không thấy chuỗi là bằng chứng mạnh rằng không còn client, nhưng một client có thể dựng tên giao diện lúc chạy (hiếm).
- Bước bổ sung native chưa quét bên trong APEX.
- 5 HAL AIDL của vendor và mọi kỳ vọng AIDL-bắt-buộc của framework chưa được phân tích.
- Chưa có gì chạy thật; `hwservicemanager`, SELinux và kernel vẫn là điều kiện tiên quyết.

## 4. Quyết định

`M17_COMBINED_HIDL_CLIENT_EVIDENCE_SOURCE_ONLY_NOT_RUNTIME` — nguồn: ĐẠT một phần (PASS_SOURCE_ONLY cho 33/36 HAL chuẩn). **Rủi ro chức năng đã xác định ở mức tĩnh:** hồng ngoại, VoLTE/VoWiFi/IMS và mở rộng điện thoại Qualcomm, NFC (lệch chip ST/NXP), Dolby. Các lỗi chặn phần cứng trước đó không đổi (44 module `.ko` cũ, sạc +50 mV/JEITA, AVB, BPF trên kernel backport, khởi động thật).
