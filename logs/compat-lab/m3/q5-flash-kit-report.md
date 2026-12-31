# M3 Q5: ngân sách super và bộ flash nền munch (chỉ trên PC, 2026-12-07)

**Trạng thái: DONE trên PC (CP-0757 đến CP-0762).**
- Chưa cắm máy, chưa flash, chưa ghi gì lên máy.
- Bộ flash mặc định chỉ chạy thử (dry run).
- Mọi lần chạy có `-Execute` là việc của Q6 và phải được chủ dự án đồng ý riêng cho từng mục tiêu.

## 1. Layout super thật của máy, đọc từ bản backup P0 (26/11)

Tool `tools/compat-lab/m3/lpdump.py` đọc metadata liblp, chỉ đọc, không dùng công cụ ngoài. Kết quả nằm ở `logs/compat-lab/m3/q5-lpdump-backup-20261126.json`.

- Checksum geometry, header và tables đều khớp. Metadata phiên bản 10.0, 3 slot.
- Super 9,126,805,504 B. Sector logic đầu tiên là 2048, nên phần dành cho phân vùng logic là 9,125,756,928 B. Alignment 8192.
- Nhóm `qti_dynamic_partitions_a` và `qti_dynamic_partitions_b` có cùng mức tối đa **9,124,708,352 B**. Mọi phân vùng `_b` có kích thước 0.
- **Đính chính tài liệu M4 P5:** tài liệu đó ghi mức tối đa của nhóm là 9,122,611,200 B, thấp hơn giá trị thật 2,097,152 B. Do đó dung lượng còn trống sau M4 là 1,372,835,840 B, không phải 1,370,738,688 B. Kết luận "VỪA" không đổi.

## 2. Ngân sách (`tools/compat-lab/m3/q5-super-budget.py` → `logs/compat-lab/m3/q5-super-budget.json`)

| Phân vùng | P0 (máy, 26/11) | M4 (vendor/odm Ki + v1-gl) | M3 base |
|---|---:|---:|---:|
| system | 975,257,600 | 912,646,144 | 912,646,144 |
| system_ext | 856,018,944 | 769,851,392 | 769,851,392 |
| product | 3,242,008,576 | 3,816,583,168 | 3,816,583,168 |
| mi_ext | 168,828,928 | 1,139,179,520 | 1,139,179,520 |
| vendor | 1,113,554,944 | 1,113,554,944 | 1,093,128,192 |
| odm | 57,344 | 57,344 | 134,217,728 |
| **Tổng** | 6,355,726,336 | 7,751,872,512 | **7,865,606,144** |
| Còn trống (trên 9,124,708,352) | 2,768,982,016 | 1,372,835,840 | **1,259,102,208** |

**Đỉnh khi chuyển trạng thái.** fastboot đổi kích thước từng phân vùng một, nên dù ghi theo thứ tự nào, dung lượng dùng cũng không vượt tổng của max(trước, sau) qua mọi phân vùng.

| Chuyển trạng thái | Đỉnh | Còn trống ở đỉnh |
|---|---:|---:|
| P0 → M4 | 7,900,651,520 | 1,224,056,832 |
| M4 → M3 base, và M3 base → M4 | 7,886,032,896 | 1,238,675,456 |
| Khôi phục P0 | ghi đè cả super cùng metadata, không có đỉnh trung gian | — |

- Tất cả đều VỪA. Mọi ảnh đều chia hết cho 4096.
- Các số trên lấy từ layout ngày 26/11. Trước khi ghi, bộ flash đọc lại `partition-size` thật từ fastbootd và dừng nếu vượt ngân sách (mục 3).

## 3. Bộ flash `tools/compat-lab/m3/flash-munch-base.ps1`

Mở rộng từ `flash-m4.ps1`. Cùng cách ghi log và che serial; chỉ chạy trên slot a.

| Mục tiêu | Bước Q6 | Ghi những gì | Chế độ | Điều kiện | Wipe |
|---|---|---|---|---|---|
| `M3Boot` | Q6.2 | boot, vendor_boot, dtbo, vbmeta, vbmeta_system bộ v3 (Q2) | bootloader | `mi_ext_a` = 1,139,179,520 (đã có M4) | không |
| `M3Base` | Q6.3 | boot chain v3 (ghi lại, kết quả không đổi), rồi vendor-q3-v1, odm gốc, system/system_ext/product v2-gl | bootloader, rồi fastbootd | như trên | `-Wipe Erase` hoặc `None` (bắt buộc chọn) |
| `KiBoot` | quay lui Q6.2 | boot chain P0 (backup 26/11) | bootloader | — | không |
| `KiM4` | quay lui Q6.3 | vendor Ki, odm P0, upper v1-gl, rồi boot chain P0 | fastbootd, rồi bootloader | `mi_ext_a` = M4 | `Erase` / `None` |
| `P0` | khôi phục toàn bộ | `flash super` từ backup, cộng boot chain P0 | bootloader | — | `Erase` / `None` |

