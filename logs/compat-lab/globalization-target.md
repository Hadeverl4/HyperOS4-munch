# Mục tiêu quốc tế hóa HyperOS 4 munch — tham chiếu chất lượng Xiaomi.eu

**Quyết định của người dùng, 2026-11-21:** ROM dành cho Redmi K40S / POCO F4 `munch` dựa trên donor Xiaomi 17 / HyperOS 4 / Android 17 phải hướng tới trải nghiệm tương đương cách Xiaomi.eu quốc tế hóa ROM Trung Quốc: **tiếng Việt đầy đủ, ứng dụng quốc tế, Google hoạt động, bỏ ứng dụng và dịch vụ riêng thị trường Trung Quốc, giảm quảng cáo/telemetry CN không thiết yếu**, đồng thời giữ trải nghiệm HyperOS 4 và tính năng phần cứng của munch.

**Làm rõ kiến trúc (user, 2026-11-21):** **Lấy CNXM (`pudding` `OS4.0.6.0.XPCCNXM`) làm ROM nền**, tùy biến thành bản quốc tế hóa giống quy trình Xiaomi.eu. Không dùng Global `XPCMIXM` làm baseline thay thế. ROM Global Xiaomi 17 Android17 nếu tải về chỉ dùng nghiên cứu tài nguyên ngôn ngữ và các gói/dịch vụ quốc tế có chữ ký, phiên bản và dependency tương thích; giữ framework/HyperOS CNXM và port hardware `munch`. Đây là yêu cầu kiến trúc bắt buộc, ưu tiên hơn mọi đề xuất "chuyển nền sang Global" trước đó.

> Đây là **chỉ tiêu sản phẩm/tiêu chí nghiệm thu**, không phải tuyên bố đã thực hiện. Không sao chép các bản vá/ứng dụng có bản quyền của Xiaomi.eu. Tham chiếu tính năng công khai: https://sourceforge.net/projects/xiaomi-eu-multilang-miui-roms/ (Xiaomi.eu Multilang MIUI ROMs; Google apps, language translation, CN bloat removal).
>
> **Tình trạng:** PLAN ONLY / BLOCKED. PC test images v1/v2/v3 KHÔNG FLASHABLE. Không xóa ứng dụng, sửa image hay điện thoại trong bước thống nhất mục tiêu.

## 1. Tiêu chí nghiệm thu (không được đánh dấu PASS chỉ vì app có locale `vi`)

