# Original and donor scheduling CAPEX â€” offline VINTF inspection

**NOT a checkvintf, linker, APEX activation or boot PASS. No firmware/device changes.**

- Donor Xiaomi17 Android17: `work/compat-lab/donor-system-full/system/apex/com.android.scheduling.capex`, SHA256 `
edef94cb727bd30ed644062eaaf86cdae2991dc17b1701fb787ab920cd98c507
`.
- Stock munch Android14: `work/compat-lab/stock-system-full/system/apex/com.android.scheduling.capex`, SHA256 `
cf3c7be210c565f3660934264271e1e0ff3f42c52a2bedbb15e01e4896c85175
`.
- Both sources are CAPEX ZIP archives containing a ZIP `original_apex` member, nested `apex_payload.img` with ext4 magic `53ef` at offset 1080.
- Inspected both original payloads in ephemeral Linux Docker (Python zipfile read-only, temp image in container, debugfs 1.47.0 read-only). In **both** cases, `debugfs -R "ls -p /etc/vintf"` had empty stdout and stderr `/etc/vintf: File not found by ext2_lookup`. Note debugfs exits 0 even for absent paths, so absence is based on stderr, not return code.
- In both cases `/etc` listed `classpaths/` and `sdkinfo.pb`, and no VINTF directory. This does not supply the outstanding `android.frameworks.schedulerservice@1.0` framework manifest.
- This conclusion applies ONLY to these two scheduling APEX payloads. Other compressed/donor APEX packages and ODM/SKU/runtime integration still require a full source-compatible inventory.
- For upstream source archive signatures and component-level checks see `logs/compat-lab/apex-odm-source-inventory.json`. Original APEX/CAPEX packages and staged VINTF 86 inputs were not modified.
