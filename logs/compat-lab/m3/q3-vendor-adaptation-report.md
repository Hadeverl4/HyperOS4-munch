# M3 v2 — Q3: vendor gốc munch thích ứng Android 17 (chỉ PC)

Ngày 2026-12-07 (UTC+07). **Toàn bộ là phân tích tĩnh và build trên PC. Không flash, không thao tác điện thoại.** Ảnh vendor tạo ra là ảnh thử nghiệm trên PC, chưa từng boot.

Checkpoint: CP-0733 … CP-0740 (xem `CHECKPOINTS.md`).

## 1. Đầu vào (đều có sẵn trong máy, đã xác minh)

| Thành phần | Nguồn | Nhận dạng |
|---|---|---|
| vendor gốc | `work/munch/partitions/vendor_a.img` (OS1.0.15.0, bản CN `V816.0.15.0.ULMCNXM`) | SHA256 `8c2e52e2…`, UUID EROFS `ec69daa2-1294-52fb-ac87-31aab81723df` |
| odm gốc | `work/munch/partitions/odm_a.img` | SHA256 `04e813b1…` |
| system/system_ext/product A14 gốc (đối chứng, mapping 30.0 của Xiaomi) | `work/compat-lab/m3-q3/stock-super/parts/` | xem CP-0732 |
| Framework A17 donor | Global `OS4.0.4.0.XPCMIXM` (`work/pudding-global-404/partitions`) + policy của bộ M4 v1-gl | product: SHA256(policy M4 + `mapping/202604.cil`) = `product_sepolicy_and_mapping.sha256` của donor |
| Kernel | v6 `work/compat-lab/kernel-build-v6` (4.19.325, Image `cc134fb2…`) | System.map + config |

Giải nén: lần đầu FAILED ở `product.img` donor 3,9 GB (`cp: Cannot allocate memory`, vì Docker VM 8 GB đang bị các container hadoop của project khác chiếm khoảng 6 GB). Đã thêm `tools/compat-lab/m3/erofs-pick.py`: tool chạy trên host, chỉ đọc những block cần thiết của các file **không nén**. Tool này khớp từng byte với `fsck.erofs` trên 26 file. Vendor/odm giải nén lại thành công bằng `dd` (CP-0734, CP-0736).

## 2. Kết quả theo hạng mục của kế hoạch Q3

### 2.1 SELinux — ĐẠT (compile init-equivalent)
- Mapping 30.0 **tự dựng, không dùng KiProject** (`tools/compat-lab/m3/compose-mapping-30.py`), gồm bốn nguồn ghép lại:
  - mapping A14 gốc của munch;
  - `34.0.cil` của A17 donor (cầu nối A14 → A17);
  - hợp với `31.0.cil` của A17 (các tách type diễn ra bên trong A14);
  - hợp với `31.0.compat.cil` của A17 (cho file compat).
- Kết quả: system có 1104 member đi qua cầu nối, 9 member đổi tên hoặc tách, 0 member bị bỏ; system_ext có 30 member qua cầu nối; product giống hệt bản A14.
- `secilc` Android 17 (`-m -M true -G -N -c 30`, đúng như init):

| Biến thể | INIT_EQUIVALENT_EXIT | Neverallow chặt (chẩn đoán) |
|---|---|---|
| A — mapping dự án + policy vendor gốc | **0** (policy `c0ba873d…`) | 255 / 321 khối |
| B — mapping M4 (KiProject) + policy vendor gốc | 0 | 255 / 321 |
| C — mapping dự án + policy vendor Ki | 0 | 255 / 321 |

- Số khối neverallow giống hệt nhau ở cả ba biến thể, nên không do mapping gây ra (init không kiểm neverallow lúc boot).
- Split-check: mapping dự án thiếu 0 cặp tách; mapping A14 gốc thiếu 16.
- So với M4 về ngữ nghĩa: 1084 tập `X_30_0` trùng khớp. Khác biệt duy nhất là `proc_fs_verity_30_0` của mapping dự án có thêm `proc` và `proc_firmware_config`, theo `31.0.cil` chính thức.
- **Phát hiện mới:** A17 chặn `open()` trên `/dev/ashmem` và chỉ cấp lại cho vendor cũ qua file compat. Mapping M4 (Ki) **thiếu** quy tắc `allow domain ashmem_libcutils_device (chr_file (open))`; mapping dự án đã có.
  - Ghi chú: máy từng chạy A17 với mapping Ki ở chế độ Enforcing và vẫn boot (CP-0560), nên đây là bản sửa tăng độ bền theo AOSP, không phải sửa một lỗi đã quan sát được.

