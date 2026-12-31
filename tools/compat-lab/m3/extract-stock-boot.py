#!/usr/bin/env python3
"""M3 Q2: extract the stock munch boot chain images from the OS1.0.15.0 fastboot tgz (read-only on downloads/).
One streaming pass over the archive; stops as soon as every wanted member is written. Records size + SHA256.
Usage: python -I extract-stock-boot.py <fastboot tgz> <outdir> [image name ...]   (default: the 5 boot chain images;
       e.g. "super.img" for Q3)
Output: <outdir>/<images> + SHA256SUMS + extract.json
"""
import hashlib, json, os, sys, tarfile

tgz, out = sys.argv[1], sys.argv[2]
WANT = sys.argv[3:] or ['boot.img', 'vendor_boot.img', 'dtbo.img', 'vbmeta.img', 'vbmeta_system.img']
os.makedirs(out, exist_ok=True)
got, seen = {}, []
with tarfile.open(tgz, 'r|gz') as t:
    for m in t:
        if not m.isfile():
            continue
        parts = m.name.split('/')
        if len(parts) >= 2 and parts[-2] == 'images':
            seen.append(parts[-1])
        base = parts[-1]
        if base in WANT and len(parts) >= 2 and parts[-2] == 'images' and base not in got:
            f = t.extractfile(m)
            h = hashlib.sha256(); n = 0
            dst = os.path.join(out, base)
            with open(dst + '.part', 'wb') as w:
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    h.update(b); w.write(b); n += len(b)
            if n != m.size:
                sys.exit('short read ' + base)
            os.replace(dst + '.part', dst)
            got[base] = {'member': m.name, 'bytes': n, 'sha256': h.hexdigest()}
            print(base, n, h.hexdigest(), flush=True)
            if len(got) == len(WANT):
                break
missing = [w for w in WANT if w not in got]
with open(os.path.join(out, 'SHA256SUMS'), 'w', newline='\n') as s:
    for k in WANT:
        if k in got:
            s.write('%s  %s\n' % (got[k]['sha256'], k))
json.dump({'source': os.path.basename(tgz), 'extracted': got, 'missing': missing,
           'imagesSeenBeforeStop': seen}, open(os.path.join(out, 'extract.json'), 'w'), indent=1)
if missing:
    sys.exit('missing: %s' % missing)
print('EXTRACT_OK', len(got))
