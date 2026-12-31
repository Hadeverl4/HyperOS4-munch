#!/usr/bin/env python3
"""M3 Q4: prove the checkvintf input tree (work/compat-lab/m3-q4/vintf-q4/p) carries exactly the VINTF files of the
built images: every staged file under system/system_ext/product/vendor/odm etc/vintf must equal (SHA256) the same path
in the image manifest, and every etc/vintf file of the image must be staged. APEX VINTF fragments are checked
indirectly: q4-manifest-delta.json must show no .apex/.apk change between v1-gl and v2-gl. Host-side, read-only.
Usage: q4-vintf-input-check.py <out.json>
"""
import hashlib, json, os, sys

CL = 'work/compat-lab'
P = CL + '/m3-q4/vintf-q4/p'
SETS = {  # staged dir -> (manifest, path prefix inside the image)
    'system': (CL + '/m3-q4/system-v2-gl/out/system-v2-gl.manifest-after.json', 'system/etc/vintf/'),
    'system_ext': (CL + '/m3-q4/system_ext-v2-gl/out/system_ext-v2-gl.manifest-after.json', 'etc/vintf/'),
    'product': (CL + '/m3-q4/product-v2-gl/out/product-v2-gl.manifest-after.json', 'etc/vintf/'),
    'vendor': (CL + '/m3-q3/vendor-q3/out/vendor-q3-v1.manifest-after.json', 'etc/vintf/'),
    'odm': (CL + '/m3-q4/inv/stock-odm.json', 'etc/vintf/'),
}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load(p):
    d = json.load(open(p))
    if 'files' in d and 'imageSha256' in d:
        return {k: v[0] for k, v in d['files'].items()}
    return {k: v['sha256'] for k, v in d.items() if 'sha256' in v}


rep, ok = {}, True
for part, (man, pre) in SETS.items():
    img = {k[len(pre):]: v for k, v in load(man).items() if k.startswith(pre)}
    root = os.path.join(P, part, 'etc', 'vintf')
    staged = {}
    if os.path.isdir(root):
        for dp, _, fns in os.walk(root):
            for n in fns:
                f = os.path.join(dp, n)
                staged[os.path.relpath(f, root).replace(os.sep, '/')] = sha(f)
    mism = sorted(k for k in staged if k in img and staged[k] != img[k])
    only_staged = sorted(k for k in staged if k not in img)
    only_img = sorted(k for k in img if k not in staged)
    good = not mism and not only_staged and not only_img
    ok &= good
    rep[part] = {'manifest': man, 'files': len(img), 'staged': len(staged), 'mismatch': mism,
                 'onlyStaged': only_staged, 'onlyInImage': only_img, 'result': 'PASS' if good else 'FAIL'}
delta = json.load(open('logs/compat-lab/m3/q4-manifest-delta.json'))
apex = {n: [p for p in delta[n]['changed'] if p.endswith(('.apex', '.apk'))] for n in ('system', 'system_ext', 'product')}
rep['apexApkChangedV1toV2'] = apex
ok &= not any(apex.values())
rep['result'] = 'PASS' if ok else 'FAIL'
json.dump(rep, open(sys.argv[1], 'w'), indent=1)
for k in SETS:
    r = rep[k]; print(k, r['result'], 'files', r['files'], 'staged', r['staged'], r['mismatch'][:3], r['onlyStaged'][:3], r['onlyInImage'][:3])
print('apex/apk changed v1->v2:', apex)
print('VINTF_INPUT', rep['result'])
