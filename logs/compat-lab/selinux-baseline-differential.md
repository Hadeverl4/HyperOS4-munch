# SELinux strict diagnostic comparison against original munch stock

**A host diagnostic, NOT a build/CTS neverallow security PASS or FAIL.**

| CIL mixture | Strict diagnostic blocks | Unique exact neverallow expressions |
|---|---:|---:|
| stock | 203 | 203 |
| donor-stock | 314 | 313 |
| donor-ki | 316 | 314 |

| Comparison | Shared exact unique rules | Test-only unique rules | Diagnostic blocks on test-only rules |
|---|---:|---:|---:|
| donor-stock vs stock | 87 | 226 | 227 |
| donor-ki vs stock | 87 | 227 | 229 |

## Interpretation

- Stock munch itself triggers 203 strict diagnostics when its prebuilt CIL is compiled with our ad hoc strict settings.
- The 314/316 totals in Android17 mixed combinations therefore cannot all be labeled as new port-specific vulnerabilities.
- AOSP build policy may select secilc -N when linking cross-version Treble policies, with separate source-policy neverallow checks; the optional -N pass here is not a security or boot PASS.
- The exact-expression difference below is conservative and affected by type attribute renaming across platform levels.

## Only-in-test neverallow expression origin (vs native munch control)

### donor-stock
- Legacy vendor versioned public policy: 36 blocks
- Android17 product: 1 blocks
- Android17 system_ext: 5 blocks
- Android17 platform: 185 blocks

| Expression | Blocks | Origin |
|---|---:|---|
| (neverallow base_typeattr_223_30_0 exported3_default_prop_30_0 (property_service (set))) | 2 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_534_30_0 vold_metadata_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_532_30_0 vold_metadata_file_30_0 (file (ioctl read write create setattr lock relabelfrom append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_309_30_0 vold_metadata_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir))) | 1 | Legacy vendor versioned public policy |
| (neverallow shell_30_0 dev_type (blk_file (ioctl read write create setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_496_30_0 adbd_prop_30_0 (property_service (set))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_223_30_0 media_variant_prop_30_0 (property_service (set))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_454_30_0 iorapd_data_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_452_30_0 iorapd_data_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_451_30_0 iorapd_service_30_0 (service_manager (add))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_445_30_0 system_data_root_file_30_0 (dir (write add_name remove_name))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_388_30_0 file_type (file (execute_no_trans))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_283_30_0 base_typeattr_284_30_0 (process (transition dyntransition))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_178_30_0 proc_30_0 (dir (mounton))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_250_30_0 base_typeattr_252_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_250_30_0 base_typeattr_251_30_0 (file (create setattr lock relabelfrom relabelto unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |

### donor-ki
- Legacy vendor versioned public policy: 36 blocks
- Android17 product: 1 blocks
- Android17 system_ext: 5 blocks
- Android17 platform: 187 blocks

| Expression | Blocks | Origin |
|---|---:|---|
| (neverallow base_typeattr_223_30_0 exported3_default_prop_30_0 (property_service (set))) | 2 | Legacy vendor versioned public policy |
| (neverallow fs_type file_type (filesystem (associate))) | 2 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_534_30_0 vold_metadata_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_532_30_0 vold_metadata_file_30_0 (file (ioctl read write create setattr lock relabelfrom append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_309_30_0 vold_metadata_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir))) | 1 | Legacy vendor versioned public policy |
| (neverallow shell_30_0 dev_type (blk_file (ioctl read write create setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_496_30_0 adbd_prop_30_0 (property_service (set))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_223_30_0 media_variant_prop_30_0 (property_service (set))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_454_30_0 iorapd_data_file_30_0 (file (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads execute_no_trans entrypoint))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_452_30_0 iorapd_data_file_30_0 (dir (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads add_name remove_name reparent search rmdir))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_451_30_0 iorapd_service_30_0 (service_manager (add))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_445_30_0 system_data_root_file_30_0 (dir (write add_name remove_name))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_388_30_0 file_type (file (execute_no_trans))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_297_30_0 vendor_file_30_0 (file (write create setattr relabelfrom append unlink link rename execute open execute_no_trans))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_283_30_0 base_typeattr_284_30_0 (process (transition dyntransition))) | 1 | Legacy vendor versioned public policy |
| (neverallow base_typeattr_178_30_0 proc_30_0 (dir (mounton))) | 1 | Legacy vendor versioned public policy |

## Next required verification

- Use full AOSP source-policy checks and CTS neverallow analysis instead of interpreting the prebuilt strict compiler as an official check.
- Keep isolated compiler and original CIL provenance for reproducible research.
- Obtain AOSP checkvintf separately and verify VINTF/HAL/kernel; this is not checked by secilc.

## Sources
- https://android.googlesource.com/platform/system/sepolicy/+/refs/heads/main/Android.bp
- https://android.googlesource.com/platform/system/sepolicy/+/refs/heads/main/build/soong/policy.go
