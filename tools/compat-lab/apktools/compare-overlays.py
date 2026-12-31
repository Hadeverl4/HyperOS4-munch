#!/usr/bin/env python3
"""Compare runtime resource overlays (RRO) between donor product and stock munch
product by resource NAME (aapt dump resources) and manifest target, plus the
device_features XML keys. Read-only; values are not compared.
Runs in hyperos4-apk:local: /c (content volume, ro), /out (rw).
Usage: compare-overlays.py"""
import json, os, re, subprocess
import xml.etree.ElementTree as ET
D, S = '/c/donor-product', '/c/stock-product'

def apk_of(root, name):
    p = os.path.join(root, 'overlay', name)
    if os.path.isdir(p):
        c = [f for f in os.listdir(p) if f.endswith('.apk')]
        return os.path.join(p, c[0]) if c else None
    return p if os.path.isfile(p) and p.endswith('.apk') else None

def info(apk):
    r = subprocess.run(['aapt', 'dump', 'resources', apk], capture_output=True, text=True, errors='replace').stdout
    names = set(m.group(1).split(':', 1)[1] for m in re.finditer(r'spec resource 0x[0-9a-f]+ (\S+):', r))
    x = subprocess.run(['aapt', 'dump', 'xmltree', apk, 'AndroidManifest.xml'], capture_output=True, text=True, errors='replace').stdout
    tgt = re.search(r'targetPackage\(0x[0-9a-f]+\)="([^"]+)"', x); pkg = re.search(r'package="([^"]+)"', x)
    stat = re.search(r'isStatic\(0x[0-9a-f]+\)=\(type 0x12\)(0x[0-9a-f]+)', x)
    return {'package': pkg and pkg.group(1), 'target': tgt and tgt.group(1), 'isStatic': stat and stat.group(1) != '0x0', 'names': names, 'bytes': os.path.getsize(apk)}

dn = sorted(os.listdir(D + '/overlay')); sn = sorted(os.listdir(S + '/overlay'))
res = {'onlyDonor': sorted(set(dn) - set(sn)), 'onlyStock': sorted(set(sn) - set(dn)), 'common': {}}
for n in sorted(set(dn) & set(sn)):
    a, b = apk_of(D, n), apk_of(S, n)
    if not a or not b: continue
    ia, ib = info(a), info(b)
    res['common'][n] = {'target': [ia['target'], ib['target']], 'package': [ia['package'], ib['package']],
        'donorNames': len(ia['names']), 'stockNames': len(ib['names']), 'sharedNames': len(ia['names'] & ib['names']),
        'onlyStockNames': sorted(ib['names'] - ia['names'])[:400], 'onlyDonorNames': sorted(ia['names'] - ib['names'])[:400]}
def feats(p):
    t = ET.parse(p).getroot(); return {e.get('name'): (e.tag, (e.text or '').strip()[:60]) for e in t.iter() if e.get('name')}
fd, fs = feats(D + '/etc/device_features/pudding.xml'), feats(S + '/etc/device_features/munch.xml')
res['deviceFeatures'] = {'donorKeys': len(fd), 'stockKeys': len(fs), 'shared': len(set(fd) & set(fs)),
    'sharedDifferentValue': sorted(k for k in set(fd) & set(fs) if fd[k] != fs[k])[:300],
    'onlyDonor': sorted(set(fd) - set(fs)), 'onlyStock': sorted(set(fs) - set(fd))}
json.dump(res, open('/out/overlay-comparison.json', 'w'), indent=1)
print('overlays only donor', len(res['onlyDonor']), 'only stock', len(res['onlyStock']), 'common apk', len(res['common']))
for n, v in res['common'].items():
    if re.search(r'Device|MiuiFrameworkRes|MiuiSystemUIRes|MiuiBtRRO|MiuiSettingsRes|AospFrameworkRes', n):
        print('%-46s target %-28s names donor/stock/shared %d/%d/%d' % (n, v['target'][0], v['donorNames'], v['stockNames'], v['sharedNames']))
df = res['deviceFeatures']
print('device_features keys donor/stock/shared/diff-value', df['donorKeys'], df['stockKeys'], df['shared'], len(df['sharedDifferentValue']), 'onlyDonor', len(df['onlyDonor']), 'onlyStock', len(df['onlyStock']))
