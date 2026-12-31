# M3 v2 — Q4: gỡ KiProject khỏi phần trên (system / system_ext / product) — chỉ PC

Ngày 2026-12-07 (UTC+07). **Toàn bộ là build và kiểm tra tĩnh trên PC. Không flash, không thao tác điện thoại.** Các ảnh v2-gl là ảnh thử nghiệm trên PC, chưa từng boot.

Checkpoint: CP-0741 … CP-0756 (xem `CHECKPOINTS.md`).

**Kết quả ngắn:**
- Mapping K9 và khối prop K10 đã thay bằng bản của dự án.
- Gate Q-K tìm ra thêm 2 file lấy từ KiProject không nằm trong bảng K. Cả hai đã sửa.
- Mọi gate kỹ thuật đều ĐẠT.
- Gate Q-K **ĐẠT** với 2 ngoại lệ có tên do chủ dự án quyết: MiuiCamera 6.7 (Q1) và app NFC `XMNfcNci.apk` (Q4, CP-0755).

## 1. Phạm vi
- **K9:** thay mapping SELinux 30.0 của KiProject trong system / system_ext / product bằng mapping tự ghép ở Q3 (`work/compat-lab/m3-q3/sel/map_{sys,ext,prod}`).
- **K10:** viết lại khối prop trong `product/etc/build.prop`. Mỗi giá trị phải là giá trị stock munch, giá trị donor, hoặc giá trị dự án tự chọn có bằng chứng.
- **K8:** giữ MiuiCamera 6.7 (ngoại lệ có tên, chủ dự án đã quyết ở Q1).
- Chạy lại gate: delta manifest, secilc, P0 32-bit (vendor gốc), runtime-libc, checkvintf, gate tĩnh, Q-K.

## 2. K10 — `product/etc/build.prop` mới

Lần truy vết cho thấy KiProject không chỉ có khối 8 dòng ở cuối file. CP-0556 còn đổi 5 giá trị sẵn có sang giá trị của KiProject: backpressure, powmillet, PrereadEnable, usap pool, otamonitor. Riêng PrereadEnable thì donor Global vốn đã là `false`.

| Khóa | M4 (KiProject) | Stock munch | Donor Global | Q4 | Lý do |
|---|---|---|---|---|---|
| `debug.sf.disable_backpressure` | 0 | 1 (product) | 1 | **1** | Stock và donor cùng giá trị |
| `ro.config.miui_otamonitor_enable` | false | không có | true | **true** | Dùng giá trị donor; dự án không có bằng chứng riêng cho `false` |
| `persist.sys.usap_pool_enabled` | false | false (product) | true | **false** | Theo stock munch |
| `persist.sys.powmillet.enable` | false | true (vendor) | true | **false** | Kernel v6 không có driver Millet (Q3) |
| `persist.sys.brightmillet.enable`, `persist.sys.millet.{handshake,cgroup1,newversion}` | (vendor bật) | true (vendor) | — | **false** (mới) | Như trên. Product nạp sau vendor nên giá trị ở product thắng |
| `persist.sys.stability.mi_ric` | false | không có | không có | **bỏ** | Chỉ KiProject có, dự án không có bằng chứng riêng |
| `dalvik.vm.{,background-,boot-,image-}dex2oat-threads` | 4/2/8/8 | không đặt | không đặt | **bỏ** | Để ART tự chọn theo số lõi, giống stock |
| `ro.surface_flinger.set_idle_timer_ms`, `set_touch_timer_ms` | 1000 | vendor đặt 1000 | không đặt | **bỏ** | Vendor gốc đã đặt cùng giá trị, product không cần lặp lại |
| `ro.surface_flinger.set_display_power_timer_ms` | 1000 | không đặt | không đặt | **bỏ** | Chỉ KiProject có |
| `persist.traced.enable` | 0 | 1 (system) | — | **0** | Phát hiện riêng của dự án: traced lặp khởi động lại mỗi 5 giây trên kernel 4.19 (CP-0587) |
| Danh tính `ro.product.product.*`, `ro.product.locale=vi-VN` | — | — | — | giữ | Quyết định của chủ dự án |
| `ro.sf.lcd_density`, `persist.miui.density_v2` = 440 | — | 440 | 520 | giữ | Theo stock munch |

