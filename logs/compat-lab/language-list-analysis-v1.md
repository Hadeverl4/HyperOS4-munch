# Danh sách ngôn ngữ của Settings bản CN được dựng thế nào — phân tích tĩnh (2026-11-24)

**Chỉ đọc mã trên PC (giải mã smali bằng apktool 2.7 trong container không mạng). Không sửa APK/JAR nào. Chưa chạy trên máy.**

## Câu hỏi

Sau khi thêm 95 overlay tiếng Việt (`logs/compat-lab/l10n-vi-overlays-v1.md`), "Tiếng Việt" có xuất hiện trong danh sách ngôn ngữ của Settings bản CN không, hay bản CN lọc danh sách bằng mã lệnh?

## Chuỗi gọi đã đọc

| Lớp | Nằm ở | CN so với Global |
|---|---|---|
| `com.android.settings.MiuiLocalePicker` (+13 lớp con) | `system_ext/priv-app/Settings/Settings.apk` | giống hệt (bỏ dòng `.line`) |
| `com.android.internal.app.LocalePicker`, `LocaleStore`, `LocalePickerStub` (14 lớp) | `system/framework/framework.jar` | giống hệt |
| `com.android.internal.app.LocalePickerStubImpl`, `LocalePickerInjector` | `system_ext/framework/miui-framework.jar` (CN SHA256 `4757ff84…6671bcb8`, Global `9dc386e2…2a5f82ac`) | giống hệt |

1. `MiuiLocalePicker.onCreatePreferences` gọi `LocalePicker.constructAdapter(context)`.
2. `LocalePicker.getAllAssetLocales` lấy danh sách từ `getSystemAssetLocales()` = `Resources.getSystem().getAssets().getLocales()` — tức **các ngôn ngữ có tài nguyên trong bộ tài nguyên hệ thống** — rồi gọi `LocalePickerStub.addLocaleLanguages`.
3. `LocalePickerInjector.addLocaleLanguages` chỉ **thêm** vài mã (`ar-EG-u-nu-latn`; bản quốc tế thêm `fa-IR…`, `ur…`, `sw_KE`). Không có đoạn nào **loại** ngôn ngữ theo vùng CN.
4. `Build.IS_INTERNATIONAL_BUILD` chỉ dùng để chọn mảng thứ tự sắp xếp và cách hiện ô tìm kiếm.
5. Không phân vùng nào của donor có `overlay/config/config.xml`, nên overlay tĩnh (`isStatic`, có `priority`) được bật mặc định theo quy tắc AOSP.

## Kết luận

- Bản CN **không có bộ lọc riêng** chặn tiếng Việt. Danh sách ngôn ngữ ở bản CN ngắn chỉ vì `framework-res.apk` bản CN không chứa tài nguyên các ngôn ngữ khác (0 cấu hình `vi`, CP-0259), trong khi bản Global chứa (2.547 mục `vi`).
- Overlay `L10nVi_android.apk` thêm 2.538 mục `vi` vào gói `android`. Theo cách AOSP nạp tài nguyên hệ thống (overlay tĩnh nhắm `android` được nạp cùng framework trong Zygote và `getLocales()` tính cả gói overlay), **dự kiến "Tiếng Việt" sẽ xuất hiện** trong danh sách.

## Chưa chắc chắn

1. Điểm "`AssetManager.getLocales()` tính cả overlay" dựa trên hiểu biết về mã AOSP, **chưa đối chiếu với nguồn android17 đã ghim** (thư mục `work/compat-lab/aosp-a17-evidence/` chưa có `frameworks/base/libs/androidfw`) và chưa thấy chạy thật.
2. Trình thiết lập lần đầu (`Provision.apk`) cũng tham chiếu `LocalePicker` của framework nhưng có lớp chọn ngôn ngữ riêng (`LanguagePickerFragment`, có nhánh `IS_INTERNATIONAL_BUILD`); phần này chưa đọc. Nếu màn hình thiết lập không hiện tiếng Việt thì vẫn đổi được trong Settings sau đó.
3. Chỉ ngôn ngữ `vi` được thêm; các ngôn ngữ khác của bản Global chưa làm.
