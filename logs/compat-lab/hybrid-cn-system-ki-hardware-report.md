# System CN Xiaomi 17 của dự án trên tầng phần cứng KiProject — đánh giá tĩnh trên PC (2026-11-24)

**Chỉ làm trên PC. Không ghi gì lên điện thoại. Tổ hợp này CHƯA từng khởi động trên máy nào.**

## 1. Ý tưởng

Giữ nguyên phần đã thấy chạy được trên chính máy đích (CP-0543/0544): `boot` (kernel 4.19.325 KiKernel), `dtbo`, `vendor_boot`, `vbmeta` (flags 3), `vendor`, `odm` của KiProject. Chỉ thay bốn phân vùng logic `system`, `system_ext`, `product`, `mi_ext` bằng image của dự án, dựng từ **ROM CN Xiaomi 17 `OS4.0.6.0.XPCCNXM`**. Nền hệ thống vẫn là ROM CN Xiaomi 17; system của KiProject (`OS4.0.2.0.XFRIDXM`) không được dùng.

## 2. Kết quả kiểm tra

| Kiểm tra | Kết quả | Bằng chứng |
|---|---|---|
| `checkvintf` AOSP android17, manifest/matrix (system + system_ext + product của dự án, vendor KiProject, APEX) | **COMPATIBLE, exit 0** | `logs/compat-lab/checkvintf-a17/run-cn-system-ki-vendor-nokernel.txt` |
| Như trên, thêm cấu hình kernel KiProject | INCOMPATIBLE, exit 65 — chỉ ở 5 mục cấu hình kernel FCM5: thiếu `CONFIG_DEBUG_LIST`, `CONFIG_MODVERSIONS`; `CONFIG_FHANDLE`, `CONFIG_IP6_NF_NAT`, `CONFIG_SYSVIPC` đang `y` trong khi yêu cầu `n` | `run-cn-system-ki-vendor.txt` |
| Đối chứng: toàn bộ cây KiProject + kernel KiProject | cũng INCOMPATIBLE, nhưng ROM đó khởi động được trên máy → mục cấu hình kernel không bị kiểm lúc khởi động | `run-ki-system-ki-vendor-kernel.txt` |
| Biên dịch policy đúng lệnh của `init` (`secilc -m -M true -G -N -v -c 30`) với `vendor_sepolicy.cil` + `plat_pub_versioned.cil` của KiProject | **exit 0**, policy 1.709.132 byte, SHA256 `0bea73c6…b0eaf5`; chế độ strict (neverallow) 316 khối chẩn đoán, bằng tổ hợp vendor gốc | `logs/compat-lab/secilc-a17/init-cn-system-ki-vendor.txt` |
| Dung lượng nhóm phân vùng động | 7.393.251.328 / 9.124.708.352 byte | `work/compat-lab/candidate-flash-v2/MANIFEST.json` |

`plat_sepolicy_and_mapping.sha256` của system dự án (`f12c5223…`) khác hash policy biên dịch sẵn của vendor KiProject (`e3c21ceb…`) → `init` sẽ tự biên dịch policy trên máy; đó chính là đường đã kiểm ở trên.

## 3. Vendor KiProject khác vendor CN gốc ở đâu

| Mục | Vendor CN gốc | Vendor KiProject |
|---|---|---|
| Nền | `V816.0.15.0.ULMCNXM`, vùng `cn` | `V816.0.8.0.ULMIDXM`, vùng `id` (50 dòng `build.prop` khác) |
| `fstab.qcom` — AVB | có `avb=`/`avb_keys` | bỏ hết cờ `avb` |
| `fstab.qcom` — mã hóa | `fileencryption`, `inlinecrypt`, `wrappedkey` | **bỏ hết** → `userdata` không mã hóa (khớp `ro.crypto.state=unsupported` đọc trên máy) |
| `plat_pub_versioned.cil` | — | giống hệt bản gốc |
| `vendor_sepolicy.cil` | — | khác 738 dòng |
| HAL trong manifest | có thêm `vendor.qti.sla.service`, `vendor.rongcard.hardware.eid`, `vendor.xiaomi.hardware.otrpagent` | không có ba HAL này (và không có rc `slad`/`eid`/`otrpagent`) |
| rc riêng | — | thêm `vibrator-bridge.rc` + manifest kèm theo |

Hệ quả cho các bản vá của dự án: phần vá nằm trong `system`/`system_ext` (FCM5 của munch, device FCM, `vendor-ndk` 30, mapping 30.0, APEX VNDK30) vẫn dùng nguyên; không cần vá gì vào vendor. Ba HAL vắng mặt là dịch vụ riêng thị trường CN (tăng tốc mạng, eID, OTRP), không thuộc nhóm bắt buộc.

## 4. Điều kiểm tra tĩnh KHÔNG trả lời được

1. System CN của dự án chưa từng chạy trên munch. System của KiProject có các chỉnh sửa framework/init chưa được liệt kê; có thể một phần trong đó là điều kiện để chạy với vendor này.
2. M17: donor `pudding` CN không có client HIDL cho hồng ngoại, IMS (VoLTE/VoWiFi), NFC NXP, Dolby → dự kiến mất các chức năng này dù khởi động được. (ROM KiProject báo NFC bật vì dùng donor khác.)
3. `product` v3 chưa quốc tế hóa: mặc định `zh-CN`, còn ứng dụng CN, chưa có Google, camera chưa xử lý. Đây là bước thử khởi động, chưa phải bản dùng được.
4. Kernel vẫn là KiKernel (KernelSU/SUSFS, mặc định ép xung/hạ áp) và dữ liệu không mã hóa — hai điểm chưa đạt mục tiêu "ổn định, sạch" của dự án.
5. 914 từ chối SELinux không chí mạng thấy trên ROM KiProject có thể khác đi với policy của dự án.

## 5. Bộ ứng viên v2

`work/compat-lab/candidate-flash-v2/` (`MANIFEST.json`, `README-THU-NGHIEM.md`). Trạng thái `EXPERIMENTAL_CANDIDATE_V2_NOT_APPROVED_NEVER_BOOTED`. So với v1: không ghi `boot`/`vbmeta`, không cần quay về vendor gốc; đường lui là ghi lại bốn phân vùng logic của KiProject (ba cái có sẵn trong `work/reference-ki/partitions/`; `mi_ext` phải đọc từ máy ra trước).
