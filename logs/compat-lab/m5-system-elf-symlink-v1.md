# M5 exact A17 original EROFS compact inode symlink provenance

**Read-only Windows random seeks, no full EROFS extraction, no binaries executed.**

Pinned system-v1 SHA256 68b5a27a0fb3412eac58009f12745c5e50002223a9982c4d57717537754c90a7 (independently verified with Windows Get-FileHash).

| path | NID | inline symlink target |
|---|---:|---|
| /system/lib64/libc.so | 27331384 | /apex/com.android.runtime/lib64/bionic/libc.so |
| /system/lib64/libdl.so | 27334878 | /apex/com.android.runtime/lib64/bionic/libdl.so |
| /system/bin/linker64 | 10842620 | /apex/com.android.runtime/bin/linker64 |

The targets are original source EROFS inode bytes; APEX mount timing is not established. No AVB or device runtime claim.