### 2.2 Module kernel — vendor gốc nạp 44 `.ko` (vermagic 4.19.157), kernel v6 tự có driver
- Kernel v6 bật `CONFIG_MODVERSIONS=y` và không có `FORCE_LOAD`, nên các `.ko` gốc sẽ bị từ chối.
- Init chỉ gọi `insmod`/`modprobe` mà không chờ kết quả: không có property hay trigger nào phụ thuộc.
- Độ phủ symbol trên System.map v6 (đã bỏ tên do compiler sinh):

| Nhóm | Độ phủ | Ghi chú |
|---|---|---|
| Audio techpack | ≥ 0,89 (tfa98xx 0,988) | `cs35l41` 0,0 nhưng munch không dùng (xem dưới) |
| WLAN qca_cld3 | 0,93 | |
| rmnet | ≥ 0,97 | |
| Vân tay fpc / goodix | 0,89 / 0,91 | |
| exfat | — | thay bằng bản exfat của kernel (`CONFIG_EXFAT_FS=y`) |

- Riêng ampli: dtbo gốc, entry board-id **0x32 (munch)**, khai báo `nxp,tfa98xx`. `cirrus,cs35l41` chỉ thuộc các board Xiaomi SM8250 khác dùng chung vendor.
- Đã comment **26** lệnh nạp module trong 5 file rc, cùng quy tắc với P3 (CP-0674). File `.ko` giữ nguyên, không dùng (`tools/compat-lab/m3/q3-vendor-rc-overlay.py`).
  - Hệ quả nhỏ: `netmgrd.rc` vốn truyền tham số module `rmnet_perf` theo property (`rmnet_perf_ingress_deag=N`, `rmnet_perf_opt_mode="udp"`). Với driver tích hợp, các tham số này về mặc định của kernel. Đây chỉ là tinh chỉnh hiệu năng dữ liệu di động, không ảnh hưởng chức năng.
- Không có driver tương đương trong kernel nhưng **không cần cho munch hoặc không được nạp**: `sla.ko` (SLA, tăng tốc mạng bản CN; `slad` mặc định disabled), `gspca_main`, `lcd`, `llcc_perfmon`, `mpq-*`, `fragmentize`, `rdbg`.

### 2.3 fstab — PHẢI sửa trong vendor
- `init.target.rc` gọi `mount_all /vendor/etc/fstab.qcom --early/--late`.
- Bản fstab trong vendor giống hệt bản trong ramdisk vendor_boot gốc (đã kiểm `cmp`) và vẫn bật `fileencryption`/`metadata_encryption`/`inlinecrypt`/`wrappedkey` cùng các cờ `avb`.
- Nếu không sửa, init giai đoạn 2 sẽ dựng FBE trên `/data` hiện đang **không mã hóa**.
- Đã thay bằng `fstab.qcom.nofbe` của Q2 (`0629c5c1…`). Phép biến đổi giống của KiProject: bỏ `avb` và mã hóa.

### 2.4 Wi-Fi — PHẢI bổ sung trong vendor
- Driver WLAN tích hợp trong kernel v6 nạp `wlan/qca_cld/WCNSS_qcom_cfg.ini` và `wlan/qca_cld/wlan_mac.bin` (chuỗi có trong Image).
- Trong vendor gốc:
  - symlink `firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini` trỏ tới `/vendor/etc/wifi/WCNSS_qcom_cfg.ini`, nhưng file này **không tồn tại** (chỉ có bản `qca6390/`);
  - không có symlink `wlan_mac.bin` cấp gốc.
- Sửa:
  - thêm `etc/wifi/WCNSS_qcom_cfg.ini`, bằng đúng bản `qca6390` gốc của Xiaomi (`d1b16a63…`);
  - thêm symlink `firmware/wlan/qca_cld/wlan_mac.bin` trỏ tới `/mnt/vendor/persist/wlan/wlan_mac.bin`, cùng đích với bản `qca6390/`, nhằm giữ MAC gốc của máy.