### Thứ tự và lý do
- **M3Base ghi boot chain trước.**
  - vendor-q3 cần kernel v6: 26 lệnh nạp module đã bị comment vì driver nằm sẵn trong kernel (Q3 §2.2).
  - Sau khi đổi boot chain, fastbootd chạy từ recovery gốc trên kernel v6, không còn `baseband_guard` của Ki-kernel.
  - Các phân vùng logic được ghi theo thứ tự: co lại trước, nở ra sau, tính từ kích thước thật trên máy. Sau khi ghi, tool kiểm lại `partition-size` của từng phân vùng.
- **KiM4 ghi phân vùng logic trước** trong lúc recovery/fastbootd của M3 vẫn còn, rồi mới trả boot chain P0.
- **P0** dùng `fastboot flash super` từ bootloader, đúng bước 2 của `RESTORE.md`.
  - Boot chain được ghi bằng fastboot của bootloader, thay cho `dd` trong TWRP. Cách `dd` ở bước 1 của RESTORE.md vẫn dùng được.
  - **Không bao giờ** đụng modem, persist, EFS (modemst1/2, fsg, fsc) hay firmware.
- `KiBoot` chỉ dùng khi vendor vẫn là Ki (sau M3Boot). Sau M3Base thì phải dùng `KiM4`: kernel Ki đi với vendor-q3 sẽ thiếu driver.

### Chốt an toàn
- **Mặc định là dry run.**
  - Không có `-Execute` thì không lệnh nào ghi, xóa hay khởi động lại máy.
  - Có `-Execute` thì tool hỏi gõ đúng tên mục tiêu, trừ khi có `-Yes`.
  - Các mục tiêu có wipe bắt buộc phải ghi rõ `-Wipe`.
- **Kiểm file:** SHA256 và kích thước của mọi file trước khi làm gì.
- **Kiểm máy ở bootloader:** `product`=munch, `current-slot`=a, `unlocked`=yes. Nếu bootloader bị khóa thì không ghi.
- **Kiểm máy ở fastbootd:** `is-userspace`=yes.
- **Trong Android:** pin ≥ 60%. Tool đọc `uname -r` để biết boot chain hiện tại: `4.19.325-cip136-st20-perf` là kernel v6, `4.19.325-Ki-kernel-v1.6` là Ki.
- **Đo lại trước khi ghi** (yêu cầu của kế hoạch Q5): tool đọc `partition-size` của 12 phân vùng logic `_a`/`_b` và ghi `getvar all` vào log.
  - Dừng nếu `mi_ext_a` không phải M4.
  - Dừng nếu đỉnh vượt 9,124,708,352, hoặc nếu tổng cả `_b` vượt 9,125,756,928.
- **Che định danh trong log:** dòng `devices`, cùng `serialno`, `serial`, `token`, `cpuid`, `imei*`, `meid`, `psn`, `snr`, `sn`. Regex đã thử trên dữ liệu mẫu giả: serial/cpuid/token/imei bị che, `partition-size`, `snapshot-update-status`, `is-logical` giữ nguyên.
- **Ghi log cả lúc dừng:** mọi lần dừng đều có dòng `STOPPED: <lý do>` (dùng `trap`). Log nằm ở `logs/compat-lab/m3/q6-flash-<Target>-<giờ>[-dryrun].log`.
- **Chạy lại an toàn:** mọi bước đều có thể chạy lại. Nếu dừng giữa chừng, chạy lại đúng mục tiêu đó.

### Wipe
- `-Wipe Erase` chạy ở bootloader:
  - `fastboot erase metadata`, giống hệt dòng trong `flash_all.bat` của ROM fastboot gốc munch OS1.0.15.0 (đọc thẳng từ tgz trong `downloads/`, không giải nén ra đĩa);
  - `fastboot erase userdata`.
- Lần boot đầu sẽ format lại cả hai nhờ cờ `formattable` (dòng 73–74 của fstab gốc; bản nofbe giữ nguyên cờ này).
- **Wipe này xóa cả ảnh và file trong `/data/media`.** `twrp wipe data` của M4 thì giữ lại phần đó, nhưng sau M3Boot máy không còn TWRP (ramdisk boot là ramdisk gốc, Q2).
- **Vì sao M3Base nên chọn `Erase`:** patch level của vendor giảm từ 2025-04-01 (Ki) xuống 2025-03-01 (gốc), xem Q3 §4.4.
  - HAL là Keymaster 4.0 nên rủi ro thấp, nhưng chưa được kiểm chứng.
  - Khi M3Base chạy, dữ liệu trên máy là dữ liệu vừa tạo sau lần wipe của M4.

