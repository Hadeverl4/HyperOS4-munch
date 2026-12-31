# Gỡ ứng dụng CN — đợt 1 (2026-11-24)

**Chỉ làm trên PC. `product` v7 chưa chạy trên máy nào.**

## 1. Tiêu chí chọn

Chỉ gỡ ứng dụng thỏa **tất cả** các điều sau:

1. Nằm trong danh sách "gỡ được" do chính Xiaomi khai báo (`product/etc/removable_apk_info.xml`) và đặt ở `product/data-app/` — tức người dùng ROM gốc vốn được phép gỡ, nên hệ thống phải chạy được khi thiếu chúng.
2. Không có trong ROM Global chính thức của Xiaomi 17 (`OS4.0.3.0.XPCMIXM`, 390 tên gói đã quét).
3. Không phải ứng dụng đặc quyền, không dùng `sharedUserId`.
4. Là dịch vụ riêng thị trường Trung Quốc, không phải công cụ dùng hằng ngày.

## 2. Đã gỡ (8 thư mục, giảm 242.839.552 byte)

| Thư mục | Gói | Là gì |
|---|---|---|
| `data-app/wps-lite` | `cn.wps.moffice_eng.xiaomi.lite` | WPS Office bản CN |
| `data-app/BaiduIME` | `com.baidu.input_mi` | bàn phím Baidu |
| `data-app/iFlytekIME` | `com.iflytek.inputmethod.miui` | bàn phím iFlytek |
| `data-app/MIUIVirtualSim` | `com.miui.virtualsim` | SIM ảo chuyển vùng CN |
| `data-app/VoiceAssistProxy` | `com.miui.voiceassistProxy` | cầu nối trợ lý Xiao AI |
| `data-app/MIUIXiaoAiSpeechEngine` | `com.xiaomi.mibrain.speech` | bộ máy giọng nói Xiao AI |
| `data-app/OS4VipAccount` | `com.xiaomi.vipaccount` | cộng đồng Xiaomi CN |
| `data-app/MIUIMiDrive` | `com.miui.newmidrive` | ổ đĩa đám mây CN |

Bàn phím còn lại: Sogou (`product/app/SogouIME`), bàn phím bảo mật MIUI, và Gboard (thêm ở `product` v5).

## 3. Kiểm tra phụ thuộc (tĩnh)

- Quét 9.219 file của donor (`logs/compat-lab/debloat-refs-v1.json`, công cụ `tools/compat-lab/debloat-refs-v1.py`): tên các gói này có xuất hiện trong `miui-framework.jar`, `miui-services.jar`, `framework-ext-res.apk` và `mi_ext/.../cust_features.xml`. Các mục trong `cust_features.xml` đã đọc trực tiếp: đều là **danh sách tên gói** (danh sách trắng theo dõi, tối ưu mạng). Các tham chiếu trong `.jar` chưa lần theo từng dòng mã.
- `removable_apk_info.xml` vẫn liệt kê đường dẫn của 8 ứng dụng đã gỡ; file này **không bị sửa**. Bằng chứng rằng cơ chế cài sẵn chịu được đường dẫn thiếu: ROM Global chính thức cũng liệt kê `/product/data-app/LogMaster_T/LogMaster_T.apk` trong khi image không có file đó.
- Overlay tiếng Việt nhắm vào gói đã gỡ chỉ đơn giản không được áp dụng.

## 4. Image

`work/compat-lab/globalization-v7/out/product.img` — 4.242.051.072 byte, SHA256 `ddc1fdbffa005004a59ec21839470ef05ab0950fe042d8639ea6fc5bed351556`. Nguồn: `product` v6 (`bd9df284…`). Công cụ `tools/compat-lab/imgbuild/rebuild-remove.py`: 2.381 → 2.365 inode (đúng 16 = 8 thư mục + 8 APK), 0 khác biệt ngoài phần gỡ, `fsck.erofs` đạt.

## 5. Cố ý CHƯA gỡ

| Ứng dụng | Lý do giữ |
|---|---|
| `SmartHome` (Mi Home), `MIService` | **có trong ROM Global** nên không đạt tiêu chí 2. Bản dựng đầu tiên đã gỡ nhầm hai gói này; cổng QA phát hiện, bản đó bị loại (CP-0552) |
| `MIUIHuanji` (Mi Mover) | dùng `sharedUserId` `android.uid.backup` |
| `MIUIThemeStore`, `HyperGalleryPluginCn`, `MIGalleryLockscreen` | gắn với Chủ đề / Thư viện; chưa rõ ảnh hưởng chức năng |
| `MIUIEmail`, `XMRemoteController` (Mi Remote) | có ích cho người dùng; chờ chủ máy quyết định |
| Sogou IME, MSA (quảng cáo), AnalyticsCore, Trình duyệt, YellowPage, FindDevice CN, chợ ứng dụng, ví/thanh toán | nằm ở `app/`/`priv-app/`, không thuộc danh sách "gỡ được" của Xiaomi; cần phân tích phụ thuộc riêng (đợt 2) |

## 6. Giới hạn

Chưa có bằng chứng chạy thật. Chưa tìm được giá trị bàn phím mặc định của ROM CN; nếu mặc định là Baidu/iFlytek thì hệ thống sẽ phải tự chọn bàn phím khác (hành vi chuẩn của Android, chưa kiểm trên bản này).
