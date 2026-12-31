# Mốc 4 — Global rebase (kế hoạch, 2026-12-06)

Trạng thái: **KẾ HOẠCH, chưa dựng image, chưa đụng điện thoại.** Không nhầm với các mốc "M4 SELinux/fsck" nội bộ cũ.

## Mục tiêu

ROM ổn định cho `munch` từ nền **Global HyperOS 4 hoàn chỉnh** của Xiaomi 17 (`pudding`). Framework, app, GMS và ngôn ngữ đều đồng bộ sẵn từ Xiaomi, không ghép app CN/Global. Chỉ giữ một lớp thích nghi munch, càng mỏng càng tốt. Bộ M2.8 hiện tại vẫn là bản quay lui.

## Nguồn

- **Global OS4.0.3.0.XPCMIXM** có sẵn trên máy:
  - `downloads/third-party/pudding_global-ota_full-OS4.0.3.0.XPCMIXM-user-17.0-fd90ee41a7.zip`, MD5 khớp.
  - Phân vùng đã trích tại `work/pudding-global/partitions/`.
- **OS4.0.4.0.XPCMIXM** được báo là bản mới hơn (khoảng 1/12/2026). Chưa tải: khoảng 8,5 GB, cần chủ dự án đồng ý.

## Bằng chứng so sánh CN với Global

Số liệu từ `logs/compat-lab/m4/cn-vs-global-v1.json`, tạo bởi `tools/compat-lab/m4/compare-cn-global-v1.py`, chỉ đọc.

| Hạng mục | Kết quả | Hệ quả |
|---|---|---|
| Nền AOSP | Cùng `CP2A.260605.016`. Global build 9/11, CN build 26/10 | Cùng thế hệ framework |
| VINTF | `compatibility_matrix.device.xml`, `system/etc/vintf/manifest.xml` và `system_ext/etc/vintf/manifest.xml` **giống hệt** | patchset-v3-vintf dùng lại nguyên |
| SELinux system | `plat_sepolicy.cil`, `plat_file_contexts`, `plat_property_contexts` và danh sách mapping **giống hệt** | patchset-v4-selinux phần system dùng lại |
| SELinux system_ext / product | `system_ext_sepolicy.cil` và `product_sepolicy.cil` **khác** | Phải chạy lại secilc với policy vendor munch |
| VNDK | Cả hai bản chỉ có `com.android.vndk.v34`. v30 là do dự án thêm từ KiProject | APEX VNDK30 có bản sửa unwinder (`vndk30-uw-v1`) dùng lại nguyên |
| `libmiui_runtime.so`, `init`, `libc++.so` | Giống hệt | Cơ chế overlay MiuiFrameworkResOverlay vẫn y như cũ |
| Settings | Mẫu `const v1, 0x010e0162` có đúng 1 lần trong `classes4.dex` ở cả hai bản | Bản vá độ sáng làm lại được; script cần bỏ ràng buộc SHA nguồn |
| **32-bit** | **Global chỉ có 64-bit.** `ro.system.product.cpu.abilist32` rỗng, không có `/system/lib` (thiếu 815 file), không có `/system/bin/linker`, `bootstrap/linker`, `app_process32`, `boringssl_self_test32`. CN vẫn có đủ | **Trở ngại số 1**, xem dưới |
| Mainline | Global dùng `com.google.android.*` (compressed). CN dùng `com.android.*`. `com.android.runtime.apex` cũng khác | Có thể runtime APEX bản Global chỉ có 64-bit; cần kiểm |
| Kích thước | system 0,75 GB, system_ext 0,73 GB, product 3,94 GB, **mi_ext 1,22 GB** (CN chỉ 0,17 GB, vì Global đặt Dialer/Contacts/Google app ở mi_ext) | Phải tính lại ngân sách super (nhóm khoảng 9,12 GB) |

### Trở ngại 32-bit (đã đo trên vendor KiProject)