- File mới: `work/compat-lab/m3-q4/product-overlay/etc/build.prop`, 16,440 B, SHA256 `a5e51e01…05e9` (bản đầu `da82968f` ghi nhầm mã CP trong dòng chú thích traced, đã sửa ở CP-0752).
- Tool: `tools/compat-lab/m3/q4-product-prop.py`; báo cáo `logs/compat-lab/m3/q4-product-prop.json`.
- So với donor còn 15 khóa khác, khóa nào cũng đã rõ nguồn: chủ dự án 6, stock munch 3, dự án 6.
- `system_ext/etc/init/init.milletmonitor.rc` của donor chỉ mount freezer cgroup v1 khi `persist.sys.millet.cgroup=true`. Không file nào đặt prop này, nên không đụng đến cgroup v2 của A17.

### 2.1 Đính chính thứ tự nạp prop (ảnh hưởng mục 4.3 của báo cáo Q3)
- Báo cáo Q3 viết: prop `ro` của vendor nạp trước product nên chỉ sửa được trong vendor. **Điều này không đúng.**
- `system/core/init/property_service.cpp` (AOSP main, `PropertyLoadBootDefaults`) gom mọi file prop vào một map. Ghi chú trong mã nói rõ: file nạp sau luôn ghi đè file nạp trước, "regardless of if they are ro. properties or not".
  - Thứ tự nạp: system → system_ext → vendor/default.prop → vendor/build.prop → odm → product.
  - File của vendor/odm được kiểm quyền theo context `vendor_init`. File của product theo context `init`.
- Kiểm trên ảnh: `system/bin/init` của system-v2-gl (SHA256 `a3a4973a…`) có chuỗi log `Overriding previous property`, tức là có nhánh ghi đè đó (`logs/compat-lab/m3/q4-init-prop-order.txt`).
- Hệ quả:
  - Product ghi đè được cả prop `ro.*` của vendor. Vì vậy câu hỏi prop vùng (`ro.rom.zone`, `ro.vendor.miui.build.region`, `ro.vendor.se.type`) có thể xử lý ở product, không bắt buộc sửa vendor. Đây vẫn là quyết định của chủ dự án.
  - Vendor gốc đặt `set_touch_timer_ms` là 200 trong `default.prop` và 1000 trong `build.prop`. `build.prop` nạp sau nên giá trị hiệu lực là 1000.

## 3. Ảnh v2-gl (ảnh thử nghiệm trên PC, chưa boot)

Mỗi ảnh được build từ ảnh M4 v1-gl tương ứng, chỉ thay các file liệt kê dưới đây (`tools/compat-lab/m3/q3-build-vendor.py` qua `q4-build-upper.sh`).
- File thay giữ nguyên owner, mode và nhãn SELinux của file cũ.
- mkfs giống v1-gl: `-zlz4hc -b4096 -T 1230768000 -U <UUID gốc> -E ^xattr-name-filter`.
- Builder giải nén lại ảnh vừa tạo và so manifest. Cả 3 ảnh đều có 0 khác biệt ngoài thay đổi đã khai báo.

| Ảnh | Nguồn (v1-gl) | Kích thước | SHA256 | File thay |
|---|---|---|---|---|
| `work/compat-lab/m3-q4/system-v2-gl/out/system-v2-gl.img` | `14f2a5ae…` | 912,646,144 B | `e91d16335345762b230cf7cb85626cde234060e20178897f977a413588fbe0f8` | `system/etc/selinux/mapping/30.0.cil` (`39b6d14f`), `30.0.compat.cil` (`61731814`) |
| `work/compat-lab/m3-q4/system_ext-v2-gl/out/system_ext-v2-gl.img` | `d5d4cdb0…` | 769,851,392 B | `2bfeb88c940f12810d466a9d89ce7053d8c43c97609640e2f85b36e00740a2d0` | mapping `30.0.cil` (`939c5f23`), `30.0.compat.cil` (`97ce346d`), `etc/vintf/manifest.xml` (`30f92977`, mục 5.1) |
| `work/compat-lab/m3-q4/product-v2-gl/out/product-v2-gl.img` | `4dc52020…` | 3,816,583,168 B | `93fac9ef24067bbf96807ede6e885dd3dd177f1407751a7ba6daa79f858e4403` | `etc/build.prop` (`a5e51e01`), `etc/selinux/mapping/30.0.cil` (`5db01990`), `etc/displayconfig/display_id_4630946736638489729.xml` (`18ad955e`, mục 5.2) |

