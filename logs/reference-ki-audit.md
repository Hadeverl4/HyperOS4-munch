# KiProject HyperOS 4 munch reference ROM — evidence and reuse review

**Reference:** `research/kiproject-HOS4-port-hongkong.zip` (5,200,420,875 bytes; 27 ZIP entries).
**Analyzed:** 2026-11-20 local. **Read-only source**, never run the contained installer or bundled binaries.
**Purpose:** Learn how an existing Android 17 → munch port addresses FCM, vendor, kernel, SELinux, and userspace compatibility. No claim that this ROM is safe to flash.

## What the ZIP asserts (self-reported, not independently validated here)

- Donor: Xiaomi 18 Pro Indonesian Global, codename "hongkong", OS4.0.2.0.XFRIDXM, Android 17 (identity only as asserted by ROM metadata).
- Target base: POCO F4/munch **Indonesia Global** OS1.0.8.0.ULMIDXM; **different** from our munch **China** OS1.0.15.0.ULMCNXM base.
- Target boot: KiKernel v1.6, Linux 4.19.325, with KSU+SUSFS and default overclock/undervolt.
- Claimed compatibility work: 32-bit native libraries & dual-ABI runtime, VNDK v30, `30.0.cil` SELinux mappings in system/system_ext/product, HIDL+AIDL IMS/QtiTelephony bridges, haptic patches, app/framework changes.
- Installer contains `install.sh` and recovery `update-binary` that flash `super`, `boot_a`, `vendor_boot_a`, `dtbo_a`, `vbmeta_system_a` and `vbmeta_a` sequentially. **DO NOT EXECUTE.**
- **Self-reported test coverage:** earlier versions had individual partition flashes and some functional tests; the complete recovery ZIP has `device_installer_tested=false` / `device_boot_tested=false` and has not been flashed as one package.

## What was independently verified from this local ZIP

- Central directory has 27 entries including 5 small images and a 5,084,752,847-byte stored `super.img.zst`.
- `images/boot.img`, `vendor_boot.img`, `dtbo.img`, `vbmeta.img`, `vbmeta_system.img` were extracted to `work/reference-ki/images/`; **all five** image hashes match the archive's `images/SHA256SUMS`.
- Boot image kernel extraction confirms **Linux 4.19.325-Ki-kernel-v1.6**. See `logs/reference-ki-kernel-audit.json`.
- Compressed `super.img.zst` was extracted separately. SHA256 **b36cbceca252536f21ca124b0ee67632aed5dd9790b0fd6d221dde6c8495f43a** matches `build.env` (not an independent official signature).
- Compressed super was decoded by Ubuntu zstd into a **9,126,805,504-byte raw super image**. Full raw SHA256 `6fd4f34cfefa1b9d385b7cd99b4882bac9c2e2f2edded09650a5826dd97f889e` matches the packaged manifest. Android liblp geometry, header, and tables SHA256 checks also passed.
- Actual `system_a`, `system_ext_a`, `vendor_a`, and `product_a` were extracted from this verified super. **All four** individual SHA256 hashes matched `IMAGE-PROVENANCE.json` (see `logs/reference-ki-image-hashes.json`).
- Actual EROFS directories contain `30.0.cil` under `system`, `system_ext`, and `product`; `system` and `system_ext` also have `30.0.compat.cil`. The extracted system mapping is **126,423 bytes / 2,254 lines**, not an empty placeholder.
- Actual `system_ext/apex/com.android.vndk.v30.apex` exists, with an EROFS logical file size of **114,737,152 bytes**. The current Xiaomi 17 `pudding` `system_ext` only lists VNDK v34 at this path.
- The **actual reference vendor manifest still declares `target-level=5`**, and `plat_sepolicy_vers.txt` still says `30.0`. The reference framework system VINTF matrices still list levels 7, 8, 202404, 202504, and 202604, **no explicit 5**.
- Reference vendor holds a **1,711,245-byte precompiled SELinux policy**, but full SELinux compilation, neverallow testing, and full AOSP `checkvintf` were **not independently performed** here. On-device functionality remains based on the archive's own test claims.

## Security and suitability cautions

1. This package disables FBE/metadata encryption and requires **Format Data** when migrating encrypted data, which would erase local phone data. We must not replicate this without user approval.
2. Includes KernelSU/SUSFS, CorePatch, and other signature-bypass alterations; these change device security and are **not necessary prerequisites for studying VINTF**. Do not copy automatically.
3. The installer writes core boot partitions, disables certain verified-boot protections, and depends on slot A. The complete ZIP was **not** installed/tested end-to-end according to its own manifests.
4. Custom overclock/undervolt can affect stability/thermal behavior; not appropriate to assume safe without separate hardware validation.
5. Core Android release and vendor/base differ from our project; **transfer techniques and patches only after source/behavior inspection**, not binary images from this unrelated base.
6. No donor image has been flashed onto any phone in this project. Retain the untouched reference archive.

## Compared against our Xiaomi 17 / munch sources

| Area | Our current Xiaomi 17 China donor + munch China vendor | KiProject reference (verified image inventory) | Reuse judgment |
|---|---|---|---|
| SELinux public 30.0 mapping | Missing in donor system, system_ext, product | Real `30.0.cil` in all 3 partitions; `30.0.compat.cil` in system and system_ext | Strong **template candidate**, requires audit and policy compilation |
| VNDK 30 APEX | Donor system_ext lists only VNDK 34 | `com.android.vndk.v30.apex` exists in system_ext (114,737,152 bytes) | Strong **userspace compatibility candidate**; test ABI and provenance |
| Framework FCM 5 | Not present in donor system | Not present in reference system; framework matrix still 7/8/dated | **UNRESOLVED**: do not assume successful full VINTF verification |
| Vendor FCM | `target-level=5` | `target-level=5` | Same legacy FCM level |
| Vendor SELinux version | 30.0 | 30.0 | Relevant comparison |
| Kernel | 4.19.157 stock China base | 4.19.325 custom KiKernel, KSU/SUSFS, OC/UV | Study API/kernel patches only; **do not copy root or OC/UV by default** |
| Vendor/region | OS1.0.15.0.ULMCNXM China | OS1.0.8.0.ULMIDXM Indonesia | **Different base**; cannot transplant binary images blindly |
| Encryption and security | No changes in our phone/project | FBE disabled, CorePatch/signature modifications, TWRP installer | **EXCLUDE** from default safe port |

## Next verifications

1. Audit exact reference SELinux 30.0 mapping semantics against `pudding` policy and run **secilc** in a separate test tree; presence alone does not prove policy correctness.
2. Inspect provenance, architecture, and linker/APEX requirements of VNDK 30, 32-bit runtime, and vendor HAL dependencies.
3. Acquire a known trustworthy official `checkvintf` and run complete VINTF comparisons with real kernel config; reference FCM 5 mismatch remains unproven.
4. Design a **safe separate compatibility patchset** for Xiaomi 17 -> munch using the evidence above, without copying security-bypass, no-encryption, forced-Format-Data, root, or OC/UV modifications by default.