Kết quả trong `logs/compat-lab/m4/vendor-elf32-kiproject-v1.json`:
- 9 file thực thi ELF32 và 908 thư viện `.so` 32-bit.
- 9 dịch vụ init chạy file 32-bit:
  - `vendor.audio-hal`: **audio**
  - `vendor-qti-media-c2-hal-1-0`, `vendor.media.omx`: **codec phần cứng video/âm thanh**
  - `boringssl_self_test32_vendor`: lỗi thì **có thể khởi động lại liên tục**
  - `vendor.cas-hal-1-2`, `wifidisplayhalservice`, `vendor.vsimservice`, `vendor.antdtx`

Nếu đặt nguyên system Global thì các dịch vụ trên không có linker 32-bit, nên không chạy được. Kết quả dự kiến: không có tiếng, không có codec phần cứng, và rất có thể bootloop. APEX VNDK30 đã có cả `lib/` lẫn `lib64/`, nên chỉ thiếu phần 32-bit của system.

**Hướng xử lý:** ghép "lớp 32-bit" lấy từ system CN, vốn cùng nền `CP2A.260605.016`:
- `/system/lib/**` (815 file)
- `system/bin/linker`, `linker_asan`, `bootstrap/linker*`, `boringssl_self_test32`
- `com.android.runtime.apex` bản CN, nếu bản Global không có bionic 32-bit
- `llndk.libraries.txt` / `sanitizer.libraries.txt` / `linker.config.pb`, nếu phần 32-bit cần đến

Không cần zygote 32 hay `app_process32`, vì app 32-bit thì Xiaomi 17 Global vốn cũng không chạy.

## Lớp thích nghi munch cần mang sang

| # | Thành phần | Nguồn hiện có | Trên Global |
|---|---|---|---|
| 1 | VINTF FCM + vendor-ndk 30 | `work/compat-lab/patchset-v3-vintf` | Dùng lại nguyên (file donor giống hệt) |
| 2 | SELinux mapping 30.0 (system / system_ext / product) | `patchset-v4-selinux` | system dùng lại. system_ext/product kiểm lại bằng secilc |
| 3 | APEX VNDK30 + shim unwinder (`libuw.so`, libc++ đã vá) | `work/compat-lab/vndk30-uw-v1` (APEX 108029fc…1865) | Dùng lại nguyên |
| 4 | Lớp 32-bit | Lấy từ system CN | **Mới**, cổng P0 |
| 5 | Bỏ `com.qualcomm.location` (crash `gnssService is null`) | system_ext v2 | Áp lại (có ở cả hai bản) |
| 6 | Settings: GAMMA_SPACE_MAX = 16383 | `patch-settings-gamma-v1.py` | Tổng quát hóa script, vá Settings bản Global |
| 7 | Định danh munch: `ro.product.product.device=munch`, `munch_global` trong mi_ext | product v3c, mi_ext v3 | Áp lại |
| 8 | `etc/device_features/munch.xml` (+ `support_aod_fullscreen`) và bỏ `overlay/DevicesOverlay.apk` của pudding | product v3c/v3e/v17 | Áp lại |
| 9 | Overlay thiết bị v1–v4, v7: góc bo, island, tai thỏ, `_hyper`=4095, logo Settings | `overlays-munch-v*` | Áp lại. Kiểm tên/ID tài nguyên trên app Global |
| 10 | `MiuiFrameworkResOverlay.apk` = donor + 22 giá trị munch (backlightBit 12…) | overlays-munch-v5 | **Ghép lại** từ bản donor Global (file khác bản CN) |
| 11 | NFC `XMNfcNci` thay `Nfc_st` | product v3c | Áp lại |
| 12 | Camera KiProject 6.7 thay camera pudding | product v3h | Áp lại. Phải thử lại vì HAL đảo ID |
| 13 | Bootanimation "Xiaomi HyperixOS" | product v15 | Tùy chọn |
| 14 | MiSans thay Roboto-Regular | system v2 | Tùy chọn (mảng font đã đóng) |
| 15 | Allowlist privapp cho mọi priv-app thêm/thay | `privapp-allowlist-check.py` | Chạy lại |