| ID | Kết quả phải đạt | Phương pháp nghiệm thu | Hiện trạng |
|---|---|---|---|
| GL-01 | Hệ thống hỗ trợ chọn `Tiếng Việt (Việt Nam)` và không còn văn bản tiếng Trung ở các luồng dùng thường ngày: thiết lập ban đầu, cài đặt, SystemUI, launcher, bộ gọi điện/SMS, thông báo, quản lý quyền, pin, bảo mật, chủ đề, máy ảnh | Kiểm cấu hình `vi`/Android resources và kiểm toàn bộ màn hình/chuỗi ở thiết bị thử sau khi được phép | **CHƯA ĐẠT / chưa đủ dữ liệu**. `MIUISecurityCenter` + `MIUIThemeManager` donor chỉ có 11 locales, không có vi; các APK chính khác có vi |
| GL-02 | Bản phù hợp VN/quốc tế của ứng dụng lõi (SecurityCenter, ThemeManager, trình duyệt, tìm kiếm, bộ nhập liệu, dịch vụ khả dụng theo khu vực) với UX và tính năng đúng Android 17 | Đối chiếu tên gói, version, targetSdk, chữ ký, `sharedUserId`, quyền privileged, phụ thuộc/IPC, giao diện và tính năng; không trộn APK từ API thấp tùy tiện | **CHƯA ĐẠT** |
| GL-03 | Có Google Play Store, Google Services Framework, Google Play services, Account Manager và cơ chế cập nhật/đồng bộ/thông báo đầy đủ phù hợp nền Android 17 | Inventory trên **tất cả** phân vùng, kiểm package/permission/signature, cài và đăng nhập thử chỉ sau phép thử có chấp thuận | **CHƯA XÁC MINH**: `GmsCore`/`GooglePlayServicesUpdater` có trong donor product; **chưa thấy** Play Store hoặc Google Services Framework trong ba danh sách `product/{app,priv-app,data-app}` — không suy ra vắng khỏi toàn ROM |
| GL-04 | Gỡ các app CN không dùng tại VN (IME Trung Quốc, cửa hàng/đề xuất quảng cáo, thanh toán và dịch vụ riêng CN) **mà không làm hỏng khởi động, Settings, Security, Account hay OTA** | Lập danh mục mỗi APK, parse manifest, kiểm `sharedUserId`, exported components, privapp-permissions, XML overlays, system-service refs, init/permissions/SELinux. Chỉ gỡ ở **overlay image thử nghiệm mới** sau khi xét toàn bộ phụ thuộc | **CHƯA THỰC HIỆN** |
| GL-05 | Không có quảng cáo/đề xuất nội dung Trung Quốc không mong muốn và không có dịch vụ CN thu thập dữ liệu không cần thiết | Audit app/service/network endpoints, giữ cấu phần an ninh và tương tác thiết bị; thử nghiệm không phá các tính năng bảo mật | **CHƯA XÁC MINH** |
| GL-06 | Giữ bản sắc HyperOS 4 và các chức năng munch: mạng di động/SIM, Wi‑Fi, Bluetooth, camera, mic/loa, vân tay, màn hình, độ sáng, sạc, GPS, cảm biến | Cổng PC VINTF/SELinux/partition + kiểm trên thiết bị thực với phương án sao lưu/khôi phục và **đồng ý riêng** | **BLOCKED runtime** |
| GL-07 | Locale mặc định có thể chọn `vi-VN`, vùng VN phù hợp dịch vụ quốc tế; vẫn cho phép đổi ngôn ngữ/khu vực trong Settings | Kiểm `ro.product.locale`, `ro.miui.build.region` và cách HyperOS 4 xử lý region; không tự cứng hóa múi giờ/vùng điện thoại | **CHƯA THỰC HIỆN**; donor còn `zh-CN` và `cn` |
| GL-08 | Bản thử nghiệm được tái tạo có log, checksum, danh sách diff chính xác; không làm mất `test-images-v2/out/product.img` | Script kiểm hash, inode diff, EROFS, layout, QA rồi mới đề xuất bước thử trên máy | **GIỮ NGUYÊN** v1/v2/v3, chưa tạo v4 |

## 2. Danh sách ứng viên ban đầu từ chính donor product (đã đối chiếu tên thư mục, CHƯA đối chiếu manifest)

**Ứng viên gỡ / không tích hợp theo mặc định, sau phân tích phụ thuộc:**
- Bộ gõ CN: `data-app/BaiduIME`, `data-app/iFlytekIME`, `app/SogouIME` (phải có IME thay thế dùng tốt tiếng Việt trước).
- Kho ứng dụng/đề xuất CN: `app/MIUISuperMarket`; `data-app/HyperGalleryPluginCn` (cần kiểm phụ thuộc gallery/album).
- Trợ lý và dịch vụ CN: `data-app/MIUIXiaoAiSpeechEngine`, `data-app/VoiceAssistProxy`, `data-app/MIUIVirtualSim`; kiểm kỹ `priv-app/MIUIYellowPage`, `priv-app/MIUIBrowser`.
- Quảng cáo/phân tích: `app/MSA`, `app/AnalyticsCore` — ứng viên rà soát quyền và IPC; không tuyên bố xóa an toàn khi chưa chạy dependency analysis.
- Thanh toán theo CN: `app/MINextpay`, `app/PaymentService` — kiểm liên hệ NFC/SIM/trust trước khi xét bỏ.
- `priv-app/MIUIFindDeviceCN` — cần dịch vụ tìm máy quốc tế thay thế và đánh giá phụ thuộc trước khi gỡ.

**Ứng viên bắt buộc giữ chức năng / tìm bản quốc tế phù hợp**, KHÔNG được xóa bừa: `priv-app/MIUISecurityCenter`, `app/MIUIThemeManager`, `app/MIUISecurityAdd`, `app/MIUICloudService`, `app/MIUIXiaomiAccount`, `priv-app/MIUICloudBackup`, `priv-app/GmsCore`, `priv-app/GooglePlayServicesUpdater`, `priv-app/MiuiCamera`. Dịch vụ Xiaomi Account/Cloud có thể cần cho tính năng quốc tế; tên chứa `MIUI` hay có kết nối hạ tầng Xiaomi **không đủ bằng chứng** rằng nó là dịch vụ CN chỉ nên xóa.

