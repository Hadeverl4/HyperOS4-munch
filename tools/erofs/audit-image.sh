#!/usr/bin/env bash
set -euo pipefail
# Extract public firmware configuration for read-only VINTF/SELinux review.
# Mounted image directory MUST be read-only at /rom; output directory /out is writable.
part="${1:?partition image name required}"
label="${2:?output label required}"
[[ "$part" =~ ^[A-Za-z0-9_]+$ ]] || exit 2
[[ "$label" =~ ^[A-Za-z0-9_-]+$ ]] || exit 2
[[ -f "/rom/${part}.img" ]] || { echo "No image"; exit 3; }
mkdir -p /tmp/fs /tmp/selected /out
echo "EXTRACT_START: ${part}"
fsck.erofs --no-preserve --extract=/tmp/fs "/rom/${part}.img"
echo "FSCK_EXTRACT_PASS: ${part}"
count=0
while IFS= read -r -d '' file; do
  rel="${file#/tmp/fs/}"
  case "$rel" in
   build.prop|*/build.prop|default.prop|*/default.prop|   etc/vintf/*|*/etc/vintf/*|   etc/selinux/*|*/etc/selinux/*|   etc/init/*.rc|*/etc/init/*.rc|   etc/fstab.*|*/etc/fstab.*|   etc/permissions/*|*/etc/permissions/*)
     mkdir -p "/tmp/selected/$(dirname "$rel")"
     cp --no-preserve=all "$file" "/tmp/selected/$rel"
     count=$((count+1))
     ;;
  esac
done < <(find /tmp/fs -type f -print0)
tar -C /tmp/selected -czf "/out/${label}-audit.tar.gz" .
echo "AUDIT_FILES: $count"
echo "AUDIT_BUNDLE: /out/${label}-audit.tar.gz"
sha256sum "/out/${label}-audit.tar.gz"
tar -tzf "/out/${label}-audit.tar.gz" | head -75 || true
