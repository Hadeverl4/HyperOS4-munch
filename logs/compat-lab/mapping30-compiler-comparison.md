# SELinux30 stock munch vs KiProject mappings on Xiaomi17 Android17 platform

Both use the same donor platform and munch China vendor CIL sources. Only mappings from system/system_ext/product differ.

| Test | Stock munch 30.0 mappings | KiProject modified 30.0 mappings |
|---|---:|---:|
| Strict secilc3.11 | FAIL | FAIL |
| Number of neverallow diagnostics | 314 | 316 |
| Linker with -N (neverallow verification disabled) | PASS | PASS |

- Common normalized compiler diagnostics: 302
- Stock-only diagnostics: 12
- KiProject-only diagnostics: 14

## Examples unique to stock
- (neverallow base_typeattr_269_30_0 base_typeattr_270_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint)))
- (neverallow base_typeattr_200_30_0 apk_private_tmp_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir)))
- (neverallow base_typeattr_200_30_0 apk_private_tmp_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint)))
- (neverallow base_typeattr_200_30_0 apk_tmp_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir)))
- (neverallow base_typeattr_200_30_0 apk_tmp_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint)))
- (neverallow base_typeattr_198_30_0 apk_private_tmp_file_30_0 (dir (write create setattr relabelfrom relabelto append unlink link rename)))
- (neverallow base_typeattr_198_30_0 apk_private_tmp_file_30_0 (file (write create setattr relabelfrom relabelto append unlink link rename)))

## Examples unique to KiProject
- (neverallow fs_type file_type (filesystem (associate)))
- (neverallow base_typeattr_297_30_0 vendor_file_30_0 (file (write create setattr relabelfrom append unlink link rename execute open execute_no_trans)))
- (neverallow base_typeattr_269_30_0 base_typeattr_270_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint)))
- (neverallow domain device_30_0 (chr_file (read write open)))
- (neverallow base_typeattr_200_30_0 apk_private_tmp_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir)))
- (neverallow base_typeattr_200_30_0 apk_private_tmp_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint)))
- (neverallow base_typeattr_200_30_0 apk_tmp_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir)))

## Interpretation
Neither source resolves strict neverallow failures, and -N only verifies that a binary can be linked without neverallow checks. Different typeattribute mapping declarations can affect both security and functionality; choose mappings only after complete policy review.

No ROM image/phone changed. This is a nonflashable offline test.
