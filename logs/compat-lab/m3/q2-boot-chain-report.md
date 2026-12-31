# M3 Q2 — Chuỗi boot không còn thành phần KiProject (chỉ PC, 2026-12-07)

**Trạng thái: DONE trên PC, gate tĩnh PASS_STATIC (6/6). Chưa flash, chưa thử trên máy.** Bộ image: `work/compat-lab/m3-bootlab-v3/out/`.

## 1. Kernel v6
- v6 = Lineage v5 + node `disp_param` tự viết (`tools/compat-lab/kbuild/disp_param/apply-disp-param.py`), build `BUILD_V6_DONE`.
- `Image` 55,658,512 B, SHA256 `cc134fb2…c0f6`. `config` giống hệt v5 (`b7a72dc7…`).
- `System.map` có `dsi_display_get_disp_param`, `dsi_display_set_disp_param`, `dev_attr_disp_param`, `munch_profile_init`.
- DTB/dtbo trùng từng byte với v5.

## 2. Image gốc munch OS1.0.15.0
Tách bằng `tools/compat-lab/m3/extract-stock-boot.py` vào `work/compat-lab/m3-q2/stock-images/`; `downloads/` không đổi.

| Image | Nội dung |
|---|---|
| `boot.img` | header v3, cmdline rỗng, os_version 13.0.0 patch 2025-03. Ramdisk: first-stage init Android 13 (V816), recovery MIUI, fastbootd |
| `vendor_boot.img` | v3; ramdisk chỉ có `first_stage_ramdisk/fstab.qcom`; DTB kona v2.1/v2/v1 |
| `dtbo.img` | 27 entry; entry 16 là `xiaomi munch` (board-id 0x32) |
| `vbmeta.img` | ký RSA2048 Xiaomi, flags 0 |

`fstab.qcom` của KiProject (đang chạy trên máy) **chính là fstab gốc**, chỉ bỏ cờ `avb` và bỏ mã hóa `/data`. 23 dòng overlay `mi_ext` giống hệt.

## 3. Device tree: chọn DTB Lineage v6 + dtbo gốc munch
Tool `tools/compat-lab/m3/q2-dt-audit.py`, kết quả `logs/compat-lab/m3/q2-dt-audit.json`.

| Tổ hợp | Áp overlay (fixup) | Node sạc so với gốc |
|---|---|---|
| DTB gốc + dtbo gốc (tham chiếu) | 133/133 | — |
| **DTB Lineage v6 + dtbo gốc (chọn)** | **133/133, 0 fragment lỗi** | **giống hệt** (chỉ thêm 2 prop `dp_display` từ base) |
| DTB + dtbo Lineage | 135/135 | 79 prop khác, 27 prop thiếu |
| KiProject trên máy | 133/133 | 10 prop khác, 12 prop thiếu |

Với kernel v6, có 72 node đang bật mà Image không có driver built-in. Danh sách này **giống hệt** khi dùng DT riêng của Lineage, nên đổi sang dtbo gốc không làm thiết bị nào mất driver.

### Phát hiện an toàn pin: KiProject đang sạc cao hơn Xiaomi
DT trên máy hiện tại (KiProject, cũng là giá trị trong cây Lineage, tức số Xiaomi năm 2022) so với dtbo gốc OS1.0.15:

| Thông số | Gốc Xiaomi OS1.0.15 | KiProject / Lineage |
|---|---|---|
| `qcom,max-voltage-uv` (điện áp sạc tối đa) | 4.440 V | **4.490 V** |
| `jeita-fv-ranges` (điện áp theo nhiệt độ) | 4.415 / 4.440 V | 4.450 / 4.480 V |
| `step-chg-ranges` (dòng sạc theo bậc) | 7.92 / 6.60 / 5.28 A | 8.22 / 6.90 / 5.58 A |
| `usbpd_pm` cell-vol-max | 4,440 mV | 4,480 / 4,500 mV |
| `chg-term-current` | -230 mA | -200 mA |
| Bảng giảm áp theo chu kỳ 600/800/1000 | có (9 bảng) | **không** |

Với kernel Lineage, dtbo gốc đưa điện áp tối đa về **4.44 V** (thận trọng hơn hiện nay).

Driver `step-chg-jeita-munch.c` của Lineage **không đọc** các bảng theo chu kỳ, nên tính năng giảm áp khi pin già chưa có. Muốn giống bản gốc hoàn toàn thì phải port phần này vào kernel. Đây là việc kernel v7, không chặn Q2.

