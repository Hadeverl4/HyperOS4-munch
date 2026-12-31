# Báo cáo chạy `checkvintf` chính thức của AOSP (android17-release) — 2026-11-20

**Trạng thái: BLOCKED về mặt phát hành. Đây là kiểm tra VINTF tĩnh trên PC; không phải bằng chứng máy khởi động được. Không có ROM flash được, không thao tác lên điện thoại.**

## 1. Kết luận chính

| Cây đầu vào | Kết quả `checkvintf --check-compat` | Log |
|---|---|---|
| ROM gốc munch (system + system_ext + product + vendor + odm gốc, kernel 4.19.157) | **COMPATIBLE**, exit 0 | `checkvintf-a17/run-stock-munch.txt` |
| Bản lai hiện tại `checkvintf-input-v1` (framework donor Android 17 + FCM5 munch + vendor-ndk 30 + vendor munch) | **INCOMPATIBLE**, exit 65 | `checkvintf-a17/run-hybrid-input-v1.txt` |
| Bản lai chưa vá `vintf-staging-v1` (donor nguyên bản + vendor munch) | **INCOMPATIBLE**, exit 65 | `checkvintf-a17/run-hybrid-unpatched-v1.txt` |
| ROM tham chiếu KiProject (không truyền kernel) | **Lỗi**, exit 70: không tìm thấy framework matrix FCM 5; 25 instance không có trong matrix | `checkvintf-a17/run-kiproject.txt` |
| Thử nghiệm B (bản lai + 2 thay đổi nháp, xem mục 3) | **COMPATIBLE**, exit 0 | `checkvintf-a17/run-whatif-b-sepolicy30-vendorhals.txt` |

Bản lai hiện tại hỏng ở đúng hai điểm:

1. `Sepolicy version 30.0 doesn't satisify the requirements` — `system/etc/vintf/compatibility_matrix.device.xml` của donor chỉ liệt kê `31.0`–`34.0`, `202404`–`202604`; vendor munch khai báo `30.0`. (KiProject có thêm dòng `30.0` ở đúng file này.)
2. 18 instance HIDL của vendor munch không có trong bất kỳ framework matrix nào (`checkUnusedHals`): `com.qualcomm.qti.bluetooth_audio`, `vendor.qti.gnss` (1.2/2.1/3.0/4.0), `vendor.qti.hardware.audiohalext`, `vendor.rongcard.hardware.eid`, và 11 gói `vendor.xiaomi.hardware.*` (antdtx, citsensorservice, citvendorservice, mfidoca, midevauth, mioob, mlipay, mtdservice, tidaservice, touchfeature, vsimapp). Trên ROM gốc, các gói này nằm trong `compatibility_matrix.device.xml` của munch.

## 2. Đính chính so với các checkpoint trước

- **Lệnh `--dirmap /:/stage/root` (CP "CLI correction") là SAI.** `HostFileSystem::resolve()` so khớp `prefix + "/"`, tức `"//"`, nên ánh xạ gốc `/` không bao giờ khớp `/system/...`; `--rootdir` cũng vậy. Chạy thật cho ra `Cannot resolve path`, exit 70. Phải ánh xạ từng phân vùng: `--dirmap /system:<dir> --dirmap /vendor:<dir> --dirmap /odm:<dir> --dirmap /product:<dir> --dirmap /system_ext:<dir> --dirmap /apex:<dir>` (đúng cách `check_target_files_vintf.py` của AOSP làm). `manifest.json` trong `checkvintf-input-v1`, `stage-official-checkvintf-input.js` và cổng QA "PINNED AOSP CHECKVINTF CLI PREFLIGHT" vẫn ghi lệnh sai — **chưa sửa**.
- **`libvintf` android17-release không còn kiểm tra HAL bắt buộc trong `checkCompatibility`.** Phần so manifest ↔ matrix chỉ gồm sepolicy, kernel, vendor-ndk, system-sdk. Vì vậy việc donor thiếu `android.frameworks.schedulerservice@1.0` **không** làm `checkvintf` thất bại; đó vẫn là rủi ro lúc chạy thật (tiến trình vendor không lấy được service), nhưng không phải lỗi VINTF.
- Công cụ được dựng từ nhánh `android17-release` (`libvintf` `df89ad736e14…`), không phải commit `main` `9a095008…` đã ghim trước đó (đóng băng từ 03/2025, cũ hơn Android 17).

## 3. Thử nghiệm "giả sử" trên bản sao nháp (`work/compat-lab/checkvintf-whatif/`, KHÔNG phải bản vá ROM)

| Biến thể | Thay đổi so với `checkvintf-input-v1` | Kết quả |
|---|---|---|
| A | + `<sepolicy-version>30.0</sepolicy-version>` trong device FCM | INCOMPATIBLE: chỉ còn 18 instance vendor |
| B | A + 16 khối `<hal>` chép nguyên văn từ device FCM gốc của munch (15 gói) | **COMPATIBLE**, exit 0 |
| C | B − khai báo `vendor-ndk 30` (dùng manifest system_ext donor nguyên bản) | INCOMPATIBLE: `Vndk version 30 is not supported … [ 34]` |
| D | B − file `compatibility_matrix.5.xml` | INCOMPATIBLE: không có kernel entry cho 4.19 ở FCM 5; không tìm thấy matrix FCM 5; thêm 8 HAL `android.hardware.*` thành "unused" |