- Kích thước 3 ảnh bằng đúng v1-gl, nên ngân sách super không đổi so với ước lượng Q3 (≈ 7.87 / 9.12 GB).
- mi_ext dùng nguyên `mi_ext-v1-gl` (chỉ có `etc/build.prop` của dự án, không trùng KiProject).
- Lịch sử build: r1 của system_ext/product chưa có 2 sửa đổi ở mục 5 (`work/compat-lab/m3-q4/superseded-r1/`). r2 có 2 sửa đổi đó nhưng `build.prop` còn ghi nhầm mã CP trong chú thích (`superseded-r2/`). Product r3 là bản cuối; r2→r3 chỉ khác `etc/build.prop`. Các bản cũ chiếm khoảng 8.4 GB, có thể dọn ở Q5.

## 4. Gate (bộ: system-v2-gl + system_ext-v2-gl r2 + product-v2-gl r3 + mi_ext-v1-gl + vendor-q3-v1 + odm gốc + bộ boot Q2)

| Gate | Tool / log | Kết quả |
|---|---|---|
| Delta v1-gl → v2-gl | `q4-manifest-delta.py`, `q4-manifest-delta.json` | **ĐẠT**: system 2, system_ext 3, product 3 mục đổi; 0 mục ngoài khai báo; 0 đổi metadata/nhãn |
| SELinux init-equivalent | `q4-selinux-gate.sh` (đọc 11 file policy/mapping thẳng từ ảnh bằng `dump.erofs --cat`), `q4-selinux-built.txt` | **ĐẠT**: `INIT_EQUIVALENT_EXIT=0`, policy 1,721,399 B SHA256 `c0ba873d…` (trùng từng byte với gate A ở Q3); strict neverallow 321 (như Q3, init không chạy bước này) |
| P0 32-bit, **vendor gốc** | `p0-lib32-gate.py`, `p0-lib32-gate-q4-v2gl-stockvendor.json` | **PASS_STATIC**: 880 object, 187 root, 586 reachable, **0 thiếu trong vùng reachable**. 6 lib thiếu chỉ nằm ở `libcamera2ndk_vendor`/`libface3d_dev`, không có dịch vụ 32-bit nào nạp tới (giống M4 với vendor Ki: 883/186/585) |
| runtime-libc | `runtime-libc-gate.py`, `runtime-libc-gate-q4-cn-vs-v2gl.json` | **ĐẠT**: runtime APEX trong system-v2-gl = bản CN; 1474/1474 export; `apex_manifest` bằng nhau; cùng Build ID |
| checkvintf | `q4-checkvintf.sh`; đầu vào được kiểm trước (`q4-vintf-input-check.json`: 83 file VINTF trùng SHA với ảnh, 0 APEX/APK đổi) | **COMPATIBLE** (không kèm kernel). Kèm kernel v6: chỉ còn `CONFIG_FHANDLE`, `CONFIG_SYSVIPC` (FCM5 muốn `n`), y hệt Q3 → kernel v7 |
| Gate tĩnh stock-vs-built | `static-gate-v1gl.py`, `static-gate-q4-v2gl-r2.json` | **PASS_STATIC**: 393 quyền, 0 quyền priv-app thiếu mới, 0 overlay sai target mới; trùng M4 từng chỉ số |
| **Q-K** | `q4-qk-gate.py`, `q4-qk-gate.json` | **ĐẠT**: 0 file lỗi, 2 ngoại lệ có tên (MiuiCamera, `XMNfcNci.apk`) |

