# Donor EROFS header audit — 2026-11-20

## Read-only result

The following images were found under `work/pudding/partitions/`. Each image's EROFS magic at byte offset 1024 was `E2-E1-F5-E0`. All superblocks report `blkszbits=12` (4096-byte filesystem blocks).

| Image | Size in bytes | EROFS magic |
|---|---:|---|
| system.img | 977,285,120 | PASS |
| system_ext.img | 816,467,968 | PASS |
| product.img | 4,379,701,248 | PASS |
| mi_ext.img | 171,528,192 | PASS |

The `payload-dumper-go.exe` process that was active in the previous session is **not running** at this audit. Its prior exit code is **unavailable** after the old process session expired; do not label the extraction as fully integrity-verified solely from image lengths and superblock magic.

## Environment

- Windows system has Node.js available.
- Docker Desktop is installed but `com.docker.service` is stopped, so no working Docker Linux engine has been verified.
- Previously observed WSL distro: `docker-desktop`; no independent Linux development distro confirmed.
- No smartphone connection or flash performed as part of this audit.

## Next required checks

1. Enable an EROFS-capable read-only userspace environment (ideally official `erofs-utils` in a working Linux container), or vet a trusted Windows-compatible extractor.
2. Use `fsck.erofs` to validate each image before relying on it for a port.
3. Inspect donor `build.prop`, `etc/vintf/compatibility_matrix*.xml`, `system/etc/vintf/`, init and SELinux declarations.
4. Extract `munch` vendor/odm partitions read-only from its known-good `super.img`; compare HAL versions, VNDK/vendor API and SELinux expectations with donor.
5. Record outcomes as PASS / FAIL / UNKNOWN, including a blocker for Android 17 framework vs Android 14 vendor. No image repacking or flash yet.