- Firmware CNSS2 dùng tiền tố `qca6390/` ở cả kernel lẫn bản gốc, và nằm ở phân vùng modem.
- HAL `libwifi-hal` gốc điều khiển driver qua `/dev/wlan` ON/OFF, khớp với `wlan_hdd_state_fops` của kernel.

### 2.5 VINTF — COMPATIBLE khi không kèm kernel; kèm kernel còn 2 mục FCM5
- checkvintf A17: framework M4 v1-gl + VINTF vendor gốc (trùng input M4) + odm gốc (không có `etc/vintf`).
  - Không kèm kernel: **COMPATIBLE, exit 0**.
  - Kèm config kernel v6: INCOMPATIBLE, exit 65, chỉ vì `CONFIG_FHANDLE=y` và `CONFIG_SYSVIPC=y` (yêu cầu `n`). Hai option này do fragment `hyperos4-m3-base.config` chép từ kernel Ki.
- Tiền lệ: kernel Ki lệch 5 mục FCM5 mà ROM Ki A17 vẫn boot, nên libvintf không chặn lúc boot.
- **Việc cho kernel v7:** đặt cả hai option thành `n`.
- `android.frameworks.schedulerservice@1.0` mà ma trận của vendor đòi: libvintf A17 không còn kiểm instance HAL bắt buộc, và không binary nào trong vendor gọi tới (CP-0189/0200).

### 2.6 Rung — KHÔNG cần bridge
- Vendor gốc chỉ đăng ký `android.hardware.vibrator.IVibrator/vibratorfeature`.
- `libvibratorservice.so` của framework A17 donor (`2c478d22…`) có các chuỗi `Connected to Vibrator HAL AIDL service : vibratorfeature`, `/vibratorfeature` và `/default`. Framework A14 gốc cũng có `vibratorfeature`.
- Kết luận: framework HyperOS 4 tự nối tới instance `vibratorfeature`. `vibrator-bridge` của KiProject không cần (bằng chứng tĩnh, chưa kiểm rung thật).

### 2.7 Dịch vụ chỉ có ở vendor gốc (EID/SLA/otrpagent) và ELF
- Quét M16 đã kiểm **toàn bộ 2.090 ELF của chính vendor này** với system A17 donor + APEX VNDK30: 0 thư viện thiếu, 0 symbol không ai xuất.
- KiProject không có ba dịch vụ này vì vendor Ki là bản **Indonesia** (`ULMIDXM`), vốn không đi kèm dịch vụ chỉ có ở bản CN, chứ không phải vì chúng hỏng.
- Giữ nguyên vì không có lỗi tĩnh. `slad` mặc định disabled; `insmod sla.ko` thất bại vô hại.

### 2.8 odm, GPU, camera, thermal
- `odm` gốc chỉ có cấu hình audio policy/camera/cit, prop theo vùng và `precompiled_sepolicy` cho A14. Mã băm sẽ lệch với A17, nên init tự compile policy. Không có ELF, không có VINTF → **dùng nguyên bản**.
- GPU (blob Adreno gốc), camera (stack gốc, app 6.7 theo Q1) và thermal (profile gốc) đều **giữ nguyên bản gốc**. Chỉ kiểm được trên máy (Q6).

## 3. Ảnh vendor Q3 — `vendor-q3-v1` (ảnh thử nghiệm trên PC, chưa boot)

- **File:** `work/compat-lab/m3-q3/vendor-q3/out/vendor-q3-v1.img`, 1.093.128.192 byte, SHA256 `503aa908680cffb4bbd7bbf47aec497f2e6b9b05bf8e1d6a7cc788300926eb14` (kèm `SHA256SUMS`, report và manifest trước/sau).
- **Builder:** `tools/compat-lab/m3/q3-build-vendor.py`, chạy trong container `hyperos4-imgbuild:local`, không mạng.
  - Quy trình: `fsck.erofs --extract` giữ xattr → thay đổi → `mkfs.erofs 1.9.4 -zlz4hc -b4096`, timestamp cố định, giữ UUID gốc `ec69daa2…` → `fsck` → giải nén lại → so manifest.
