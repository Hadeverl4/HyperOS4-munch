#!/usr/bin/env python3
"""M3 Q1: for every kernel interface name the stock munch vendor uses but the LineageOS source lacks
(output of vendor-kernel-iface-scan.py), find which source files of the official Xiaomi munch kernel
(MiCode/Xiaomi_Kernel_OpenSource munch-s-oss) define it, and whether those files exist / differ in LineageOS.
Read-only. Container hyperos4-elf-lab:local --network none:
  /k/src                 LineageOS android_kernel_xiaomi_sm8250 (ro)
  /k/xiaomi-munch-s-oss  Xiaomi munch-s-oss (ro)
  /o/vendor-kernel-iface-<label>.json input; writes /o/xiaomi-driver-gap-<label>.json
Usage: xiaomi-driver-gap.py <label>
"""
import hashlib, json, os, re, sys

label = sys.argv[1]
miss = json.load(open('/o/vendor-kernel-iface-%s.json' % label))['missing']
leaves = {}
for m in miss:
    leaves.setdefault(m['leaf'], set()).add(m['path'])
X, L = '/k/xiaomi-munch-s-oss', '/k/src'
TOK = [re.compile(rb'"([A-Za-z0-9_.:@+-]{2,80})"'),
       re.compile(rb'(?:DEVICE_ATTR\w*|__ATTR\w*|CLASS_ATTR\w*|DRIVER_ATTR\w*|KERNEL_ATTR\w*|POWER_SUPPLY_ATTR|module_param\w*)\(\s*([A-Za-z0-9_]+)'),
       re.compile(rb'POWER_SUPPLY_PROP_([A-Z0-9_]+)')]
want = {k.lower() for k in leaves}
prov = {}  # leaf -> set(relpath in Xiaomi tree)
for dp, _, fns in os.walk(X):
    if '/.git' in dp or '/Documentation' in dp:
        continue
    for f in fns:
        if not f.endswith(('.c', '.h', '.dtsi', '.dts')):
            continue
        p = os.path.join(dp, f)
        try:
            s = open(p, 'rb').read()
        except OSError:
            continue
        found = set()
        for r in TOK:
            for m in r.finditer(s):
                t = m.group(1).decode('latin-1').lower()
                if t in want:
                    found.add(t)
        for t in found:
            prov.setdefault(t, set()).add(os.path.relpath(p, X))


def sha(p):
    return hashlib.sha1(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else None


files = {}
for t, fs in prov.items():
    for f in fs:
        e = files.setdefault(f, {'file': f, 'provides': set()})
        e['provides'].add(t)
for f, e in files.items():
    xs, ls = sha(os.path.join(X, f)), sha(os.path.join(L, f))
    e['inLineage'] = 'absent' if ls is None else ('identical' if ls == xs else 'differs')
    e['provides'] = sorted(e['provides'])
# Kconfig symbols guarding each directory's objects (from the Makefile line naming the object)
def kconf(f):
    d, b = os.path.split(f)
    obj = re.sub(r'\.c$', '.o', b)
    mk = os.path.join(X, d, 'Makefile')
    if not b.endswith('.c') or not os.path.isfile(mk):
        return None
    for line in open(mk, errors='replace'):
        if re.search(r'\b' + re.escape(obj) + r'\b', line):
            m = re.search(r'obj-\$\((CONFIG_[A-Z0-9_]+)\)', line)
            if m:
                return m.group(1)
    return None
for e in files.values():
    e['kconfig'] = kconf(e['file'])
unresolved = sorted(k for k in want if k not in prov)
bydir = {}
for e in files.values():
    if e['file'].endswith('.c'):
        d = os.path.dirname(e['file'])
        b = bydir.setdefault(d, {'dir': d, 'files': 0, 'absentInLineage': 0, 'provides': set()})
        b['files'] += 1; b['absentInLineage'] += e['inLineage'] == 'absent'; b['provides'] |= set(e['provides'])
dirs = sorted(({**v, 'provides': sorted(v['provides'])} for v in bydir.values()), key=lambda v: -len(v['provides']))
rep = {'label': label, 'missingLeaves': len(want), 'resolvedInXiaomi': len(prov), 'unresolved': unresolved,
       'dirs': dirs, 'files': sorted(files.values(), key=lambda e: (-len(e['provides']), e['file']))}
json.dump(rep, open('/o/xiaomi-driver-gap-%s.json' % label, 'w'), indent=1)
print('missing leaves', len(want), 'found in Xiaomi source', len(prov), 'unresolved', len(unresolved))
for d in dirs[:30]:
    print('%-55s files %2d absentInLineage %2d provides %3d %s' % (d['dir'], d['files'], d['absentInLineage'], len(d['provides']), d['provides'][:6]))
