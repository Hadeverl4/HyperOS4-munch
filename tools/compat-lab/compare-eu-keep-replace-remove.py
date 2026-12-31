#!/usr/bin/env python3
"""Read-only: derive a keep / replace / remove list for the project from what xiaomi.eu did on HyperOS 3.

Inputs (all reports, no image is read):
  logs/compat-lab/hyperos3-eu-packages-v1.json   xiaomi.eu HyperOS 3 + China HyperOS 3 (same device generation)
  logs/compat-lab/globalization-apk-inventory-v1.json   China HyperOS 4 base (donor-*)
  logs/compat-lab/global-hos4-packages-v1.json   official Global HyperOS 4
  work/compat-lab/product-v14/out/product.manifest-after.json   what is on the device now (product)
Output: logs/compat-lab/eu-keep-replace-remove-v1.json and .md
"""
import json, re, sys
L = 'logs/compat-lab/'
eu3 = json.load(open(L + 'hyperos3-eu-packages-v1.json', encoding='utf-8'))
cn4 = json.load(open(L + 'globalization-apk-inventory-v1.json', encoding='utf-8'))['apkFiles']
gl4 = json.load(open(L + 'global-hos4-packages-v1.json', encoding='utf-8'))
now = json.load(open('work/compat-lab/product-v14/out/product.manifest-after.json', encoding='utf-8'))
now_paths = set(now if isinstance(now, dict) else [e.get('path') for e in now])


def idx(rows, pk='package', path='path', ver='versionName'):
    d = {}
    for r in rows:
        p = r.get(pk)
        if not p or '/overlay/' in '/' + r[path] or r.get('overlayTarget'):
            continue
        d.setdefault(p, {'path': r[path], 'ver': r.get(ver)})
    return d


EU = idx(eu3['roms']['eu']['apks']); CN3 = idx(eu3['roms']['cn']['apks'])
CN4 = idx([dict(r, path=r['partition'].replace('donor-', '') + '/' + r['relativePath']) for r in cn4 if r['partition'].startswith('donor-')], pk='packageName')
GL4 = idx(gl4)


def on_device(path):
    """CN4 path -> still in product v14? (only product is tracked; others are assumed unchanged)"""
    if not path.startswith('product/'):
        return True
    rel = path[len('product/'):]
    return rel in now_paths


def flavour(v):
    v = (v or '').lower()
    if re.search(r'(^|[-_.])cn($|[-_.])|china', v): return 'cn'
    if re.search(r'global|intl|(^|[-_.])gl($|[-_.])', v): return 'global'
    return '?'


rows = []
for p in sorted(set(EU) | set(CN3) | set(CN4) | set(GL4)):
    if not (p in CN3 or p in EU or p in CN4):
        continue
    e, c3, c4, g4 = EU.get(p), CN3.get(p), CN4.get(p), GL4.get(p)
    if c3 and e:
        eu_did = 'KEPT_SAME_VERSION' if c3['ver'] == e['ver'] else 'KEPT_OTHER_VERSION'
    elif c3 and not e:
        eu_did = 'REMOVED'
    elif e and not c3:
        eu_did = 'ADDED'
    else:
        eu_did = 'NOT_IN_HOS3'
    rows.append({'package': p, 'euDid': eu_did, 'eu3': e, 'cn3': c3, 'cn4': c4, 'global4': g4,
                 'cn4OnDeviceNow': bool(c4 and on_device(c4['path'])), 'eu3Flavour': flavour(e['ver']) if e else None,
                 'cn4Flavour': flavour(c4['ver']) if c4 else None, 'global4Flavour': flavour(g4['ver']) if g4 else None})
json.dump({'status': 'READ_ONLY_COMPARISON_NOT_A_BUILD_PLAN', 'rows': rows}, open(L + 'eu-keep-replace-remove-v1.json', 'w', encoding='utf-8'), indent=1)


def line(r):
    f = lambda x: ('%s [%s]' % (x['ver'], x['path'])) if x else '-'
    return '| `%s` | %s | %s | %s | %s | %s |' % (r['package'], f(r['eu3']), f(r['cn3']), f(r['cn4']), 'yes' if r['cn4OnDeviceNow'] else ('no' if r['cn4'] else '-'), f(r['global4']))


md = ['# xiaomi.eu (HyperOS 3) vs China ROM: keep / replace / remove, mapped to the project', '',
      'Read-only comparison of report files. xiaomi.eu re-signs its apps with its own key: this list says WHAT they did, their APKs are not a source.', '']
H = ['| package | xiaomi.eu 3 | China 3 | China 4 base | on device now | Global 4 |', '|---|---|---|---|---|---|']
for key, title in (('REMOVED', 'Removed by xiaomi.eu (present in China 3, absent in xiaomi.eu 3)'), ('ADDED', 'Added by xiaomi.eu'),
                   ('KEPT_OTHER_VERSION', 'Kept by xiaomi.eu with a different version name'), ('KEPT_SAME_VERSION', 'Kept by xiaomi.eu with the same version name as China 3'),
                   ('NOT_IN_HOS3', 'Only in HyperOS 4 China base (no HyperOS 3 evidence)')):
    sel = [r for r in rows if r['euDid'] == key]
    md += ['## %s (%d)' % (title, len(sel)), ''] + H + [line(r) for r in sel] + ['']
open(L + 'eu-keep-replace-remove-v1.md', 'w', encoding='utf-8').write('\n'.join(md))
from collections import Counter
print(Counter(r['euDid'] for r in rows))
print('removed by EU and still on device:', sum(1 for r in rows if r['euDid'] == 'REMOVED' and r['cn4OnDeviceNow']))
