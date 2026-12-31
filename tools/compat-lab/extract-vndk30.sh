#!/usr/bin/env bash
set -euo pipefail
# Extract VNDK 30 APEX from verified KiProject system_ext EROFS, read-only reference.
src=/rom/system_ext_a.img
dst=/out/com.android.vndk.v30.apex
if [[ -e "$dst" ]]; then echo "Refusing overwrite: $dst"; exit 4; fi
mkdir -p /tmp/extracted
fsck.erofs --no-preserve --extract=/tmp/extracted "$src" >/tmp/erofs-fsck.stdout 2>/tmp/erofs-fsck.stderr
f=/tmp/extracted/apex/com.android.vndk.v30.apex
test -f "$f"
bytes=$(stat -c %s "$f")
if [[ "$bytes" != 114737152 ]]; then echo "Unexpected APEX size $bytes"; exit 5; fi
cp --no-preserve=all "$f" "$dst"
sha256sum "$dst"
python3 - "$dst" <<'PY'
import zipfile, sys, json
p=sys.argv[1]
with zipfile.ZipFile(p) as z:
 entries=[{"name":x.filename,"size":x.file_size} for x in z.infolist()]
 print(json.dumps({"zipEntries":entries[:35],"totalEntries":len(entries)},indent=2))
PY
echo "APEX extraction PASS; source EROFS filesystem also checked"
