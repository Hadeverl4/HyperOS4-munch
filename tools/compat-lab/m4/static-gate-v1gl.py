#!/usr/bin/env python3
"""M4 static gate for the v1-gl image set vs. the stock Global images (read-only).

Container hyperos4-apk:local (fsck.erofs, aapt, python3), --network none:
  /built/{system,system_ext,product,mi_ext}.img   (ro) project images
  /stock/{system,system_ext,product,mi_ext}.img   (ro) official Global OS4.0.4.0 images
  /o                                              (rw) output dir
Usage: static-gate-v1gl.py <label>
Each set is extracted one at a time into /tmp (deleted afterwards) and summarised:
  A. privileged permissions: every platform signature|privileged permission requested by a priv-app must be
     in a privapp-permissions allowlist (ro.control_privapp_permissions=enforce aborts system_server otherwise)
  B. overlays: targetPackage of every static RRO must be a package present in the set
  C. references to packages that exist in stock but not in the built set (debloat leftovers), text configs only
Only findings NEW in the built set (absent from stock) fail the gate; stock Global boots on its own device.
"""
import json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

label = sys.argv[1]
PARTS = ['system', 'system_ext', 'product', 'mi_ext']
# partition root inside each image
ROOT = {'system': 'system', 'system_ext': '', 'product': '', 'mi_ext': ''}
# app dirs (relative to the image root) -> partition whose allowlists apply
APPDIRS = [('system', 'system/priv-app', ['system']), ('system', 'system/app', None),
           ('system_ext', 'priv-app', ['system_ext']), ('system_ext', 'app', None),
           ('product', 'priv-app', ['product']), ('product', 'app', None), ('product', 'data-app', None),
           ('product', 'pangu/system/priv-app', ['product', 'system']), ('product', 'pangu/system/app', None),
           ('mi_ext', 'product/priv-app', ['mi_ext/product', 'product']), ('mi_ext', 'product/app', None),
           ('mi_ext', 'product/data-app', None), ('mi_ext', 'system_ext/priv-app', ['mi_ext/system_ext', 'system_ext']),
           ('mi_ext', 'system_ext/app', None)]
PERMDIRS = {'system': ('system', 'system/etc/permissions'), 'system_ext': ('system_ext', 'etc/permissions'),
            'product': ('product', 'etc/permissions'), 'mi_ext/product': ('mi_ext', 'product/etc/permissions'),
            'mi_ext/system_ext': ('mi_ext', 'system_ext/etc/permissions')}
TEXT_EXT = ('.xml', '.rc', '.prop', '.json', '.conf', '.cfg', '.txt', '.list')


def run(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace')


def extract(tag):
    base = '/tmp/' + tag
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base)
    for p in PARTS:
        r = run('fsck.erofs', '--extract=%s/%s' % (base, p), '/%s/%s.img' % (tag, p))
        if r.returncode:
            sys.exit('extract %s/%s failed: %s' % (tag, p, (r.stdout + r.stderr)[-500:]))
    return base


def priv_perms(fw):
    priv = set(); cur = None; inperm = False
    for line in run('aapt', 'dump', 'xmltree', fw, 'AndroidManifest.xml').stdout.splitlines():
        m = re.match(r'\s*E: (\S+)', line)
        if m:
            inperm = m.group(1) == 'permission'; cur = None; continue
        if not inperm:
            continue
        m = re.search(r'A: android:name\(0x01010003\)="([^"]+)"', line)
        if m:
            cur = m.group(1); continue
        m = re.search(r'A: android:protectionLevel\(0x01010009\)=\(type 0x1[01]\)0x([0-9a-f]+)', line)
        if m and cur:
            v = int(m.group(1), 16)
            if (v & 0xf) == 2 and (v & 0x10):
                priv.add(cur)
    return priv


def allowlists(base):
    out = {}
    for key, (part, rel) in PERMDIRS.items():
        d = os.path.join(base, part, rel); al = {}
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if not f.endswith('.xml'):
                    continue
                try:
                    root = ET.parse(os.path.join(d, f)).getroot()
                except ET.ParseError:
                    continue
                for pp in root.iter('privapp-permissions'):
                    s = al.setdefault(pp.get('package'), set())
                    s.update(e.get('name') for e in pp if e.tag in ('permission', 'deny-permission'))
        out[key] = al
    return out


