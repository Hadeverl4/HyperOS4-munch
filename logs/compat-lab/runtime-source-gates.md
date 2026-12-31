# SELinux / APEX / HIDL: kiểm tra theo nguồn AOSP android17 — 2026-11-20

**Trạng thái: BLOCKED về mặt phát hành. Mọi kết quả dưới đây là phân tích trên PC (mã nguồn AOSP đã ghim + biên dịch policy ngoại tuyến). Không có bằng chứng lúc chạy trên máy; không có ROM flash được; không thao tác lên điện thoại.**

Nguồn AOSP dùng làm bằng chứng: `work/compat-lab/aosp-a17-evidence/` (commit + SHA256 từng file: `logs/compat-lab/aosp-a17-evidence.tsv`).

## 1. SELinux

| Câu hỏi | Kết quả | Bằng chứng |
|---|---|---|
| AOSP Android 17 có mapping 30.0 chính thức không? | **Không.** `system/sepolicy` chỉ còn `private/compat` và `prebuilts/api` cho 31.0–34.0, 202404–202604 | liệt kê cây tại commit `e066568e98d8…` |
| `init` chọn mapping thế nào? | Theo `/vendor/etc/selinux/plat_sepolicy_vers.txt` (munch: `30.0`); thiếu `/system/etc/selinux/mapping/30.0.cil` thì không biên dịch được policy | `init/selinux.cpp` |
| `init` có kiểm neverallow lúc khởi động không? | **Không.** Lệnh: `secilc … -m -M true -G -N -v -c 30 …` (`-N` tắt kiểm neverallow; `SEPOLICY_VERSION=30`) | `init/selinux.cpp`, `init/Android.bp` |
| Policy precompiled trong `odm` của munch có được dùng không? | Không với system donor: hash `plat_sepolicy_and_mapping.sha256` khác nên `init` biên dịch lại | `init/selinux.cpp` (`FindPrecompiledSplitPolicy`) |

Chạy lại đúng lệnh của `init` bằng `secilc` dựng từ nguồn AOSP android17 (`external/selinux` `a8c5e74f85f8…`, libsepol 3.7, SHA256 `30cfd9950ad0…22be50d9`; script `tools/compat-lab/secilc-a17/`):

| Đầu vào | Biên dịch kiểu `init` | Chẩn đoán neverallow (init KHÔNG chạy) | Log |
|---|---|---|---|
| ROM gốc munch | exit 0 | 203 | `secilc-a17/init-stock-munch.txt` |
| Lai, không có mapping 30.0 (donor nguyên bản) | **exit 255** (`Could not open file: 30.0.cil`) | — | `init-hybrid-no-mapping.txt` |
| Lai + mapping gốc Android 14 của munch | exit 0 | 314 | `init-hybrid-stock-mappings.txt` |
| Lai + `patchset-v2` (mapping KiProject) | exit 0 | 316 | `init-hybrid-patchset-v2.txt` |
| Lai + `patchset-v4-selinux` | exit 0 | 316 | `init-hybrid-patchset-v4.txt` |

Ghi chú: ROM gốc (đã phát hành) cũng ra 203 mục chẩn đoán với cùng công cụ, nên các con số này không phải phán quyết tuân thủ.

### Kiểu bị tách sau Android 14 (`mapping-split-check.json`)

Mapping chính thức `34.0.cil` của donor cho biết kiểu nền tảng nào được tách ra từ kiểu Android 14 (19 cặp, 12 kiểu gốc). Nếu mapping 30.0 không đưa các kiểu mới vào thuộc tính `_30_0` tương ứng, quy tắc của vendor viết cho kiểu cũ sẽ không còn áp dụng cho chúng.

