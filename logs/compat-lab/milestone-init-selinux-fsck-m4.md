# M4 — Xác minh SELinux Android17 và FSCK first-stage (PC-only)

2026-11-22 (UTC+07).
**M4 source / static verification DONE. ROM release BLOCKED, NOT FLASHABLE.**

## SELinux source-policy replay

Không tạo mapping mới hay ghi đè patchset đã có. Dùng chính AOSP secilc Android17 từ work/compat-lab/secilc-a17/out/secilc, SHA256 30cfd9950ad048b02b86cc1ae13cff1ca221792c369c5788cd3c061b22be50d9, với 10 đầu vào CIL đã xác minh mỗi ca. Kiểm tra 2 chế độ: liên kết tương đương init dùng -N, và biên dịch nghiêm ngặt không dùng -N để ghi chẩn đoán neverallow.

| Nguồn | Init-like -N link | Policy SHA256 | Host-strict neverallow diagnostics |
|---|---|---|---:|
| Stock munch A14 | PASS | 8a00fbe8dba6e3286348b156786b0624fdc26061f4300ebd41d60ee50f4557ad | 203 |
| A17 + mapping stock 30.0 | PASS | f96e77ad1ed1b6aa37b20ccf0425530e44d545e013b21c064dc65125cb6b82de | 314 |
| A17 + KiProject mapping 30 v2 | PASS | fa14aa0bfda49baba3ba3da5c200c86bd6b39fdce1d04711e304a25fcd6c6e6e | 316 |
| A17 + existing patchset mapping 30 v4 | PASS | 68fc5a11c6030aa9c94c6366c840fe5ebccfc4ca7cce0daca3ea6055ad1dd805 | 316 |

All four output SHA, binary sizes and diagnostic counts matched existing historical logs exactly. Patchset v4 source independently passed re-derive/hash verification.

**Important:** -N is used by init-style binary link; that is NOT disabling SELinux enforcing on the device. An init-like link PASS is NOT a CTS/source-policy neverallow PASS. The stock baseline itself has 203 strict host diagnostics, so the 314/316 hybrid counts are not proof of 314/316 new defects or bootloops. Compiled policy files were confined to ephemeral Docker /tmp, no ROM touched.

Evidence: logs/compat-lab/m4-init-selinux-replay-v1.json, m4-init-selinux-replay-v1.md, historical selinux-baseline-differential.md, and patchset-v4-selinux/manifest.json.

## K40S first-stage mount /metadata FSCK

Read and decompressed original munch vendor_boot CPIO, and verified its first_stage_ramdisk/fstab.qcom is byte-identical to the stock extracted vendor/etc/fstab.qcom. True /metadata flags:

    ext4   wait,check,formattable,wrappedkey,first_stage_mount

Stock munch generic boot ramdisk has first_stage_ramdisk/system/bin/e2fsck (1,102,712 bytes, ELF ARM64) with 0 DT_NEEDED reported by readelf. Android17 generic init_boot and the research M3 CPIO have no e2fsck. The donor Android17 /system/bin/e2fsck is ARM64 with **9** direct DT_NEEDED shared libraries. It might become available after system/APEX mounts, but first-stage fs_mgr search path and ordering are UNVERIFIED; do not infer boot failure solely from absence of the older ramdisk binary.

No e2fsck was executed. No attempt to transplant stock A14 e2fsck or donor dynamic loader dependencies into M3; no source or device filesystem altered.

Evidence: logs/compat-lab/m4-firststage-fsck-provenance-v1.json and m4-firststage-fsck-provenance-v1.md.

## QA status

81 gates, 8 hard release blockers, overall BLOCKED.

- M4 A17 SELINUX30 PATCHSET V4 REPRODUCIBLE INIT LINK: PASS_BUILD_ONLY.
- M4 STRICT NEVERALLOW / SOURCE POLICY RELEASE: INCOMPATIBLE_STATIC.
- M4 FIRST-STAGE METADATA FSCK TOOL PATH / A17 ABI: INCOMPATIBLE_STATIC.

No flashable release, no OEM-signed boot, no phone operation or runtime evidence. All original M1/M2/M3 images, product versions and firmware sources preserved.

## Next milestone M5

1. Study version-pinned Android17 fs_mgr/init source for fsck tool search paths, metadata mount ordering and APEX/library availability before any e2fsck changes.
2. Investigate correct source-policy/CTS neverallow verification rather than treating host strict diagnostics or -N linking as a security PASS; review platform/vendor version30 CIL compatibility.
3. Examine target DTBO charger/JEITA/BQ2597x properties and the 26 audio early-init KOs with preserved stock safety limits.
4. Design a secure AVB trust, backup and recovery plan; device flashing and bootloader operations require separate specific permission.

**M4 milestone is source/host preflight only; device boot, Android17 first-stage mount, SELinux enforcing runtime and hardware functions remain UNKNOWN.**