**Giới hạn dữ liệu:** Danh sách trên dựa vào `logs/compat-lab/content/donor-product-{app,priv-app,data-app}.txt`, `content-review.md`, `test-images-v2-report.md`. Tên là **thư mục đóng gói**, chưa xác minh `applicationId`, chữ ký, thành phần nền, hay các app ở `system`/`system_ext`/`mi_ext`. Cần ưu tiên kiểm kê sâu trước khi gỡ.

## 3. Trình tự triển khai an toàn trên PC

1. **Inventory gói toàn ROM:** đọc tất cả APK/APEX ở `system`/`system_ext`/`product`/`mi_ext` và các gói stock munch để đối chiếu. Đối với từng candidate, lấy `packageName`, `versionCode`, `targetSdk`, quyền, services/providers/receivers, `sharedUserId`, ký và trùng package. Xác minh Play Store/GSF ở mọi phân vùng.
2. **Ma trận phụ thuộc:** quét framework XML, `etc/permissions`, `etc/sysconfig`, `privapp-permissions`, `init*.rc`, `build.prop`, `overlay`, tham chiếu DEX/class/native library và gói ký chung. Phân loại KEEP / REPLACE / REMOVE-LATER / UNKNOWN; default UNKNOWN = KEEP.
3. **Đa ngôn ngữ:** lập ma trận coverage `vi` cho toàn bộ app giao diện; tìm nguồn ứng dụng quốc tế cùng kiến trúc phù hợp Android 17, xác minh chữ ký/privileged/signature permissions, không thay mù. Rà chuỗi XML và resource fallback, sau đó kiểm giao diện thực.
4. **GMS và cấu hình quốc tế:** xác nhận/cân chỉnh Google packages và `permissions`/overlay/locale/vùng VN. Không tuyên bố Play Integrity/Wallet/banking PASS chỉ vì có Play Store.
5. **Bản dựng product v4 thử nghiệm:** chỉ khi qua dependency preflight, tạo overlay thay thế riêng và danh sách gỡ có thể hoàn tác, giữ nguyên `product` v2/v3 và firmware gốc. Tách nhóm thay đổi để truy nguyên bootloop.
6. **Nghiệm thu trên máy:** chỉ khi các blocker boot/AVB/kernel/SELinux đã có phương án, có sao lưu/khôi phục và người dùng đồng ý cụ thể; không flash tự động.

## 4. Hiện trạng nền kỹ thuật

**CP-0243 (2026-11-21):** Đã triển khai giai đoạn nguồn: quét 745 file APK từ donor/stock (393+352), xác định 743 package identities (648 `aapt`, 72 `aapt2`, 23 parser nhị phân; 2 file mi_ext không phải ZIP), kiểm 13 APK vendor gốc, 0 ODM. Ma trận `logs/compat-lab/globalization-triage-v1.md`: 21 ứng viên ứng dụng/dịch vụ CN để xem xét nhưng **chưa gỡ/thay một APK nào**. Bản donor có Play Store `com.android.vending` và GSF `com.google.android.gsf`, nhưng không tìm thấy base `com.google.android.gms` trong 393 APK donor. NikGapps Core Android17 ARM64 từ nguồn chính thức đã tải ở khu nghiên cứu, SHA256 trùng bản công bố; năm module ZIP và sáu APK được kiểm chữ ký, có gói `com.google.android.gms`, **chưa đưa vào ROM hay chạy installer**. SecurityCenter/ThemeManager donor thiếu `vi`, chữ ký và shared UID Xiaomi cần giữ đúng. `qa-gates.js`: **62 gates, BLOCKED, 8 release blockers**, gồm điều kiện nghiêm ngặt phải đạt tiếng Việt/app quốc tế và gỡ bloat CN an toàn.

Image đang giữ nguyên: `system/system_ext` thử nghiệm v1, `product` v3 **và v2 vẫn lưu**, `mi_ext` v2, kernel Image thử 4.19.325. `super` dự tính ~7.024/8.496 GiB. Chưa có `boot.img`, `product` v4 hay thử boot, toàn bộ `not flashable`.

**Quy tắc sản phẩm:** Đạt tính năng quốc tế **không được đánh đổi khả năng khởi động, bảo mật và chức năng phần cứng**. Không dùng cách xóa hàng loạt hoặc vô hiệu hóa SELinux/AVB để ép đạt tiêu chí quốc tế hóa. Tách mục tiêu Xiaomi.eu-like khỏi việc sao chép bản phân phối Xiaomi.eu.