Suy ra bốn thay đổi VINTF **đều cần và cùng nhau là đủ** để `checkvintf` báo tương thích: (1) thêm FCM5 gốc của munch, (2) khai báo `vendor-ndk 30`, (3) thêm sepolicy `30.0`, (4) thêm 16 khối `<hal>` vendor của munch. Chi tiết (4): `checkvintf-a17/whatif-b-report.json`.

## 4. Nguồn gốc công cụ

- Nguồn: 18 gói `tar.gz` + 1 file từ `https://android.googlesource.com`, mỗi gói ghim theo commit của `refs/heads/android17-release` (bảng commit/kích thước/SHA256: `logs/compat-lab/checkvintf-a17-sources.tsv`; script: `tools/compat-lab/fetch-checkvintf-a17-sources.sh`).
- Dựng ngoại tuyến (`--network none`) trong image `hyperos4-checkvintf-build:local` (Debian forky, clang 21.1.8, libc++), script `tools/compat-lab/checkvintf-a17/build.sh`.
- File chạy: `work/compat-lab/checkvintf-a17/out/checkvintf`, ELF x86-64 tĩnh, SHA256 `a4a99b7101727cdd3455f8f67d47955915996982e7ba15d5b50ce8272cc4fefe`.
- Metadata HIDL thật: 604 interface, sinh bằng `hidl-gen -L inheritance-hierarchy` dựng từ nguồn đã ghim (`gen-hidl-metadata.sh`); `hidl_metadata.cpp` SHA256 `ab2bf1d31ca3d17cb7f9b2312e2aef71f619a6c404c12e10af4e20a4f1538da5`.
- Đối chứng dương: ROM gốc munch ra COMPATIBLE. Bản dựng thử đầu tiên với metadata rỗng (`out-stub/`, SHA256 `68e688a0…`) báo sai `android.hardware.thermal@1.0` trên chính ROM gốc; **không dùng bản stub**.

### Khác biệt so với bản dựng Soong của Google

- Trình biên dịch/libc++/glibc/zlib của Debian thay cho toolchain dựng sẵn của AOSP.
- Metadata AIDL là danh sách rỗng (chỉ `--check-one` dùng, `--check-compat` không dùng).
- Metadata HIDL chỉ gồm bốn gốc chính (`hardware/interfaces`, `frameworks/hardware/interfaces`, `system/hardware/interfaces`, `system/libhidl/transport`); không gồm module `hidl_interface` ở repo AOSP khác (test, vendor).
- `xsdc` biên dịch với commons-cli 1.11 của Debian (thêm ép kiểu `(String)` trong bản sao dựng); `hidl-gen` dùng OpenSSL thay BoringSSL; `event_tag_map.cpp` của liblog không biên dịch (không được tham chiếu).

## 5. Giới hạn — những gì CHƯA được chứng minh

- `/apex` được ánh xạ tới thư mục rỗng: không có `apex-info-list.xml`, nên fragment VINTF trong APEX (ví dụ `virtualizationservice.xml` của `com.android.virt`) không tham gia. `apexd` chưa chạy.
- Kernel: dùng 5.274 mục cấu hình trích tĩnh từ `boot.img` gốc, chưa đo trên máy thật.
- Chỉ truyền `ro.product.first_api_level=31`; SKU (`ro.boot.product.hardware.sku`, `ro.boot.product.vendor.sku`) để trống.
- `COMPATIBLE` ở biến thể B chỉ nói các file XML khớp nhau. Nó không chứng minh file mapping SELinux 30.0 biên dịch/đạt neverallow, không chứng minh APEX VNDK30 được kích hoạt, HAL đăng ký được, hay máy khởi động.

## 6. Chạy lại

```bash
bash tools/compat-lab/fetch-checkvintf-a17-sources.sh --verify
# dựng lại: xem phần đầu build.sh / gen-hidl-metadata.sh (docker run --network none …)
bash tools/compat-lab/checkvintf-a17/run-host.sh work/compat-lab/checkvintf-a17/out <log> \
  kernel=4.19.157:work/compat-lab/checkvintf-input-v1/kernel/config \
  system=<dir> system_ext=<dir> product=<dir> vendor=<dir> odm=<dir> \
  -- --property ro.product.first_api_level=31
```

## 7. Cập nhật CP-0195: patchset VINTF v3

Thử nghiệm B đã được chuyển thành `work/compat-lab/patchset-v3-vintf/` (KHÔNG flash được), sinh bằng `tools/compat-lab/stage-patchset-vintf-v3.js`. Khác thử nghiệm B ở một điểm: chỉ chép 15 khối `<hal>` HIDL (mỗi gói một khối); khối AIDL `vendor.qti.gnss` mà thử nghiệm B chép kèm là không cần. `checkvintf` trên cây ghép `work/compat-lab/checkvintf-input-v2/` (staging v1 + overlay): **COMPATIBLE**, exit 0 — log `checkvintf-a17/run-patchset-v3.txt`. Các giới hạn ở mục 5 vẫn nguyên.
