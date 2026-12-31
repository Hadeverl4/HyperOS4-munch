import sys, zipfile, os, hashlib
img, target, out = sys.argv[1], sys.argv[2], sys.argv[3]
size = os.path.getsize(img)
sha = hashlib.sha256(open(img, 'rb').read()).hexdigest()
script = f'''#!/system/bin/sh
# HyperOS4-munch: write one logical partition image from TWRP (recovery context).
OUTFD=/proc/self/fd/$2
ZIP="$3"
ui() {{ echo "ui_print $1" >> $OUTFD; echo "ui_print" >> $OUTFD; }}
T=/dev/block/mapper/{target}
[ -b $T ] || {{ ui "missing $T"; exit 1; }}
sz=$(blockdev --getsize64 $T)
[ "$sz" = "{size}" ] || {{ ui "size mismatch: $sz, want {size}"; exit 1; }}
ui "writing {target} ({size} bytes)"
unzip -p "$ZIP" payload.img | dd of=$T bs=4194304 || {{ ui "write failed"; exit 1; }}
sync
got=$(sha256sum $T | cut -d' ' -f1)
[ "$got" = "{sha}" ] || {{ ui "hash mismatch $got"; exit 1; }}
ui "{target} OK sha256 verified"
exit 0
'''
os.makedirs(os.path.dirname(out), exist_ok=True)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED, allowZip64=True) as z:
    z.writestr('META-INF/com/google/android/update-binary', script.replace('\r\n', '\n'))
    z.writestr('META-INF/com/google/android/updater-script', '# dummy\n')
    z.write(img, 'payload.img')
print(out, os.path.getsize(out), 'payload', size, sha)
