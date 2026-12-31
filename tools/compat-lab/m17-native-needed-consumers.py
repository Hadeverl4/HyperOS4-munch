#!/usr/bin/env python3
"""M17 supplement: native HIDL clients link the generated interface library and
do not embed the "pkg@x.y::IFoo" descriptor themselves. For every vendor HIDL
HAL whose only descriptor hits were the interface library or name lists, look
for OTHER donor system/system_ext ELF files that mention the interface
library's soname ("pkg@x.y.so", as DT_NEEDED or dlopen string). Read-only, host side.
Usage: m17-native-needed-consumers.py <m17 v2 json> <donor system dir> <donor system_ext dir> <out json>"""
import json, os, re, sys
src, dsys, dsext, outp = sys.argv[1:5]
j = json.load(open(src))
targets = [h for h in j['hals'] if h['status'] == 'ONLY_INTERFACE_LIBRARY_OR_NAME_LISTS']
pats = {h['pkg']: re.compile(re.escape(h['pkg']).encode() + rb'@(\d+\.\d+)\.so') for h in targets}
hits = {h['pkg']: {} for h in targets}
libfiles = {h['pkg']: [] for h in targets}
n = 0
for root, tag in ((dsys, 'system'), (dsext, 'system_ext')):
    for sub in ('lib', 'lib64', 'bin'):
        d = os.path.join(root, sub)
        for dp, _, fns in os.walk(d):
            for fn in fns:
                p = os.path.join(dp, fn)
                if os.path.islink(p): continue
                for pkg in pats:
                    if fn.startswith(pkg + '@') and fn.endswith('.so'): libfiles[pkg].append(tag + '/' + os.path.relpath(p, root).replace(os.sep, '/'))
                try: data = open(p, 'rb').read()
                except OSError: continue
                if data[:4] != b'\x7fELF': continue
                n += 1
                for pkg, pat in pats.items():
                    if fn.startswith(pkg + '@') or fn in ('libdumputils.so', 'lshal'): continue
                    for v in set(pat.findall(data)):
                        hits[pkg].setdefault(v.decode(), []).append(tag + '/' + os.path.relpath(p, root).replace(os.sep, '/'))
rows = []
for h in targets:
    c = hits[h['pkg']]
    rows.append({'pkg': h['pkg'], 'vendorVersions': h['vendorVersions'], 'interfaceLibrariesInDonor': sorted(libfiles[h['pkg']])[:8],
                 'nativeConsumersByVersion': {v: sorted(set(x))[:6] for v, x in sorted(c.items())}, 'consumerFiles': len({y for x in c.values() for y in x}),
                 'status': 'NATIVE_CONSUMER_FOUND' if c else ('INTERFACE_LIBRARY_ONLY_NO_CONSUMER' if libfiles[h['pkg']] else 'NO_LIBRARY_NO_CONSUMER')})
json.dump({'status': 'M17_NATIVE_SONAME_CONSUMER_SUPPLEMENT_SOURCE_ONLY', 'elfFilesScanned': n, 'apexNotScanned': True, 'rows': rows}, open(outp, 'w'), indent=1)
print('elf scanned', n)
for r in rows: print('%-44s %-26s %d  %s' % (r['pkg'], r['status'], r['consumerFiles'], ' '.join(sum(r['nativeConsumersByVersion'].values(), [])[:2])))
