# M3 Q0 — Đề xuất dọn đĩa D: (CHỜ CHỦ DỰ ÁN DUYỆT, chưa xóa gì)

Ngày 2026-12-07. D: còn khoảng 30 GB trống; M3 cần khoảng 25 GB làm việc. Mọi mục dưới đây đều **tạo lại được** từ file nguồn trong `downloads/` hoặc `research/`, hoặc đã có bản mới thay thế. **KHÔNG** đụng: `downloads/`, `work/m3-backup/` (backup máy, EFS), bộ M4 v1-gl, bộ quay lui M2.8 (system-v2, system_ext-v8, product-v18, mi_ext-v4), `work/munch/partitions/vendor_a.img` + `odm_a.img`, `work/reference-ki/partitions/vendor_a.img` + `mi_ext_a.img` + `images/` (quay lui về trạng thái KiProject đang trên máy), `work/pudding/partitions/system.img` (nguồn lớp 32-bit CN), các overlay và patchset đang dùng.

## Nhóm A — file trên D: (khoảng 22 GB)

| Mục | Dung lượng | Vì sao xóa được |
|---|---:|---|
| `work/reference-ki/super.img.zst` | 4.8 GB | Tạo lại từ `research/kiproject-HOS4-port-hongkong.zip`; các phân vùng cần dùng đã được giải nén |
| `work/munch/partitions/product_a.img`, `system_a.img`, `system_ext_a.img` | 5.1 GB | Phần trên của ROM gốc munch: M3 chỉ cần vendor và odm; tạo lại từ `downloads/munch_images_OS1.0.15.0…tgz` |
| `work/pudding/partitions/product.img`, `mi_ext.img` | 4.3 GB | Bản CN: M4 dùng Global; so sánh P3 đã lưu ở `product-v18-vs-cn.json`; tạo lại từ zip CN trong `downloads/` |
| `work/compat-lab/m12-stock-vendor-source/vendor_a.img` | 1.1 GB | **Trùng byte** với `work/munch/partitions/vendor_a.img` (SHA256 8c2e52e2…) |
| `work/compat-lab/test-images-v1/out/` | 1.7 GB | system/system_ext hybrid thế hệ 1, đã thay thế; **giữ** `overlay-system*` (system-v1-gl dùng) |
| `work/compat-lab/system_ext-v6/`, `system_ext-v7/` | 1.75 GB | Đã có system_ext v8 trên máy và trong bộ quay lui |
| `product-v3h`, `product-v19`, `product-v20`, `candidate-flash-v2`, `firststage-m2`, `test-images-v2`, `mi_ext-v3`, `patchset-v1`, `system_ext-v3` | khoảng 1.6 GB | Thử nghiệm M1/M2 đã qua, có bản mới hơn |
| `kernel-build-v1..v3`, `bootlab-v1`, `firststage-m3` | khoảng 0.3 GB | Kernel cũ; giữ v4, v5 và m3-bootlab-v1/v2 |

## Nhóm B — trong Docker (volume `hyperos4-ksrc`, khoảng 21 GB, thu hồi được sau khi nén vhdx)

| Mục | Dung lượng | Vì sao |
|---|---:|---|
| `/k/out`, `/k/out-v2`, `/k/out-v3`, `/k/out-v4` | 19 GB | Thư mục build của kernel cũ; giữ `out-v5` (kernel v5 là nền Q1) |
| `/k/bsrc`, `/k/bsrc-v2` | 2.4 GB | Bản sao mã nguồn cho build cũ; giữ `src`, `bsrc-v5` |

Sau khi xóa nhóm B phải nén lại `D:\DockerData\disk\docker_data.vhdx` (Docker tắt vài phút, cần bấm Yes ở hộp UAC) thì D: mới có thêm chỗ trống.

**Dự kiến:** D: từ khoảng 30 GB lên khoảng **70 GB** trống.
