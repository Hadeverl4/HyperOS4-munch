#!/usr/bin/env python3
"""M4 P3 inventory: what the project changed in product v18 (device) relative to the CN donor product. Read-only.
Container hyperos4-imgbuild:local --network none: /cn/product.img (ro), /v18/product.manifest-after.json (ro), /o (out).
"""
import hashlib, json, os, subprocess, sys
r = subprocess.run(['fsck.erofs', '--extract=/tmp/cn', '/cn/product.img'], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-500:])
cn = {}
for dp, dns, fns in os.walk('/tmp/cn'):
    for n in fns:
        p = os.path.join(dp, n); rel = os.path.relpath(p, '/tmp/cn')
        if os.path.islink(p): cn[rel] = 'link:' + os.readlink(p)
        else:
            h = hashlib.sha256()
            with open(p, 'rb') as f:
                for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
            cn[rel] = h.hexdigest()
v = json.load(open('/v18/product.manifest-after.json'))
v18 = {k: ('link:' + e['link'] if 'link' in e else e['sha256']) for k, e in v.items() if 'sha256' in e or 'link' in e}
added = sorted(set(v18) - set(cn)); removed = sorted(set(cn) - set(v18))
changed = sorted(k for k in set(cn) & set(v18) if cn[k] != v18[k])
json.dump({'added': added, 'removed': removed, 'changed': changed}, open('/o/product-v18-vs-cn.json', 'w'), indent=1)
print('added', len(added), 'removed', len(removed), 'changed', len(changed))