- Mapping gốc munch: thiếu 16 cặp.
- Mapping KiProject (`patchset-v2`): thiếu 8 cặp — `sysfs` ← `sysfs_block`, `sysfs_powercap`, `sysfs_thunderbolt`, `sysfs_typec`, `sysfs_usb_pd`, `sysfs_usbcore`; `proc` ← `proc_firmware_config`; `untrusted_app` ← `untrusted_app_34`.
- **`work/compat-lab/patchset-v4-selinux/`** (KHÔNG flash được): mapping KiProject + 3 câu `typeattributeset` bổ sung 8 cặp trên; thiếu 0. Tái lập: `python -I tools/compat-lab/stage-patchset-selinux-v4.py --verify`.

Chưa biết: quyền bị từ chối lúc chạy; mapping `system_ext`/`product` có phủ đủ kiểu riêng của donor không; phiên bản nhãn genfs mặc định (vendor munch không có file phiên bản genfs; donor chỉ có `plat_sepolicy_genfs_202504/202604/202704.cil`; chưa tìm được nguồn `libgenfslabelsversion`).

## 2. APEX VNDK30

- `apexd` android17 đưa `com.android.vndk.v<ro.vndk.version>` vào danh sách kích hoạt sớm; vendor munch có `ro.vndk.version=30` (`default.prop`).
- Khi khởi động, APEX cài sẵn được kiểm bằng **khóa đi kèm chính nó** (`CheckBundledPublicKeyMatchesPreinstalled`, `VerifyApexVerity(GetBundledPublicKey())`). APEX VNDK30 gốc của munch đã qua kiểm AVB với khóa đó ở các checkpoint trước.
- `VerifyVndkVersion` chỉ áp cho APEX có trường `vndkVersion` trong manifest (APEX vendor/product dùng VNDK), không phải bản thân APEX VNDK.
- Chưa chạy `apexd`; linkerconfig, namespace và ABI thư viện chưa thử.

## 3. Dịch vụ HIDL phía framework

- **`android.frameworks.schedulerservice@1.0`**: AOSP android17 không còn dịch vụ này (không có `frameworks/native/services/schedulerservice`; `startHidlServices` chỉ cấu hình thread pool). Trong vendor munch đã giải nén (3.631 file), file duy nhất nhắc tới nó là `etc/vintf/compatibility_matrix.xml` — không có file thực thi/thư viện nào dùng (`logs/compat-lab/runtime/munch-vendor-schedulerservice-refs.txt`). Rủi ro thấp, chưa thử lúc chạy.
- **`hwservicemanager`**: donor có file thực thi (`system_ext/bin/hwservicemanager`, 120.400 byte), file rc giống AOSP và `init.rc` có `start hwservicemanager`. Nó chỉ tự tắt khi VINTF không khai báo `android.hidl.manager`; manifest `system_ext` của donor có khai báo. Thuộc tính `hwservicemanager.always_sets_disabled=true` không có nghĩa là bị tắt.
- Sáu gói HIDL framework còn lại mà matrix của vendor munch nêu (`sensorservice`, `hidl.allocator`, `hidl.manager`, `hidl.memory`, `hidl.token`, `system.wifi.keystore`) đều có khai báo trong manifest framework của donor.

## 4. Kiểm kê bổ sung

- `vendor_a`, `product_a` của munch và `mi_ext` của donor không có thư mục `/apex`; `etc/vintf` của vendor munch không có manifest theo SKU.
- `product.img` của donor có một APEX chưa từng kiểm kê: `com.google.android.gmssystem.prodvic.apex` (SHA256 `fdf44ee6…1873fd`), payload EROFS, không có `etc/vintf`.

## 5. Bộ patchset hiện có (tất cả KHÔNG flash được, chưa tích hợp vào image)

| Thư mục | Nội dung |
|---|---|
| `patchset-v3-vintf` | 3 file VINTF; `checkvintf` thật: COMPATIBLE (kể cả với `/apex` tổng hợp 41 module) |
| `patchset-v4-selinux` | 5 file mapping 30.0; biên dịch kiểu `init`: exit 0 |
| `patchset-v2` | chỉ còn cần file `system_ext/apex/com.android.vndk.v30.apex` (các mapping đã được v4 thay thế) |