## 4. Ảnh quay lui mới, bằng chứng
- `work/compat-lab/m3-q5/rollback/odm_a-p0.img`: 57,344 B, `f28f9096…c326`. Tách từ super P0 bằng `tools/compat-lab/m3/lp-extract.py`.
- vendor P0 trên máy: băm trực tiếp từ các extent trong super, được `a9a523e7…8fdb`. Kết quả **khớp từng byte** với `work/reference-ki/partitions/vendor_a.img`, nên KiM4 dùng thẳng file này.

## 5. Kết quả chạy thử (không cắm máy)

Chạy trên bản cuối của bộ flash, `c96c7597…`:
- Dry run cả 5 mục tiêu: SHA256 và kích thước của mọi file ĐẠT; không có lỗi; danh sách lệnh đúng như mục 3.
  - M3Base ghi theo thứ tự vendor (−20 MB), product/system_ext/system (bằng nhau), rồi odm (+134 MB).
  - KiM4 ghi odm trước, vendor sau cùng.
  - Log: `logs/compat-lab/m3/q6-flash-*-dryrun.log`.
- Thử chốt chặn với `-Execute`, không cắm máy, không `-Yes` (không lệnh ghi nào có thể chạy):
  - `M3Base` không có `-Wipe` → `STOPPED: ... needs an explicit choice`;
  - `M3Boot` → `STOPPED: no device connected`;
  - log: `q6-flash-*-guardtest.log`.

## 6. Thay đổi so với kế hoạch Q6
- **Bỏ** Q6.1 `fastboot boot boot.img`. DTB nằm trong vendor_boot, nên phép thử đó không đại diện (Q2 §7).
- Q6.2 là `M3Boot`; Q6.3 là `M3Base`.
- **Không cần TWRP tự build cho bộ flash M3:** không bước nào dùng TWRP. TWRP của Ki chỉ còn trong boot chain P0, tức là trong đường quay lui. Nếu sau này cần TWRP thì dùng `fastboot boot`, không flash vào boot (Q2). Việc này hoãn sang Q7.
- Hướng khác dành cho Q7: dựng một `super.img` hoàn chỉnh (cả mi_ext) rồi `flash super` từ bootloader. Cách này giống ROM fastboot gốc, bỏ được cả fastbootd lẫn zip TWRP của mi_ext.

## 7. Chưa chứng minh (cần máy, mỗi bước xin đồng ý riêng)
- ABL Xiaomi có nhận lệnh `fastboot reboot fastboot` không. Nếu không, tool dừng và hướng dẫn vào Android/recovery rồi chạy lại.
- Recovery và fastbootd gốc có chạy được trên kernel v6 không.
- Sau `erase userdata`, init A17 có tự format `/data` không. Phần `metadata` là bước Xiaomi vẫn làm.
- fastboot không đọc lại dữ liệu đã ghi; tool chỉ kiểm được kích thước phân vùng.
- TWRP fastbootd (kernel Ki) có ghi được `vendor_a`/`odm_a` không. Điểm này chỉ quan trọng nếu phải chạy KiM4 mà recovery M3 không lên; khi đó dùng `P0`.
- Regex che định danh mới chỉ thử trên dữ liệu mẫu. Phải đọc log thật đầu tiên trước khi chia sẻ.

## 8. Quy trình Q6 đề xuất (mỗi dòng cần chủ dự án đồng ý riêng, có mặt bên máy)
0. `tools\compat-lab\m4\flash-m4.ps1 -Set M4 -Execute` (M4 P6). Kiểm M4 boot ổn.
1. `flash-munch-base.ps1 -Target M3Boot -Execute`.
   - Kiểm `uname -r`, sạc (điện áp tối đa gốc 4.44 V), Wi‑Fi, âm thanh, cảm biến, modem.
   - Quay lui: `-Target KiBoot`.
2. Sao lưu ảnh và file, rồi chạy `flash-munch-base.ps1 -Target M3Base -Wipe Erase -Execute`.
   - Kiểm `sys.boot_completed`, HAL, keystore, camera, NFC.
   - Quay lui: `-Target KiM4 -Wipe Erase`, hoặc `-Target P0 -Wipe Erase`.

## 9. Dọn dẹp
Đã xóa 3 ảnh cũ của Q4, khoảng 8.4 GB (CP-0760):
- `superseded-r1`: system_ext và product;
- `superseded-r2`: product.

Vẫn giữ SHA256SUMS, manifest, report, log và json của gate làm bằng chứng. Ổ D: còn trống 37 GB.

## Tool mới
`lpdump.py`, `lp-extract.py`, `q5-super-budget.py`, `flash-munch-base.ps1` (tất cả trong `tools/compat-lab/m3/`).
