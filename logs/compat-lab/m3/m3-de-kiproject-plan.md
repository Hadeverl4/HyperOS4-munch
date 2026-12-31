# Mốc 3 (bản 2) — Bỏ phụ thuộc KiProject: "nền munch" tự chủ

Ngày 2026-12-07. Đây là KẾ HOẠCH, chưa build hay flash gì mới. Tiếp nối M3 đã bắt đầu ngày 26/11 (CP-0666…0678). Lúc đó đã có backup P0, kernel v4/v5 tự build, bộ bootlab v1/v2 và vendor-m3-v1, **tất cả chưa từng boot**.

**Mục tiêu:** sau M3, ROM trên máy chỉ gồm:
1. Image chính thức của Xiaomi (ROM gốc munch OS1.0.15.0 cho phần cứng, Xiaomi 17 Global cho phần trên).
2. Mã nguồn mở (LineageOS, AOSP, TWRP, mã kernel Xiaomi công bố).
3. Phần dự án tự viết.

Không còn file hay giá trị nào lấy từ KiProject.

## 1. Danh mục phụ thuộc KiProject hiện có (trong bộ M4 v1-gl + phần cứng đang trên máy)

| # | Thành phần | Hiện tại (KiProject) | Thay bằng | Nguồn thay thế |
|---|---|---|---|---|
| K1 | Kernel | Ki-kernel 4.19.325 (KSU, SUSFS, baseband_guard) | Kernel v5 tự build: LineageOS sm8250 4.19.325 + patch BPF uname + driver `munch_profile` | Lineage (GPL) + dự án; đã build, chưa boot |
| K2 | Ramdisk của `boot` | TWRP 3.7.1_12 bản do KiProject đóng gói | TWRP build từ mã nguồn chính thức cho munch, hoặc ramdisk recovery gốc (quyết định Q3) | TWRP (mã mở) |
| K3 | `vendor_boot` | ramdisk vendor KiProject + dtb | ramdisk vendor_boot gốc munch (fstab, modules) + dtb kona build từ kernel của mình | ROM gốc munch + kernel dự án |
| K4 | `dtbo` | dtbo KiProject | dtbo **gốc munch** (giữ bảng sạc OEM; dtbo tự build thiếu 15 thuộc tính sạc, CP-0537) | ROM gốc munch |
| K5 | `vbmeta`, `vbmeta_system` | KiProject flags 3 | vbmeta rỗng flags 3 tự tạo bằng `avbtool` (đã có cách làm, CP-0537) | AOSP avbtool |
| K6 | `vendor` | KiProject V816.0.8.0.ULMIDXM (45 module build lại, camera ghép, sepolicy riêng, vibrator AIDL bridge, Adreno mới, thermal-hp, bỏ EID/SLA/otrpagent) | vendor **gốc munch OS1.0.15.0** + phần thích ứng dự án tự làm (mục 3) | ROM gốc munch |
| K7 | `odm` | KiProject 57 KB (gần rỗng) | odm gốc munch (128 MB) | ROM gốc munch |
| K8 | App camera | MiuiCamera 6.7.000070.0 do KiProject build | Quyết định Q1 | — |
| K9 | Mapping SELinux 30.0 (system, system_ext, product) | mapping KiProject + 8 kiểu dự án thêm | mapping tự dựng lại từ lịch sử AOSP (`private/compat/30.0` qua chuỗi 31→34→202404…) | AOSP |
| K10 | Khối prop tinh chỉnh trong `product/etc/build.prop` | dex2oat threads, timer SF, `mi_ric`, `persist.traced.enable=0` | Giá trị tự chọn có lý do (hoặc giá trị gốc munch) | Dự án |
| K11 | Tham chiếu so sánh | `work/reference-ki/` dùng làm mẫu đối chiếu | Giữ làm tài liệu đối chiếu, không đưa byte nào vào image | — |
| K12 | App NFC `product/pangu/system/app/XMNfcNci/XMNfcNci.apk` (bổ sung ở Q4, gate Q-K tìm ra) | APK Xiaomi ký, không sửa; nơi lấy duy nhất là ảnh KiProject | Chủ dự án quyết giữ làm ngoại lệ có tên (CP-0755) | — |

Kiểm tra cuối (gate Q-K): công cụ quét mọi file trong 9 phân vùng của bộ M3. Không được còn file nào trùng SHA256 với file **chỉ có** trong `work/reference-ki/` (tức không có trong ROM gốc munch, ROM Xiaomi 17 hay bản dự án tự build).

## 2. Các giai đoạn

