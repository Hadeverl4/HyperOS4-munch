# Lớp Việt hóa v1 cho nền CN Xiaomi 17 — overlay tài nguyên (2026-11-24)

**Chỉ làm trên PC. Chưa chạy trên máy nào. Overlay ký bằng khóa thử của dự án, không phải khóa phát hành.**

## 1. Cách làm (kiểu Xiaomi.eu, không sao chép bản vá của họ)

- Nền vẫn là ROM CN `OS4.0.6.0.XPCCNXM`. **Không APK CN nào bị sửa hay thay.**
- Nguồn bản dịch: ROM Global chính thức của chính Xiaomi 17, cùng Android 17 — `OS4.0.3.0.XPCMIXM` (MD5 gói OTA đã khớp ở CP-0270; bốn phân vùng `system`, `system_ext`, `product`, `mi_ext` trích bằng `payload-dumper-go` có kiểm SHA256).
- Với từng gói ứng dụng có ở cả hai ROM, công cụ đọc thẳng `resources.arsc` và lấy chuỗi `vi` của bản Global **theo tên tài nguyên**, chỉ khi:
  1. gói CN có tài nguyên cùng tên, cùng loại (`string` / `plurals` / `array`) ở cấu hình mặc định;
  2. gói CN chưa có giá trị `vi` cho tên đó;
  3. giá trị CN là chuỗi (mảng: cùng số phần tử, toàn chuỗi);
  4. mọi tham số định dạng (`%1$s`, `%d`…) trong câu tiếng Việt đều có trong câu gốc CN — tránh lỗi crash do lệch tham số.
- Mỗi gói CN nhận một overlay tĩnh riêng (`com.hyperos4munch.l10n.vi.<gói>`, `isStatic`, ưu tiên 2900) đặt ở `product/overlay/`.
- Sau khi dựng, công cụ đọc lại `resources.arsc` của overlay và so từng giá trị (cả thẻ định dạng) với nguồn.

Công cụ: `tools/compat-lab/apktools/arsc.py`, `l10n-vi-overlays.py`, `l10n-vi-exclude.json`. Kết quả: `work/compat-lab/l10n-vi-v1/out/` (95 APK + `report-build.json`), log `work/compat-lab/l10n-vi-v1/build.log`.

## 2. Kết quả

| Mục | Số |
|---|---:|
| Gói CN đã xét | 349 |
| Overlay dựng được | 95 (tổng 6,7 MB) |
| Chuỗi/mảng/số nhiều tiếng Việt được thêm | 56.066 |
| Sai lệch sau khi đọc lại | 0 |
| Lỗi dựng | 0 |

Năm gói lõi trước đây không có tiếng Việt (CP-0259):

| Gói | Tài nguyên văn bản mặc định trong bản CN | Có tiếng Việt sau overlay |
|---|---:|---:|
| `android` (framework) | 3.385 | 2.538 |
| `com.android.settings` | 16.564 | 13.753 |
| `com.android.systemui` | 3.416 | 2.750 |
| `com.miui.securitycenter` | 9.081 | 6.981 |
| `com.android.thememanager` | 3.328 | 1.275 |

Thêm: `android.miui` 671, `com.miui.system` 478, `com.android.phone` 1.672, `com.android.mms` 1.554 và 86 gói khác.

Bị bỏ qua (cộng trên 95 gói): 9.177 chuỗi Global không có tên tương ứng trong bản CN; 4.913 bản CN đã có sẵn tiếng Việt; 81 lệch tham số định dạng; 65 không phải chuỗi; 4 chuỗi của Settings không giữ nguyên sau khi biên dịch nên để lại chưa dịch.

## 3. Giới hạn

1. Số "tài nguyên mặc định" gồm cả chuỗi không cần dịch (tên riêng, mã, định dạng), nên phần chênh không đồng nghĩa với ngần ấy chỗ còn tiếng Trung. Chuỗi chỉ có ở bản CN (tính năng riêng CN) sẽ hiện tiếng Anh hoặc tiếng Trung tùy giá trị mặc định của gói.
2. 22 gói CN không có tiếng Việt và không có gói cùng tên trong bản Global (phần lớn là ứng dụng riêng CN: bàn phím Baidu/Sogou/iFlytek, `com.miui.voiceassist`, `com.miui.personalassistant`, `com.miui.packageinstaller`…). Chúng thuộc việc gỡ ứng dụng CN hoặc cần nguồn dịch khác.
3. 6 gói có khai báo `<overlayable>` (`com.android.camera`, `com.android.nfc`, `com.android.intentresolver`, `com.android.managedprovisioning`, `com.android.cellbroadcastreceiver`, `com.miui.powerinsight`): tài nguyên nằm trong khối khai báo đó có thể không nhận overlay; chưa kiểm từng tên.
4. Danh sách ngôn ngữ: đã phân tích tĩnh (`logs/compat-lab/language-list-analysis-v1.md`) — Settings bản CN không có bộ lọc riêng, danh sách lấy từ các ngôn ngữ có trong tài nguyên hệ thống; overlay cho gói `android` dự kiến làm "Tiếng Việt" xuất hiện. Chưa thấy chạy thật; màn hình thiết lập lần đầu chưa phân tích. `product` v4+ đã đặt mặc định `ro.product.locale=vi-VN`.
5. Với 59 trong 95 overlay (trong đó có framework, Settings, SystemUI), tên gói đích lấy từ bảng tài nguyên vì công cụ `aapt` cũ không đọc được manifest của chúng; nếu tên trong manifest khác thì overlay tương ứng sẽ không được áp dụng (không gây lỗi).
6. Overlay ký khóa thử; chỉ hợp lệ vì nằm sẵn trong phân vùng `product`.
7. Chưa đánh giá quyền phân phối lại chuỗi dịch của Xiaomi.

## 4. Bản v2 (CP-0555/0556) — sửa gói đích

Bản v1 đặt overlay của `framework-ext-res.apk` nhắm vào `android.miui` (tên trong bảng tài nguyên), trong khi tên gói trong manifest là `com.miui.rom`; 671 chuỗi của overlay đó sẽ không được áp dụng. Công cụ nay đọc tên gói từ manifest nhị phân (`manifest_package` trong `tools/compat-lab/apktools/arsc.py`; đọc được cả 391 APK của donor, khớp bản kê ở cả 298 gói đã biết tên). Bộ v2: `work/compat-lab/l10n-vi-v2/out/` — vẫn 95 overlay, 56.066 mục, 0 sai lệch; `L10nVi_android_miui.apk` được thay bằng `L10nVi_com_miui_rom.apk`. Giới hạn số 5 ở trên không còn áp dụng. `product` v9 dùng bộ v2; `product` v6–v8 còn bản v1.