- **Kiểm tra:** inode 4057 → 4059 (+1 file, +1 symlink), `inodeCountOk`, **0 khác biệt ngoài danh sách**, mọi thay đổi đã áp dụng.
  - Tính năng EROFS: incompat `0x1` (lz4_0padding), giống bản gốc. Compat `0x3` (thêm `mtime`, vốn là compat feature nên bỏ qua được), giống các ảnh dự án đã boot trên máy: system v2, system_ext v8, product v18. Vendor Ki là `0x7`.

| Thay đổi | Loại | Nhãn SELinux (sau build) |
|---|---|---|
| `etc/fstab.qcom` → bản nofbe của Q2 (`0629c5c1…`) | thay | `vendor_configs_file` |
| `etc/init/{exfat,init.fpc1540_ko,init.gf_spi_ko,netmgrd}.rc`, `etc/init/hw/init.target.rc` (26 dòng nạp module được comment) | thay | `vendor_configs_file` |
| `etc/wifi/WCNSS_qcom_cfg.ini` (= bản `qca6390` gốc, `d1b16a63…`) | mới | `vendor_configs_file` (khớp `/vendor/etc(/.*)?`) |
| `firmware/wlan/qca_cld/wlan_mac.bin` → `/mnt/vendor/persist/wlan/wlan_mac.bin` | symlink mới | `vendor_firmware_file` (khớp `/vendor/firmware(/.*)?`, giống symlink `qca6390/`) |

- **Ngân sách super (ước tính, đo lại ở Q5):** M4 7,752 GB − vendor Ki 1,114 GB + vendor-q3 1,093 GB + odm gốc 0,134 GB ≈ **7,87 GB / 9,12 GB**.
- `odm` dùng nguyên `work/munch/partitions/odm_a.img`.
- Nếu chủ dự án chọn FBE: build `vendor-q3-v1-fbe` bằng cùng lệnh, chỉ thay `etc/fstab.qcom` bằng `fstab.qcom.fbe`, đi cùng `vendor_boot-fbe.img`.

## 4. Đầu vào cho Q4 và các quyết định còn mở
1. **Q4 – mapping:** đặt `work/compat-lab/m3-q3/sel/map_{sys,ext,prod}/30.0*.cil` vào system/system_ext/product, thay K9.
2. **Q4 – prop Millet:** vendor gốc bật `persist.sys.millet.{cgroup1,handshake,newversion}`, `brightmillet`, `powmillet`, nhưng kernel v6 không có Millet (0 symbol).
   - Product nạp sau vendor nên prop `persist` ở product thắng. Product M4 mới tắt `powmillet`.
   - Khi viết lại khối prop K10, nên tắt nốt các prop còn lại (giống vendor Ki).
3. **Quyết định của chủ dự án – vùng:** vendor gốc là bản CN: `ro.rom.zone=1`, `ro.vendor.miui.build.region=cn`, `ro.vendor.se.type=eSE,HCE,UICC`; vendor Ki là `2` / `id` / `HCE,UICC`.
   - Đây là prop `ro` nạp từ vendor trước product, nên chỉ sửa được trong vendor.
   - Chưa có bằng chứng về giá trị Global chuẩn của munch, nên chưa tự sửa.
4. **Rủi ro patch level:** `ro.vendor.build.security_patch` gốc là 2025-03-01, thấp hơn vendor Ki đang chạy (2025-04-01).
   - HAL là Keymaster 4.0, nên nguy cơ thấp nhưng chưa kiểm chứng.
   - **Không** giả mạo prop. Có thể phải xóa dữ liệu ở Q6 (kế hoạch đã nêu).
5. **FBE:** ảnh mặc định là nofbe, khớp dữ liệu trên máy. Nếu chủ dự án bật lại FBE thì cần build thêm biến thể vendor với `fstab.qcom.fbe` (chỉ đổi một file) đi cùng `vendor_boot-fbe.img`.
6. **Kernel v7:** `CONFIG_FHANDLE=n`, `CONFIG_SYSVIPC=n`, bảng sạc cycle-count.

## 5. Chưa kiểm chứng
- Mọi kết luận đều là bằng chứng tĩnh: chưa có log init, denial SELinux hay `dmesg` thật.
- Wi-Fi, âm thanh, rung, vân tay, camera, GPU và Keymaster/keystore với vendor gốc chỉ kiểm được trên máy (Q6, cần chủ dự án đồng ý từng bước).