### Q0 — Dọn chỗ và kiểm kê (chỉ PC)
- D: chỉ còn khoảng 30 GB. Cần khoảng 25 GB cho các bước sau: giải nén vendor gốc, kernel, TWRP. Đề xuất dọn (chờ chủ dự án duyệt):
  - `work/compat-lab/kernel-build-v1..v3`, `bootlab-v1`, `firststage-m3`.
  - Các image product cũ v1x không còn là bộ quay lui.
  - Nén lại vhdx Docker.
- Viết `tools/compat-lab/m3/ki-dependency-inventory.py`: lập bảng K1–K11 bằng máy (nguồn gốc từng file theo SHA256: Ki-only / munch-stock / Xiaomi 17 / dự án).

### Q1 — Kernel tự chủ (chỉ PC)
- Nền: kernel v5. Bổ sung các driver Xiaomi riêng của munch mà cây Lineage thiếu: `HWCONF_MANAGER`, `BOARD_XIAOMI`, `USB_PD_POLICY_MUNCH`, sạc và pin. Lấy từ mã nguồn kernel Xiaomi công bố cho munch (MiCode Xiaomi_Kernel_OpenSource), **không** lấy từ Ki-kernel. Việc tải mã nguồn cần chủ dự án đồng ý: báo tên, nguồn, dung lượng.
- Gate:
  - Build sạch.
  - Đủ tính năng Android 17 (binderfs, BPF, PSI, fs-verity, userfaultfd…) theo các kiểm tra kernel-a17 cũ.
  - Mọi module mà vendor gốc nạp đều được build sẵn trong kernel (`m3-builtin-coverage`).
  - Đối chiếu cấu hình sạc và JEITA với các audit m6–m8 (an toàn pin là ưu tiên số 1).

### Q2 — Chuỗi boot (chỉ PC)
> **Kết quả 2026-12-07: DONE trên PC, PASS_STATIC 6/6** — xem `q2-boot-chain-report.md`. Khác kế hoạch ban đầu: ramdisk boot = ramdisk gốc (recovery MIUI + fastbootd), TWRP từ mã nguồn dời sang Q5 (chỉ dùng qua `fastboot boot`); thêm biến thể `vendor_boot-fbe` chờ chủ máy quyết định; Q6.1 phải flash boot+vendor_boot+dtbo vì DTB nằm trong vendor_boot.
- `boot.img`: kernel Q1 + ramdisk theo Q3; header và cmdline lấy từ boot gốc munch (`downloads/munch_images_OS1.0.15.0…tgz`).
- `vendor_boot.img`: ramdisk gốc munch. fstab phải mount được EROFS cho các phân vùng trên; sửa nếu thiếu. Bỏ nạp module 4.19.157, vì sai vermagic và đã có driver build sẵn. Thêm dtb kona/kona-v2/kona-v2.1 từ kernel Q1.
- `dtbo.img` gốc munch; `vbmeta`/`vbmeta_system` tự tạo.
- Gate: kiểm cấu trúc image (header, kích thước, dtb khớp msm-id 0x164 0x20001 board-id 0x32), audit first-stage init và fstab (dùng lại `audit-m2-fstab-diff`, `audit-firststage-m2`).

### Q3 — Vendor gốc munch thích ứng Android 17 (chỉ PC)
Làm lại **bằng tay của dự án** những việc KiProject đã phải làm, có bằng chứng cho từng việc:
1. **SELinux:** vendor_sepolicy gốc + mapping 30.0 tự dựng (K9) → secilc init-equivalent EXIT 0.
2. **VINTF:** checkvintf với framework matrix của system v1-gl. Ghi rõ các HAL bị Android 17 bỏ: nếu vibrator HIDL không còn được chấp nhận thì viết bridge AIDL riêng dựa trên AOSP `vibrator-default`.
3. **Dịch vụ gãy trên Android 17:** quét init rc và ELF của vendor gốc với gate 32-bit P0 (ELF closure) cùng audit linker namespace m15/m16. Dịch vụ nào thiếu thư viện thì tắt trong rc, ghi lý do (KiProject đã bỏ EID/SLA/otrpagent: tự kiểm lại xem vì sao).
4. **GPU Adreno:** thử blob gốc trước. Chỉ khi có bằng chứng lỗi (crash trên máy) mới tìm blob Adreno chính thức mới hơn từ ROM Xiaomi khác cùng SoC sm8250.
5. **Camera:** stack camera gốc munch, đi với app camera theo Q1.
6. **Thermal:** profile gốc munch; driver `munch_profile` của kernel thay cho chế độ hiệu năng.
- `odm` gốc munch: kiểm nội dung (camera, overlay, firmware?) và VINTF odm.
- **Kết quả Q3 (2026-12-07, CP-0733..0740, báo cáo `logs/compat-lab/m3/q3-vendor-adaptation-report.md`):**
  - SELinux: mapping tự dựng, compile init-equivalent EXIT 0 với vendor gốc. Compat có thêm quy tắc ashmem của A17 cho vendor cũ (mapping Ki thiếu quy tắc này).
  - VINTF: COMPATIBLE khi không kèm kernel; kèm kernel v6 chỉ lệch `FHANDLE`/`SYSVIPC` (để kernel v7).
  - Rung: framework A17 tự dùng `vibratorfeature`, không cần bridge.
  - ELF: theo M16, 0 thư viện thiếu. EID/SLA/otrpagent giữ nguyên (Ki thiếu chúng vì vendor Ki là bản Indonesia).
  - odm: dùng nguyên bản.
  - Vendor `vendor-q3-v1` = vendor gốc + `fstab.qcom` nofbe + `WCNSS_qcom_cfg.ini` và symlink `wlan_mac.bin` cho driver WLAN tích hợp trong kernel + 26 lệnh nạp module được comment.

