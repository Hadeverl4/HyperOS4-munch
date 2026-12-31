#!/usr/bin/env python3
"""Milestone 2.5 (same checks as m22-verify.py; product v16, system_ext v4 unchanged): verify the BUILT product / system_ext images by extracting them again (read-only).
Container hyperos4-apk:local --network none:
  /p (product-v18/out, ro)  /s (system_ext-v4/out, ro)  /w (work/compat-lab, ro)  /cn/system (ro)  /tools (ro)  /out (logs)
Checks: every staged file is in the image byte-for-byte; every removal is gone; no package name appears twice in product;
every priv-app of product has its signature|privileged permissions allowlisted by the product lists of the image;
paths in removable_apk_info.xml exist; region folders are present in system_ext.
"""
import hashlib, json, os, re, subprocess, sys

def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace')

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

res = {'status': None, 'problems': [], 'notes': []}
P = '/tmp/p'; S = '/tmp/s'
for img, d in (('/p/product.img', P), ('/s/system_ext.img', S)):
    os.makedirs(d)
    r = sh('fsck.erofs', '--extract=' + d, img)
    if r.returncode: sys.exit('extract failed: ' + img + (r.stdout + r.stderr)[-400:])
    res[os.path.basename(img)] = {'bytes': os.path.getsize(img), 'sha256': sha(img)}
# staged files
n = 0
for root, base in (('/w/product-v18/overlay-product', P), ('/w/system_ext-v4/overlay', S)):
    for dp, _, fns in os.walk(root):
        for f in fns:
            a = os.path.join(dp, f); b = os.path.join(base, os.path.relpath(a, root)); n += 1
            if not os.path.isfile(b) or sha(a) != sha(b): res['problems'].append('staged file differs or missing: ' + b)
res['stagedFilesChecked'] = n
args = open('/w/product-v18/args.txt').read().split()
for r in [x for x in args if '=' not in x]:
    if os.path.lexists(os.path.join(P, r)): res['problems'].append('removal still present: ' + r)
# packages
pk = {}
for dp, _, fns in os.walk(P):
    if '/overlay' in dp: continue
    for f in fns:
        if f.endswith('.apk'):
            p = os.path.join(dp, f)
            m = re.search(r"package: name='([^']*)'", sh('aapt', 'dump', 'badging', p).stdout)
            if m: pk.setdefault(m.group(1), []).append(os.path.relpath(p, P))
dup = {k: v for k, v in pk.items() if len(v) > 1 and len({os.path.dirname(x) for x in v}) > 1}
for k, v in dup.items(): res['problems'].append('package twice in product: %s %s' % (k, v))
res['productPackages'] = len(pk)
# allowlists
lists = [os.path.join(P, 'etc/permissions', f) for f in sorted(os.listdir(P + '/etc/permissions')) if f.endswith('.xml')]
bad = []; checked = 0
for k, v in sorted(pk.items()):
    for rel in v:
        if rel.startswith('priv-app/'):
            r = sh('python3', '/tools/apktools/privapp-allowlist-check.py', '/cn/system/framework/framework-res.apk', os.path.join(P, rel), *lists); checked += 1
            if r.returncode: bad.append(r.stdout.strip().replace('\n', ' | ')[:400])
res['privAppsChecked'] = checked; res['privAppsNotFullyAllowlisted'] = bad
for b in bad: res['problems'].append('allowlist: ' + b)
# removable list
s = open(P + '/etc/removable_apk_info.xml', errors='replace').read()
stale = [x for x in re.findall(r'<item>(/product/[^<]+)</item>', s) if not os.path.isfile(P + x[len('/product'):])]
res['removableListPathsMissingInImage'] = stale
names = set(re.findall(r'<item>([a-z][\w.]+)</item>', s))
res['removableListPackagesNotInProduct'] = sorted(names - set(pk))
# regions
cust = sorted(os.listdir(S + '/etc/cust'))
res['systemExtRegionFolders'] = len(cust)
if 'vn' not in cust or 'cn' not in cust: res['problems'].append('region folders vn/cn missing')
if not os.path.isfile(P + '/media/bootanimation.zip'): res['problems'].append('bootanimation missing')
for f, want in (('overlay/MiuiFrameworkResOverlay.apk', '/w/overlays-munch-v5/out/MiuiFrameworkResOverlay.apk'), ('overlay/MiuiPermissionControllerOverlay.apk', '/w/overlays-munch-v6/out/MiuiPermissionControllerOverlay.apk'), ('overlay/MunchDeviceAndroidOverlay7.apk', '/w/overlays-munch-v7/out/MunchDeviceAndroidOverlay7.apk')):
    if not os.path.isfile(os.path.join(P, f)) or sha(os.path.join(P, f)) != sha(want): res['problems'].append('overlay not the built one: ' + f)
res['status'] = 'PASS' if not res['problems'] else 'FAIL'
json.dump(res, open('/out/m25-image-verify.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ('privAppsNotFullyAllowlisted',)}, indent=1)[:6000])
