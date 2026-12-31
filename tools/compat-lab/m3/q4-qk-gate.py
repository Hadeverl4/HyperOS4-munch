#!/usr/bin/env python3
"""M3 Q4 gate Q-K: does the M3 image set still carry bytes that only KiProject has? (host-side, read-only)

Rule: a regular file of the M3 set FAILS if its SHA256 equals a file of the KiProject reference
(work/reference-ki) AND that SHA256 is found in none of the legitimate sources:
  - official Global OS4.0.4.0 images (manifest-before of the M4 v1-gl builds: system, system_ext, product, mi_ext)
  - CN pudding system.img (source of the 822 grafted 32-bit files)
  - stock munch OS1.0.15.0 vendor_a / odm_a / system_a / system_ext_a / product_a (Android 14)
Named exceptions (owner decisions; listed in the report, never silent):
  - product priv-app/MiuiCamera/**        MiuiCamera 6.7 built by KiProject, personal use (Q1, CP-0721)
  - product pangu/system/app/XMNfcNci/**  Xiaomi-signed NFC app, unmodified, only source is the Ki image (Q4, CP-0755)

Every file is also given an origin: 'source' (same path and bytes as the image it was built from), 'legit-other'
(bytes found in another legitimate source, e.g. a grafted CN file) or 'project' (changed/added by the project;
listed one by one for review, Ki hit or not). Boot images are compared whole and by component (kernel, ramdisk, dtb).
Limits: byte equality only. A Ki file that was edited before use is not caught here; the K1-K11 provenance review
covers that. Files inside APEX/APK containers are not opened.

Usage: q4-qk-gate.py <out.json>
"""
import hashlib, json, os, sys

ROOT = 'D:/HyperOS4-munch' if os.path.isdir('D:/HyperOS4-munch') else '.'
CL = ROOT + '/work/compat-lab'
INV = CL + '/m3-q4/inv'
EXCEPT = [('product', 'priv-app/MiuiCamera/', 'MiuiCamera 6.7, owner decision Q1 (CP-0721)'),
          ('product', 'pangu/system/app/XMNfcNci/', 'XMNfcNci NFC app, owner decision Q4 (CP-0755)')]

# M3 set: name -> (built manifest, [source manifests for 'source' origin])
M3 = {
    'system': (CL + '/m3-q4/system-v2-gl/out/system-v2-gl.manifest-after.json',
               [CL + '/system-v1-gl/out/system.manifest-before.json']),
    'system_ext': (CL + '/m3-q4/system_ext-v2-gl/out/system_ext-v2-gl.manifest-after.json',
                   [CL + '/system_ext-v1-gl/out/system_ext.manifest-before.json']),
    'product': (CL + '/m3-q4/product-v2-gl/out/product-v2-gl.manifest-after.json',
                [CL + '/product-v1-gl/out/product.manifest-before.json']),
    'mi_ext': (CL + '/mi_ext-v1-gl/out/mi_ext.manifest-after.json',
               [CL + '/mi_ext-v1-gl/out/mi_ext.manifest-before.json']),
    'vendor': (CL + '/m3-q3/vendor-q3/out/vendor-q3-v1.manifest-after.json',
               [CL + '/m3-q3/vendor-q3/out/vendor-q3-v1.manifest-before.json']),
    'odm': (INV + '/stock-odm.json', [INV + '/stock-odm.json']),
}
LEGIT_INV = [INV + '/cn-system.json', INV + '/stock-odm.json', INV + '/stock-system.json', INV + '/stock-system_ext.json',
             INV + '/stock-product.json']
KI_INV = {p: INV + '/ki-%s.json' % p for p in ('system', 'system_ext', 'product', 'mi_ext', 'vendor')}
BOOT_M3 = CL + '/m3-bootlab-v3/out'
BOOT_KI = ROOT + '/work/reference-ki/images'
BOOT_STOCK = CL + '/m3-q2/stock-images'


def load(p):
    """-> {path: sha256} for regular files, from a builder manifest or an image-inventory json"""
    d = json.load(open(p))
    if 'files' in d and 'imageSha256' in d:
        return {k: v[0] for k, v in d['files'].items()}
    return {k: v['sha256'] for k, v in d.items() if 'sha256' in v}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


ki = {}  # sha -> [ki partition:path]
for part, p in KI_INV.items():
    for path, s in load(p).items():
        ki.setdefault(s, []).append('%s:%s' % (part, path))
legit = set()
for name, (_, srcs) in M3.items():
    for s in srcs:
        legit |= set(load(s).values())
for p in LEGIT_INV:
    legit |= set(load(p).values())
