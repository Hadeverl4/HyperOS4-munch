# AVB / vbmeta: hiện trạng và phương án — 2026-11-20

**Chỉ là thiết kế trên giấy. Không tạo, không ký, không sửa file vbmeta nào; không thao tác lên điện thoại. Mọi thay đổi vbmeta trên máy là thao tác ảnh hưởng bảo mật và khả năng khởi động, cần đồng ý riêng và kế hoạch sao lưu/khôi phục.**

## 1. Hiện trạng (đọc bằng `avbtool info_image` của AOSP; kết quả gốc trong `logs/compat-lab/avb/`)

### ROM gốc munch

| Thành phần | Nội dung |
|---|---|
| `vbmeta.img` | `SHA256_RSA2048`, khóa công khai sha1 `b2a02f1e…bc84`, `Flags: 0`. Mô tả hash cho `boot`, `dtbo`, `vendor_boot`; hashtree cho `vendor`, `odm`, `mi_ext`; chuỗi tới `vbmeta_system` (rollback index location 2) |
| `vbmeta_system.img` | cùng khóa, `Flags: 0`, `Rollback Index: 1740787200`. Hashtree cho `system`, `system_ext`, `product` |
| `boot.img`, `vendor_boot.img`, `dtbo.img` | có footer AVB (hash, `Algorithm: NONE`), được `vbmeta` chính xác nhận |

`fstab` của vendor khớp với cấu trúc này: `system`/`system_ext`/`product` dùng `avb=vbmeta_system`; `vendor`/`odm` dùng `avb`; `mi_ext` dùng `avb=vbmeta`.

### ROM tham chiếu KiProject

`vbmeta.img` và `vbmeta_system.img` đều là bản rỗng: `Algorithm: NONE`, `Flags: 3` (tắt hashtree + tắt xác minh), không có mô tả phân vùng nào.

## 2. Hệ quả với bộ image thử nghiệm

Trong bộ thử nghiệm, những phần **khác bản gốc** là: `system`, `system_ext`, `product`, `mi_ext` (đổi nội dung), và — nếu theo hướng kernel mới — `boot` (kernel khác), có thể cả `dtbo`. Tất cả đều nằm dưới chuỗi xác minh của `vbmeta`/`vbmeta_system` gốc, nên với vbmeta gốc (`Flags: 0`) thì:

- bootloader từ chối `boot`/`dtbo` có hash khác (khi máy khóa), hoặc
- `init` giai đoạn đầu không dựng được dm-verity cho `system`/`system_ext`/`product`/`mi_ext` vì hashtree không khớp.

Không có khóa riêng của Xiaomi nên không thể ký lại bằng khóa gốc.

## 3. Các phương án

| Phương án | Cách làm | Ưu | Nhược |
|---|---|---|---|
| **1. vbmeta tắt xác minh** (cách KiProject và hầu hết ROM tùy biến dùng) | `vbmeta` và `vbmeta_system` rỗng, `Flags: 3` | Đơn giản; không phụ thuộc khóa; `fstab` giữ nguyên (cờ `avb` bị bỏ qua khi xác minh tắt) | Mất toàn bộ Verified Boot và dm-verity: sửa đổi phân vùng không bị phát hiện; chỉ dùng được khi bootloader đã mở khóa |
| 2. Ký lại bằng khóa tự tạo | Tạo hashtree/hash mới cho mọi phân vùng, ký `vbmeta` bằng khóa riêng | Giữ dm-verity (phát hiện hỏng dữ liệu) | Bootloader Xiaomi không cho nạp khóa người dùng → vẫn ở trạng thái "mở khóa"; phức tạp hơn nhiều; phải quản lý khóa |
| 3. Giữ vbmeta gốc | Không đổi gì | — | Không khả thi: mọi phân vùng đã đổi đều sai hash |

Đề xuất khi (và chỉ khi) tới bước thử trên máy: **phương án 1**, vì nó là cách duy nhất chắc chắn tương thích với bootloader đã mở khóa của Xiaomi, và đã có tiền lệ ở ROM tham chiếu. Cần nói rõ đánh đổi: máy mất bảo vệ Verified Boot; các ứng dụng kiểm tra tính toàn vẹn (ngân hàng, ví, Play Integrity) có thể từ chối — dự án không cam kết những thứ này.

## 4. Điều kiện tiên quyết và điểm chưa biết

- Bootloader phải đang **mở khóa** (trạng thái hiện tại của máy chưa được kiểm; việc mở khóa xóa dữ liệu và là quyết định của người dùng).
- Chống hạ cấp: `vbmeta_system` gốc có rollback index `1740787200`. Với bootloader mở khóa, chỉ số này thường không được thực thi, nhưng chưa kiểm trên munch.
- `vendor`, `odm` giữ nguyên bản gốc: với `Flags: 3` chúng cũng không còn được dm-verity bảo vệ.
- Footer AVB trên `boot`/`vendor_boot`/`dtbo`: nếu đóng gói `boot` mới thì footer hash phải tạo lại hoặc bỏ; chưa quyết.
- Nếu sau này muốn quay về ROM gốc: cần đủ bộ `vbmeta`, `vbmeta_system`, `boot`, `dtbo`, `vendor_boot`, `super` gốc — hiện đều có trong `work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/` (đã kiểm MD5 gói nguồn ở các checkpoint đầu).