- Delta, secilc, checkvintf và Q-K đã chạy lại trên bộ cuối (product r3).
- P0 và runtime-libc chạy lần r1. Hai gate này chỉ đọc system (không đổi), vendor gốc và APEX VNDK30.
- Gate tĩnh chạy trên r2; product r2→r3 chỉ đổi một dòng chú thích trong `build.prop`.
- Vì vậy kết quả của ba gate này vẫn áp dụng cho bộ cuối.

## 5. Gate Q-K — có còn byte nào chỉ KiProject có?

**Quy tắc:** một file của bộ M3 bị FAIL nếu SHA256 của nó trùng một file của KiProject (`work/reference-ki`) **và** hash đó không có trong nguồn hợp lệ nào. Nguồn hợp lệ gồm:
- Global OS4.0.4.0 (system/system_ext/product/mi_ext);
- CN pudding system;
- stock munch OS1.0.15.0: vendor, odm, system, system_ext, product.

**Kiểm kê:**
- KiProject: 11,869 file, 11,089 hash; trong đó 1,587 hash chỉ KiProject có.
- Nguồn hợp lệ: 16,816 hash (`tools/compat-lab/m3/image-inventory.py`, `work/compat-lab/m3-q4/inv/`).

**Nguồn gốc từng file của bộ M3:**
- `source`: cùng đường dẫn và cùng byte với ảnh gốc.
- `legit-other`: byte có trong một nguồn hợp lệ khác, ví dụ 815 file 32-bit ghép từ CN.
- `project`: dự án thêm hoặc sửa.

| Ảnh | source | legit-other | project |
|---|---|---|---|
| system | 3035 | 815 | 3 (2 mapping + `compatibility_matrix.device.xml`) |
| system_ext | 2625 | 0 | 5 (APEX VNDK30-uw, 2 mapping, manifest VINTF, Settings gamma) |
| product | 1622 | 2 | 16 |
| mi_ext | 171 | 0 | 1 (`build.prop`) |
| vendor | 3625 | 1 (ini WLAN = file qca6390 gốc) | 6 (fstab, 5 rc) |
| odm | 21 | 0 | 0 |

**Bộ boot Q2:** không thành phần nào trùng KiProject. Ramdisk boot và dtbo = stock munch; kernel và dtb do dự án build; vendor_boot = ramdisk gốc + fstab dự án; vbmeta tự tạo.

### 5.1 Lần chạy r1 tìm ra 3 file KiProject: 2 file đã sửa, 1 file thành ngoại lệ
1. **`system_ext/etc/vintf/manifest.xml`** (`6a3c3aac`, trùng KiProject).
   - Nội dung là bản Global thêm một khối `<vendor-ndk>30</vendor-ndk>`. CP-0146 (2026-11-20) ghi rõ khối này được thêm theo mẫu KiProject ("KiProject-proven").
   - **Sửa:** `tools/compat-lab/m3/q4-system_ext-manifest.py` sinh lại file từ bản Global (`14bf5e9a`), với lý do lấy từ chính máy:
     - ma trận VINTF của vendor gốc (`vendor/etc/vintf/compatibility_matrix.xml`, dòng 86-88) yêu cầu `vendor-ndk 30`;
     - donor chỉ khai báo 34;
     - APEX `com.android.vndk.v30` trong system_ext cung cấp phần này.
   - Tool kiểm tên APEX trước khi thêm, và thêm một dòng chú thích nguồn gốc.
   - Kết quả: 824 B, `30f92977…`. Về nghĩa vẫn là cùng một khai báo bắt buộc; byte khác vì có chú thích.
2. **`product/etc/displayconfig/display_id_4630946736638489729.xml`** (`6d6faa4e`).
   - Đây là file stock munch (`18ad955e`) mà KiProject đổi đúng một giá trị: `transitionPoint` 0.49975574 → 0.64973131 (điểm chuyển sang độ sáng cao).
   - **Sửa:** dùng file stock munch nguyên byte.
