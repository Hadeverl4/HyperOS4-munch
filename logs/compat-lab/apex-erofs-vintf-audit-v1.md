# Donor EROFS APEX VINTF inspection

Offline extracted payload only; not an APEX activation or Android 17 VINTF check.

- com.android.runtime.apex: fsck.erofs --extract exit 0, 21 regular files; NO_ETC_VINTF; 0 VINTF XML; source SHA256 021646695ba127260ea9cc96df6c924edfeb86ba783781a9cc276db232443fc4
- com.android.virt.apex: fsck.erofs --extract exit 0, 40 regular files; FOUND_XML; 1 VINTF XML; source SHA256 aebf8a999aed5e0da6eb5fba1f35db28d1d804499c3994b9ce7439911f927df4
  - etc/vintf/virtualizationservice.xml SHA256 24fe8c0384583e2ba1cde204ac9083699650ebcd7199884c81cd1b30ce525d76

Only two omitted donor EROFS files were inspected here. Combined with the 71 ext4 results in V1, this completes the source-only 73-package system/system_ext APEX payload inventory.
It cannot account for vendor/product APEX, OEM SKU variants, updated APEX overrides or dynamic apexd_host activation.
No official checkvintf, source-policy CTS, HAL registration, linker, ROM build, or device operation was performed.