ki_only = set(ki) - legit

rep = {'tool': 'q4-qk-gate.py', 'rule': __doc__.split('\n\n')[1].strip(), 'kiFiles': sum(len(v) for v in ki.values()),
       'kiUniqueHashes': len(ki), 'legitHashes': len(legit), 'kiOnlyHashes': len(ki_only), 'images': {}, 'boot': {}}
fails, excepted = [], []
for name, (built, srcs) in M3.items():
    files = load(built)
    src = {}
    for s in srcs:
        src.update(load(s))
    counts = {'source': 0, 'legit-other': 0, 'project': 0}
    project, hits = [], []
    for path, s in sorted(files.items()):
        origin = 'source' if src.get(path) == s else ('legit-other' if s in legit else 'project')
        counts[origin] += 1
        kih = ki.get(s, [])
        if origin == 'project':
            project.append({'path': path, 'sha256': s, 'kiMatch': kih[:5]})
        if s in ki_only:
            e = {'image': name, 'path': path, 'sha256': s, 'kiMatch': kih[:5]}
            hits.append(e)
            why = [r for img, pre, r in EXCEPT if name == img and path.startswith(pre)]
            if why:
                e['exception'] = why[0]
            (excepted if why else fails).append(e)
    rep['images'][name] = {'manifest': os.path.relpath(built, ROOT), 'files': len(files), 'origin': counts,
                           'kiAlsoInLegit': sum(1 for s in files.values() if s in ki and s in legit),
                           'kiOnlyHits': hits, 'projectFiles': project}

# boot chain: whole images + components
# bootimg.py runs its CLI at module level: load only the definitions above 'cmd = sys.argv[1]'
_src = open(ROOT + '/tools/compat-lab/m3/bootimg.py', encoding='utf-8').read()
_ns = {}
exec(compile(_src[:_src.index(chr(10) + 'cmd = sys.argv[1]')], 'bootimg.py', 'exec'), _ns)
bi = type('bootimg', (), {'parse_boot': staticmethod(_ns['parse_boot']), 'parse_vendor': staticmethod(_ns['parse_vendor'])})


def parts(p):
    d = open(p, 'rb').read()
    out = {'whole': hashlib.sha256(d).hexdigest()}
    n = os.path.basename(p)
    if n.startswith('boot'):
        b = bi.parse_boot(d)
        out['kernel'] = hashlib.sha256(b['kernel']).hexdigest(); out['ramdisk'] = hashlib.sha256(b['ramdisk']).hexdigest()
    elif n.startswith('vendor_boot'):
        v = bi.parse_vendor(d)
        out['ramdisk'] = hashlib.sha256(v['ramdisk']).hexdigest(); out['dtb'] = hashlib.sha256(v['dtb']).hexdigest()
    return out


ki_boot = {}
for n in ('boot.img', 'vendor_boot.img', 'dtbo.img', 'vbmeta.img', 'vbmeta_system.img'):
    for k, v in parts(os.path.join(BOOT_KI, n)).items():
        ki_boot.setdefault(v, []).append('%s:%s' % (n, k))
stock_boot = set()
if os.path.isdir(BOOT_STOCK):
    for n in os.listdir(BOOT_STOCK):
        if n.endswith('.img'):
            stock_boot |= set(parts(os.path.join(BOOT_STOCK, n)).values())
for n in ('boot.img', 'vendor_boot.img', 'dtbo.img', 'vbmeta.img', 'vbmeta_system.img'):
    comp = parts(os.path.join(BOOT_M3, n))
    rep['boot'][n] = {k: {'sha256': v, 'kiMatch': ki_boot.get(v, []), 'stockMunch': v in stock_boot} for k, v in comp.items()}
    for k, v in comp.items():
        if v in ki_boot and v not in stock_boot:
            fails.append({'image': 'boot-set', 'path': '%s:%s' % (n, k), 'sha256': v, 'kiMatch': ki_boot[v]})

rep['fails'] = fails
rep['namedException'] = excepted
rep['result'] = 'PASS' if not fails else 'FAIL'
json.dump(rep, open(sys.argv[1], 'w'), indent=1)
print(json.dumps({'result': rep['result'], 'fails': len(fails), 'namedException': len(excepted),
                  'kiOnlyHashes': len(ki_only),
                  'origin': {k: v['origin'] for k, v in rep['images'].items()}}, indent=1))
for f in fails[:40]:
    print('FAIL', f['image'], f['path'], f['kiMatch'][:2])
for f in excepted[:10]:
    print('EXCEPTION', f['image'], f['path'])
