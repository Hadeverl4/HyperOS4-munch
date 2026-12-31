#!/usr/bin/env python3
"""Read-only: pull bin/netbpfload out of the donor com.android.tethering APEX
payload (in a container tmp dir) and print its kernel-requirement strings."""
import hashlib, io, json, os, re, subprocess, sys, tempfile, zipfile
src = sys.argv[1]
z = zipfile.ZipFile(src)
if 'original_apex' in z.namelist():
    z = zipfile.ZipFile(io.BytesIO(z.read('original_apex')))
payload = z.read('apex_payload.img')
with tempfile.TemporaryDirectory() as t:
    img = os.path.join(t, 'p.img'); open(img, 'wb').write(payload)
    out = os.path.join(t, 'netbpfload')
    if payload[1024:1028] == bytes.fromhex('e2e1f5e0'):
        subprocess.run(['fsck.erofs', '--extract=' + os.path.join(t, 'x'), img], check=True, capture_output=True)
        out = os.path.join(t, 'x', 'bin', 'netbpfload'); fs = 'erofs'
    else:
        subprocess.run(['debugfs', '-R', 'dump /bin/netbpfload ' + out, img], check=True, capture_output=True); fs = 'ext4'
    data = open(out, 'rb').read()
strings = sorted(set(m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{8,}', data)
                     if re.search(rb'requires? (kernel|\d)|Unsupported kernel|only supports LTS|64 bit kernel', m.group())))
print(json.dumps({'apex': os.path.basename(src), 'apexSha256': hashlib.sha256(open(src, 'rb').read()).hexdigest(),
                  'payloadFs': fs, 'netbpfloadBytes': len(data), 'netbpfloadSha256': hashlib.sha256(data).hexdigest(),
                  'kernelRequirementStrings': strings}, indent=1))