3. **`product/pangu/system/app/XMNfcNci/XMNfcNci.apk`** (`b3513118`, 9.8 MB). **Chủ dự án chọn giữ làm ngoại lệ có tên** (2026-12-07, CP-0755).
   - APK Xiaomi ký bằng chứng chỉ MIUI, `com.android.nfc` sdk 37 (CP-0573).
   - Chỉ có trong ảnh KiProject: donor dùng `Nfc_st` (chip ST); stock munch dùng `NQNfcNci` bản A14.

### 5.2 Ngoại lệ có tên
Gate in mỗi ngoại lệ cùng lý do trong `q4-qk-gate.json` (trường `exception`). Không có ngoại lệ ngầm.

| File | Nguồn | Quyết định |
|---|---|---|
| `product/priv-app/MiuiCamera/MiuiCamera.apk` (`bbe37bc0`) | MiuiCamera 6.7 do KiProject build và ký lại | Q1, CP-0721: chỉ dùng cá nhân |
| `product/pangu/system/app/XMNfcNci/XMNfcNci.apk` (`b3513118`) | APK Xiaomi ký, không sửa; nơi lấy duy nhất là ảnh KiProject | Q4, CP-0755: giữ để NFC chạy như bản KiProject, chỉ dùng cá nhân |

### 5.3 Giới hạn của gate Q-K
- Chỉ so trùng byte. Nếu một file KiProject bị sửa trước khi dùng, gate không bắt được.
- Đã rà tay nguồn gốc các file `project` theo `CHECKPOINTS.md`:
  - overlay Munch*: dự án build (CP-0213 bản v1, CP-0555 bản v2, CP-0614 bản v4 logo Cài đặt);
  - `device_features/munch.xml` (`d82f0b93`): dựa trên file stock munch (`20fe6300`) có chỉnh của dự án (từ CP-0211), không trùng KiProject;
  - `init.miui.opconfig.rc`: bản donor do dự án comment 2 dòng `wait`/`mount`; ý tưởng có từ đối chiếu KiProject ở CP-0554, nhưng byte không trùng;
  - phông MiSansLatinVF (CP-0610, CP-0614) và bootanimation (CP-0614): file Xiaomi do dự án chọn, không trùng KiProject;
  - `compatibility_matrix.device.xml`: tool dự án (CP-0195).
- Riêng `init.miui.opconfig.rc` vẫn còn dòng chú thích nhắc KiProject ("same change as the KiProject reference"). Chưa có bằng chứng riêng (danh sách phân vùng của máy) rằng munch không có phân vùng `opconfig`. Ghi chú này nên được thay khi có bằng chứng đó (việc đọc thông tin ở Q6).
- Không mở file bên trong APK/APEX. APEX VNDK30-uw = APEX VNDK v30 stock munch + shim unwinder của dự án, ký lại bằng khóa thử của dự án (CP-0686).

## 6. Quyết định của chủ dự án
- **Đã quyết (CP-0755):** `XMNfcNci.apk` giữ làm ngoại lệ có tên thứ hai.
  - Các phương án khác lúc đó: bỏ NFC, hoặc tìm bản chính thức trong ROM Xiaomi A17 của máy dùng chip NXP (phải tải ROM).
  - App `NQNfcNci` A14 của stock munch gần như chắc không chạy trên framework A17.
- **Còn mở:**
  1. Prop vùng (từ Q3): theo mục 2.1, có thể xử lý ở product thay vì sửa vendor.
  2. Patch level vendor 2025-03-01 (Q3).
  3. FBE (Q3).

## 7. Chưa kiểm chứng
- Mọi kết quả là tĩnh: chưa boot, chưa có log init, denial SELinux, logcat.
- Cần theo dõi ở lần boot đầu (Q6):
  - `otamonitor=true` và việc bỏ `mi_ric`: giá trị donor, chưa thử trên munch;
  - `transitionPoint` stock: độ sáng cao như MIUI gốc;
  - dex2oat mặc định: thời gian tối ưu app lần đầu;
  - Millet tắt hết: không còn log lỗi handshake.

## 8. Bước tiếp
- Q5:
  - bộ flash `flash-munch-base.ps1`;
  - ngân sách super thật qua `fastboot getvar all`;
  - dọn `work/compat-lab/m3-q4/superseded-r1|r2`.
