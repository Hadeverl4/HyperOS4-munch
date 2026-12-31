#!/usr/bin/env python3
"""M3 Q4: every difference between the M4 v1-gl images and the v2-gl images must be a declared Q4 change.
Compares the builders' manifest-after files (path -> mode/uid/gid/xattr/size/sha256/link). Host-side, read-only.
Usage: q4-manifest-delta.py <out.json>
"""
import json, sys

CL = 'work/compat-lab'
SETS = {
    'system': (CL + '/system-v1-gl/out/system.manifest-after.json', CL + '/m3-q4/system-v2-gl/out/system-v2-gl.manifest-after.json',
               {'system/etc/selinux/mapping/30.0.cil', 'system/etc/selinux/mapping/30.0.compat.cil'}),
    'system_ext': (CL + '/system_ext-v1-gl/out/system_ext.manifest-after.json', CL + '/m3-q4/system_ext-v2-gl/out/system_ext-v2-gl.manifest-after.json',
                   {'etc/selinux/mapping/30.0.cil', 'etc/selinux/mapping/30.0.compat.cil', 'etc/vintf/manifest.xml'}),
    'product': (CL + '/product-v1-gl/out/product.manifest-after.json', CL + '/m3-q4/product-v2-gl/out/product-v2-gl.manifest-after.json',
                {'etc/selinux/mapping/30.0.cil', 'etc/build.prop', 'etc/displayconfig/display_id_4630946736638489729.xml'}),
}
rep, ok = {}, True
for name, (a, b, declared) in SETS.items():
    A, B = json.load(open(a)), json.load(open(b))
    diff = sorted(p for p in set(A) | set(B) if A.get(p) != B.get(p))
    meta = []
    for p in diff:
        if p in A and p in B:
            ka = {k: v for k, v in A[p].items() if k not in ('sha256', 'size')}
            kb = {k: v for k, v in B[p].items() if k not in ('sha256', 'size')}
            if ka != kb:
                meta.append(p)   # owner/mode/label changed -> not allowed even for declared files
    undeclared = [p for p in diff if p not in declared]
    missing = sorted(declared - set(diff))
    vintf = [p for p in diff if '/vintf/' in p or p.endswith('.apex') or p.endswith('.apk')]
    good = not undeclared and not meta and not missing
    ok &= good
    rep[name] = {'v1': a, 'v2': b, 'entriesV1': len(A), 'entriesV2': len(B), 'changed': diff, 'undeclared': undeclared,
                 'metadataChanged': meta, 'declaredButUnchanged': missing, 'vintfApexApkChanged': vintf,
                 'labels': {p: B[p].get('xattr', {}).get('security.selinux') for p in diff if p in B},
                 'result': 'PASS' if good else 'FAIL'}
rep['result'] = 'PASS' if ok else 'FAIL'
json.dump(rep, open(sys.argv[1], 'w'), indent=1)
for n in SETS:
    r = rep[n]; print(n, r['result'], 'changed', len(r['changed']), 'undeclared', r['undeclared'][:5], 'meta', r['metadataChanged'][:5])
print('MANIFEST_DELTA', rep['result'])
