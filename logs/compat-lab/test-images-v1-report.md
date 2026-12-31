# Image thử nghiệm v1 trên PC — 2026-11-20

**KHÔNG ĐƯỢC FLASH. Đây là image thử nghiệm chưa ký, chưa từng khởi động, dựng để kiểm tra tĩnh trên PC. Không có `super.img`, không có vbmeta, không có script cài đặt. Điện thoại không bị đụng tới.**

## 1. Đã dựng gì

Thư mục: `work/compat-lab/test-images-v1/out/`. Cấu hình theo lựa chọn của người dùng: kernel gốc 4.19.157, giữ `product`/`mi_ext` của donor.

| Image | Nguồn | Thay đổi | Kích thước | SHA256 |
|---|---|---|---|---|
| `system.img` | `work/pudding/partitions/system.img` | +3 file, thay 1 file | 958.926.848 | `68b5a27a0fb3412eac58009f12745c5e50002223a9982c4d57717537754c90a7` |
| `system_ext.img` | `work/pudding/partitions/system_ext.img` | +3 file, thay 1 file | 854.237.184 | `274cf0f5f99ce60bd3858bd46cdcff0a7b078b23ff21bc3f0381829455ce3fd0` |

File được thêm/thay (nhãn SELinux, chủ sở hữu, quyền lấy từ file cùng thư mục):

- `system`: thêm `system/etc/vintf/compatibility_matrix.5.xml`, `system/etc/selinux/mapping/30.0.cil`, `30.0.compat.cil`; thay `system/etc/vintf/compatibility_matrix.device.xml`.
- `system_ext`: thêm `etc/selinux/mapping/30.0.cil`, `30.0.compat.cil`, `apex/com.android.vndk.v30.apex`; thay `etc/vintf/manifest.xml`.

Các phân vùng còn lại dùng nguyên bản, không dựng lại: `product.img`, `mi_ext.img` (donor); `vendor_a.img`, `odm_a.img` (munch). `product` không cần mapping 30.0: lệnh biên dịch của `init` vẫn đạt khi thiếu nó.

## 2. Cách dựng và kiểm tra tính nguyên vẹn

`tools/compat-lab/imgbuild/rebuild.py`, chạy trong container `hyperos4-imgbuild:local` (erofs-utils 1.9.4), không mạng, image nguồn gắn chỉ-đọc:

1. `fsck.erofs --extract --xattrs --preserve` image gốc.
2. Ghi lại mọi inode (kiểu, quyền, uid/gid, xattr, SHA256).
3. Chép file overlay.
4. `mkfs.erofs -zlz4hc -b4096 -T 1230768000 -U <UUID gốc> -E ^xattr-name-filter`.
5. `fsck.erofs` image mới, giải nén lại và so từng inode.

Kết quả so sánh: `system` 4.791/4.791 inode gốc giống hệt, `system_ext` 3.698/3.698; **0 khác biệt ngoài các file overlay**. Tập tính năng EROFS của image mới (`sb_csum mtime` + `lz4_0padding`) trùng với `system_a` gốc của munch. Chi tiết: `out/*.report.json`, `out/*.manifest-before.json`, `out/*.manifest-after.json`.

## 3. Chạy lại các cổng trên chính image đã dựng

File VINTF/SELinux/APEX được trích lại từ image đã dựng (`work/compat-lab/test-images-v1/from-images/`, `apex-stage/`), không lấy từ thư mục patchset.

| Kiểm tra | Kết quả | Log |
|---|---|---|
| `checkvintf` AOSP android17 (system + system_ext từ image mới, product donor, vendor/odm munch, `/apex` 41 module, kernel 4.19.157) | **COMPATIBLE**, exit 0 | `logs/compat-lab/checkvintf-a17/run-test-images-v1.txt` |
| Biên dịch policy theo đúng lệnh của `init` (secilc AOSP android17) | **exit 0** | `logs/compat-lab/secilc-a17/init-test-images-v1.txt` |
| Chẩn đoán neverallow (init không chạy) | 316 mục (ROM gốc: 203) | cùng log |

## 4. Bố cục `super` (chỉ tính dung lượng, không tạo `super.img`)

| Phân vùng | Byte | So với gốc munch |
|---|---|---|
| `system_a` | 958.926.848 | +258.199.552 |
| `system_ext_a` | 854.237.184 | +279.293.952 |
| `product_a` | 4.379.701.248 | +217.911.296 |
| `mi_ext_a` | 171.528.192 | +171.364.352 |
| `vendor_a` | 1.127.686.144 | 0 |
| `odm_a` | 134.217.728 | 0 |

Tổng 7,103 GiB; giới hạn nhóm `qti_dynamic_partitions_a` 8,496 GiB; còn dư 1,392 GiB → **vừa**. `fstab` của vendor munch đã có sẵn `mi_ext` là phân vùng logic. Chi tiết: `logs/compat-lab/test-images-v1-super-layout.json`.

## 5. Chưa giải quyết — lý do vẫn BLOCKED

- **AVB**: `fstab` munch gắn `system`/`system_ext`/`product` với `avb=vbmeta_system`. Image đã sửa không khớp chuỗi vbmeta gốc; chưa quyết cách xử lý, chưa ký gì.
- **Kernel 4.19.157 với userspace Android 17**: FCM5 chỉ nói cấu hình kernel khớp ma trận của Android 11. Chưa có bằng chứng `init`, `apexd`, BPF, cgroup… của Android 17 chạy được trên 4.19. KiProject dùng kernel tùy biến 4.19.325.
- **Trình điều khiển EROFS của kernel 4.19.157** đọc được image do mkfs.erofs 1.9.4 tạo hay không: cờ tính năng trùng bản gốc nhưng chưa thử mount bằng kernel đó.
- **Lúc chạy**: quyền SELinux bị từ chối, kích hoạt APEX, linker namespace cho VNDK30, đăng ký HAL — đều chưa có dữ liệu.
- **Chưa xử lý nội dung**: `product`/`mi_ext` của donor (app, overlay, cấu hình cho Xiaomi 17) dùng nguyên bản; chưa quốc tế hóa, chưa gỡ bloat, chưa kiểm thuộc tính thiết bị (`build.prop`) cho munch.
- Mọi thao tác flash vẫn cần sự đồng ý riêng và kế hoạch sao lưu/khôi phục.