### Q4 — Gỡ KiProject khỏi phần trên (chỉ PC)
- Mapping 30.0 tự dựng (K9) thay cho bản KiProject trong system / system_ext / product, rồi build lại `system-v2-gl`, `system_ext-v2-gl`, `product-v2-gl`.
- Khối prop K10 viết lại; app camera theo Q1.
- Chạy lại toàn bộ gate: P0 32-bit (đổi sang vendor gốc), runtime-libc, secilc, checkvintf, gate tĩnh (stock-vs-built), Q-K.
- **Kết quả Q4 (2026-12-07, CP-0741..0756, báo cáo `logs/compat-lab/m3/q4-upper-de-kiproject-report.md`):**
  - K9: mapping Q3 đã nằm trong cả 3 ảnh. K10: viết lại từng khóa theo stock munch / donor / bằng chứng của dự án, tắt Millet, giữ `traced=0` (CP-0587). CP-0556 còn đổi 5 giá trị theo Ki; đã xử lý luôn.
  - Gate: delta, secilc (policy đọc thẳng từ ảnh, trùng byte với Q3), P0 với vendor gốc, runtime-libc, checkvintf và gate tĩnh đều ĐẠT.
  - Gate Q-K (`tools/compat-lab/m3/q4-qk-gate.py`) tìm thêm 2 file Ki ngoài bảng K, cả hai đã sửa: manifest VINTF system_ext (sinh lại bằng tool riêng) và displayconfig (trả về file stock).
  - `XMNfcNci.apk` (app NFC chỉ có trong ảnh Ki, K12): chủ dự án quyết giữ làm ngoại lệ có tên thứ hai (CP-0755). Gate Q-K ĐẠT với 2 ngoại lệ có tên (camera, NFC).
  - Đính chính Q3: init A17 cho file prop nạp sau ghi đè cả `ro.*`, nên prop vùng có thể đặt ở product.

### Q5 — Ngân sách super và bộ flash (chỉ PC)
Ước tính:
- M4 tổng 7.752 GB − vendor Ki 1.114 GB + vendor gốc 1.128 GB + odm gốc 0.134 GB ≈ **7.90 GB / 9.12 GB, vừa**.
- Phải đo lại bằng `fastboot getvar all` trước khi flash.

Mở rộng `flash-m4.ps1` thành `flash-munch-base.ps1`:
- Thêm boot, vendor_boot, dtbo, vbmeta, vbmeta_system, vendor, odm.
- Mặc định chạy thử (dry run).
- Có bộ quay lui về KiProject + M4 và về backup P0.
- **Kết quả Q5 (2026-12-07, CP-0757..0762, báo cáo `logs/compat-lab/m3/q5-flash-kit-report.md`):**
  - Layout thật lấy từ metadata của super P0 (`lpdump.py`):
    - nhóm `_a` tối đa 9,124,708,352 B; tài liệu M4 P5 ghi 9,122,611,200 là sai;
    - các phân vùng `_b` đều bằng 0.
  - M3 base chiếm 7,865,606,144 B, còn trống 1,259,102,208 B. Đỉnh lúc chuyển M4↔M3 là 7,886,032,896 B. Vừa.
  - Bộ flash `tools/compat-lab/m3/flash-munch-base.ps1` có các mục tiêu:
    - `M3Boot` (Q6.2) và `M3Base` (Q6.3);
    - quay lui: `KiBoot`, `KiM4`, `P0`.
  - Cách hoạt động:
    - mặc định chỉ dry run;
    - đọc lại `partition-size` từ fastbootd trước khi ghi;
    - bắt buộc chọn `-Wipe`.
  - Dry run cả 5 mục tiêu ĐẠT. Chưa cắm máy.
  - Thay đổi so với Q6:
    - bỏ bước `fastboot boot`;
    - không bước nào cần TWRP, nên hoãn việc tự build TWRP.