def apk_info(apk):
    b = run('aapt', 'dump', 'badging', apk).stdout
    m = re.search(r"package: name='([^']+)'", b)
    if not m:
        return None
    perms = set(re.findall(r"uses-permission(?:-sdk-23)?: name='([^']+)'", b))
    tgt = None
    if 'overlay' in apk or True:
        t = run('aapt', 'dump', 'xmltree', apk, 'AndroidManifest.xml').stdout
        mm = re.search(r'E: overlay.*?A: android:targetPackage\(0x[0-9a-f]+\)="([^"]+)"', t, re.S)
        tgt = mm.group(1) if mm else None
    return m.group(1), perms, tgt


def summarise(tag):
    base = extract(tag)
    fw = os.path.join(base, 'system/system/framework/framework-res.apk')
    priv = priv_perms(fw)
    al = allowlists(base)
    apps, overlays, pkgs = [], [], set(['android'])
    for part, rel, lists in APPDIRS:
        d = os.path.join(base, part, rel)
        if not os.path.isdir(d):
            continue
        for dp, _, fns in os.walk(d):
            for f in fns:
                if f.endswith('.apk'):
                    info = apk_info(os.path.join(dp, f))
                    if not info:
                        continue
                    pkg, perms, _ = info; pkgs.add(pkg)
                    entry = {'path': os.path.relpath(os.path.join(dp, f), base), 'package': pkg}
                    if lists:
                        need = perms & priv
                        have = set()
                        for k in lists:
                            have |= al.get(k, {}).get(pkg, set())
                        entry['missing'] = sorted(need - have)
                    apps.append(entry)
    for part in PARTS:
        for dp, _, fns in os.walk(os.path.join(base, part)):
            if '/overlay' not in dp:
                continue
            for f in fns:
                if f.endswith('.apk'):
                    info = apk_info(os.path.join(dp, f))
                    if info and info[2]:
                        pkgs.add(info[0])
                        overlays.append({'path': os.path.relpath(os.path.join(dp, f), base), 'package': info[0], 'target': info[2]})
    # text config files for reference scan
    texts = {}
    for part in PARTS:
        for dp, _, fns in os.walk(os.path.join(base, part)):
            for f in fns:
                if f.endswith(TEXT_EXT):
                    p = os.path.join(dp, f)
                    try:
                        if os.path.getsize(p) < 4 << 20:
                            texts[os.path.relpath(p, base)] = open(p, 'rb').read()
                    except OSError:
                        pass
    shutil.rmtree(base, ignore_errors=True)
    return {'priv': priv, 'apps': apps, 'overlays': overlays, 'pkgs': pkgs, 'texts': texts}


S = summarise('stock')
B = summarise('built')
stock_missing = {(a['package'], m) for a in S['apps'] for m in a.get('missing', [])}
built_missing = [(a['path'], a['package'], m) for a in B['apps'] for m in a.get('missing', [])]
new_missing = [x for x in built_missing if (x[1], x[2]) not in stock_missing]
stock_badov = {o['package'] for o in S['overlays'] if o['target'] not in S['pkgs']}
built_badov = [o for o in B['overlays'] if o['target'] not in B['pkgs']]
new_badov = [o for o in built_badov if o['package'] not in stock_badov]
gone = sorted(S['pkgs'] - B['pkgs'])
refs = {}
for pkg in gone:
    n = pkg.encode()
    hits = [p for p, d in B['texts'].items() if n in d]
    if hits:
        refs[pkg] = hits
added = sorted(B['pkgs'] - S['pkgs'])
rep = {'label': label,
       'privilegedPlatformPermissions': len(B['priv']),
       'privApps': {'stock': sum(1 for a in S['apps'] if 'missing' in a), 'built': sum(1 for a in B['apps'] if 'missing' in a)},
       'A_missingAllowlist_stock': sorted('%s %s' % x for x in stock_missing),
       'A_missingAllowlist_NEW': [{'apk': p, 'package': k, 'permission': m} for p, k, m in new_missing],
       'B_overlays': {'stock': len(S['overlays']), 'built': len(B['overlays'])},
       'B_badTarget_stock': sorted(stock_badov),
       'B_badTarget_NEW': new_badov,
       'packagesRemoved': gone, 'packagesAdded': added,
       'C_referencesToRemovedPackages': refs}
rep['gate'] = 'PASS_STATIC' if not new_missing and not new_badov else 'FAIL'
json.dump(rep, open('/o/static-gate-%s.json' % label, 'w'), indent=1)
print(json.dumps({k: rep[k] for k in ('gate', 'privApps', 'A_missingAllowlist_NEW', 'B_overlays', 'B_badTarget_NEW',
                                      'packagesRemoved', 'packagesAdded')}, indent=1))
print('C refs:', json.dumps(refs, indent=1))