## 4. Lựa chọn trong bộ boot v3
| Image | Thành phần | Lý do |
|---|---|---|
| `boot.img` 74,338,304 B `2fef618d…60c7` | header v3 gốc + ramdisk gốc + kernel v6, cmdline rỗng | Bỏ ramdisk TWRP của KiProject. Recovery hằng ngày là recovery MIUI + fastbootd gốc. Tiền lệ: hiện máy boot hệ thống A17 bằng first-stage init TWRP 12.1 (SDK 32), cũ hơn bản Android 13 của ramdisk gốc |
| (cùng file) os_version **17.0.0 patch 2026-10** | lấy từ `boot_a` đang chạy trên máy | Nếu header ghi mức vá thấp hơn, KeyMint coi là hạ cấp và khóa trong keystore hỏng, kể cả khi rollback. Giữ đúng giá trị đang chạy thì không bao giờ có hạ cấp |
| `vendor_boot.img` 1,433,600 B `952ad67d…dc8d` | header gốc + fstab gốc bỏ `avb`/mã hóa (`nofbe`) + DTB v6 (v2.1, v2, v1) | fstab trùng từng token với fstab đang chạy trên máy (đã boot được) |
| `vendor_boot-fbe.img` `ed4afeab…095f` | giống trên nhưng giữ mã hóa gốc (FBE + metadata encryption) | **Chưa dùng.** Bật mã hóa là quyết định của chủ máy, cần wipe data |
| `dtbo.img` `69634ba4…bf0` | dtbo gốc, nguyên byte | Thông số sạc gốc Xiaomi |
| `vbmeta.img`, `vbmeta_system.img` `8f70c5b7…be33` | tự tạo: flags 3, NONE, không descriptor | Giống trên máy; chỉ khác chuỗi `avbtool 1.3.0` so với 1.2.0 |

## 5. Gate (`tools/compat-lab/m3/q2-bootlab-gate.py` → `logs/compat-lab/m3/q2-bootlab-v3-gate.json`)
| Gate | Nội dung | Kết quả |
|---|---|---|
| G1 boot | header v3; kernel = Image v6; ramdisk = ramdisk gốc; cmdline rỗng; os_version = boot_a trên máy | PASS |
| G2 vendor_boot | trường header/cmdline = gốc; DTB = 3 DTB v6, msm-id 0x164 0x20001/0x20000/0x10000 | PASS |
| G3 ramdisk/fstab | cpio đọc lại được; `nofbe` = fstab trên máy; `fbe` = gốc bỏ avb; không còn cờ avb; giữ đủ 7 mount first-stage | PASS |
| G4 dtbo/DT | dtbo = gốc; 133/133 fixup; node sạc = gốc; không mất driver so với DT Lineage | PASS |
| G5 vbmeta | flags 3, NONE, không auth/aux | PASS |
| G6 kích thước | boot ≤ 192 MiB, vendor_boot ≤ 96 MiB, dtbo ≤ 32 MiB | PASS |

## 6. Chưa chứng minh (cần bước trên máy, mỗi bước xin đồng ý riêng)
- Boot thật; ABL áp overlay trên máy.
- Dòng sạc, nhiệt độ pin.
- Màn hình, cảm ứng, âm thanh, modem.
- Module vendor gốc 4.19.157 so với kernel 4.19.325 (Q3).
- Node `disp_param` với HAL displayfeature.

## 7. Ảnh hưởng tới kế hoạch thử trên máy
- **DTB nằm trong `vendor_boot`, không nằm trong `boot`.** Vì vậy chỉ `fastboot boot boot.img` thì kernel v6 sẽ chạy với DTB KiProject đang có trên máy. Phép thử đó không đại diện.
- Phép thử thật phải flash `boot_a` + `vendor_boot_a` + `dtbo_a`. Bản backup ở `work/m3-backup/2026-11-26/`. Khôi phục bằng fastboot của bootloader (nằm trong ABL, không bị các image này ảnh hưởng).
- Q6.1 phải viết lại theo hướng này. Làm sau M4 và Q3.
- **Giả thuyết cần kiểm trên máy:** TWRP fastbootd không ghi được `mi_ext_a` có lẽ vì `baseband_guard` của Ki-kernel; trong HANDOFF, chính module này cũng chặn `dd`. Nếu đúng, fastbootd gốc chạy trên kernel v6 sẽ ghi được `mi_ext_a`, và TWRP chỉ còn cần cho việc cài zip.
- TWRP tự build từ mã nguồn chuyển sang Q5. Nếu cần TWRP thì dùng `fastboot boot`, không flash vào boot.

## Tool mới
`extract-stock-boot.py`, `q2-dt-audit.py`, `build-bootlab-v3.py`, `q2-bootlab-gate.py` (đều trong `tools/compat-lab/m3/`).