### Q6 — Đưa lên máy từng bước (CHỈ KHI chủ dự án đồng ý từng bước)
Điều kiện trước: M4 v1-gl đã chạy ổn trên máy, để chỉ thay một lớp mỗi lần.
1. `fastboot boot boot.img` (kernel Q1, **tạm thời**, không ghi gì). Kiểm uname, sạc, WLAN, âm thanh, cảm biến. Khởi động lại là về Ki-kernel.
2. Flash boot + vendor_boot + dtbo + vbmeta (vẫn vendor KiProject). Quay lui: `boot/vendor_boot/dtbo/vbmeta` trong backup P0.
3. Flash vendor + odm gốc đã thích ứng (Q3) và phần trên v2-gl (Q4). Có thể phải wipe data nếu dữ liệu vendor (keystore, camera) xung đột. Quay lui: bộ M4 + phần cứng KiProject.
4. Kiểm thử đầy đủ: sạc và nhiệt độ pin (theo dõi 1 chu kỳ sạc), modem/SIM/VoLTE, Wi-Fi, BT, GPS, NFC, IR, vân tay, âm thanh, camera, độ sáng, 120 Hz, cảm biến, rung.

### Q7 — Bộ port (port kit)
- Cập nhật `munch-base-interface` cho nền mới.
- Script nhận 4 phân vùng trên của ROM mới và chạy mọi gate trước khi flash.

## 3. Quyết định cần chủ dự án chốt

1. **App camera (K8): ĐÃ CHỐT 2026-12-07 (CP-0721) — (c) giữ MiuiCamera 6.7 của KiProject, chỉ dùng cá nhân.**
   - Đây là phụ thuộc KiProject duy nhất được chấp nhận. Gate Q-K liệt kê nó là ngoại lệ có tên, không tính là trượt.
   - Hệ quả cho Q3: stack camera của vendor gốc munch phải chạy được với app 6.7. Trên vendor KiProject, app này lỗi ở chân dung, đêm và lưu ảnh (CP-0658); trên vendor gốc chưa thử, cần một vòng kiểm riêng.
   - Không phân phối app này ra ngoài.
2. **Nền kernel:**
   - (a) **Đề xuất:** Lineage 4.19.325 (v5 đã build) + vá thêm driver Xiaomi từ mã nguồn chính thức, hoặc
   - (b) mã nguồn Xiaomi 4.19.157 + backport lên 4.19.325. Cách này nhiều việc hơn.
3. **Recovery trong boot:**
   - (a) **Đề xuất:** TWRP build từ mã nguồn (giữ khả năng cài zip mi_ext, wipe), hoặc
   - (b) recovery gốc.
4. **Thứ tự:** đề xuất flash và kiểm M4 trước, rồi mới tới Q6.
5. **Dọn đĩa Q0:** duyệt danh sách xóa khi tôi đưa ra.

## 4. Rủi ro

- **Sạc và pin:** driver USB PD và JEITA riêng của munch. Sai là có thể hại pin, nên kernel chỉ được flash sau khi audit sạc đạt. Bước Q6.1 boot tạm để đo trước.
- **Vendor gốc Android 14 và framework Android 17:** KiProject đã giải xong bài này bằng các thay đổi riêng (vibrator, Adreno, bỏ dịch vụ). Dự án phải tự tìm lại từng chỗ, nên có thể mất nhiều vòng thử trên máy.
- **Camera:** bỏ 6.7 có thể mất chế độ chân dung/đêm mới. Nếu giữ vendor camera gốc thì app 6.7 vốn đã lỗi ở các chế độ đó (CP-0658).
- **Không đụng** firmware, modem, bootloader, bảng phân vùng. Không relock. EFS/persist chỉ có trong backup P0 cục bộ.
- Play Integrity, Wallet và app ngân hàng không được đảm bảo.

## 5. Ước lượng khối lượng

| Giai đoạn | Việc chính | Ước lượng phiên làm việc |
|---|---|---|
| Q0 | dọn đĩa, kiểm kê | 1 |
| Q1 | driver Xiaomi vào kernel, audit sạc | 2–4 |
| Q2 | chuỗi boot | 1–2 |
| Q3 | vendor gốc thích ứng Android 17 | 3–6 (phụ thuộc kết quả gate) |
| Q4–Q5 | phần trên v2-gl, flash kit | 1–2 |
| Q6 | đưa lên máy, kiểm thử | nhiều vòng, cần chủ dự án ở cạnh máy |