**Không còn cần trên Global:**
- 95 overlay L10nVi (cần xác minh Global có sẵn vi-VN)
- Overlay PermissionController (v6)
- 226 thư mục `cust`
- Đổi Provision/SetupWizard
- Đổi Gboard/Chrome/GMS
- Các bộ thay 27+15 app Global
- Gỡ bloat CN
- Script rc tier3 và cờ `google.csp`

**Bỏ:** `init.munch.cpufreq.rc`.

## Các giai đoạn

Mỗi bước đều có checkpoint.

- **P0 — Cổng 32-bit (chỉ PC).**
  - Dựng lớp 32-bit từ CN.
  - Kiểm bao đóng phụ thuộc ELF (NEEDED, symbol versions) cho cả 9 dịch vụ 32-bit cùng thư viện vendor của chúng. Dò theo thứ tự vendor → VNDK30 `lib/` → system/lib đã ghép → bionic trong runtime APEX.
  - Kiểm runtime APEX Global có `lib/` 32-bit hay không.
  - **Đạt** thì làm tiếp. **Không đạt** thì dừng M4 và báo lại chủ dự án (giữ M2.x).
- **P1 — system v1-gl.**
  - Global system + patchset-v3/v4 + lớp 32-bit, tùy chọn thêm font.
  - Cổng: checkvintf (`hyperos4-checkvintf-build`), secilc trên policy gộp với vendor munch, fsck EROFS, so manifest.
- **P2 — system_ext v1-gl.**
  - Global + APEX VNDK30-uw + mapping 30.0 + bỏ `com.qualcomm.location` + Settings đã vá.
  - Cổng: secilc, kiểm APEX, đọc lại dex đã vá.
- **P3 — product v1-gl.**
  - Global + mục 7–13.
  - Cổng: allowlist privapp, mỗi package chỉ có một bản, không còn đường dẫn tới thư mục đã gỡ.
- **P4 — mi_ext v1-gl.**
  - Global + định danh munch.
  - Tạo zip TWRP (fastbootd của TWRP không ghi được `mi_ext_a`).
- **P5 — Ngân sách super và bộ flash.**
  - Tổng các phân vùng logic, so với nhóm khoảng 9,12 GB. mi_ext Global lớn hơn khoảng 1 GB, có thể phải resize phân vùng.
  - Viết quy trình flash và quay lui.
- **P6 — Flash (chỉ khi chủ dự án đồng ý cụ thể).**
  - Bắt buộc **wipe data**, vì app và chữ ký đổi từ CN sang Global.
  - Quay lui: bộ M2.8 (system v2 / system_ext v8 / product v18 / mi_ext v4 zip) + backup P0 của mốc 3.
- **P7 — Kiểm thử.**
  - Khởi động, tiếng (loa, tai nghe, cuộc gọi), video và codec, camera theo danh sách cũ, độ sáng, NFC, IR, Bluetooth, GPS, SIM/VoLTE.
  - Kiểm `logcat -b crash` và `dmesg` tìm dịch vụ 32-bit lỗi.

## Rủi ro

- Lớp 32-bit lấy từ CN chạy trên system Global có thể vênh (khác bản build 2 tuần, hoặc khác cách module Google xử lý bionic). P0 kiểm được phần tĩnh; phần còn lại chỉ biết khi chạy trên máy.
- Nếu runtime APEX của Global (bản Google) chỉ có 64-bit mà vẫn được ưu tiên, việc thay bằng APEX CN phải giữ đúng tên và khóa module.
- Camera 6.7 có thể khác hành vi trên framework Global.
- Play Integrity, Wallet và app ngân hàng không được đảm bảo (bootloader mở khóa).

## Cần chủ dự án quyết định

1. Dùng bản 4.0.3.0 có sẵn, hay tải bản 4.0.4.0 (khoảng 8,5 GB)?
2. Gỡ bloat Global (Facebook/Netflix/Agoda/Zalo/WPS/YT Music/Spotify…), theo danh sách đề xuất làm ở P3?
3. Chấp nhận wipe data khi flash M4?
4. Giữ MiSans thay Roboto và bootanimation HyperixOS?
