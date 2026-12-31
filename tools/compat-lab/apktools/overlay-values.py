#!/usr/bin/env python3
"""Dump default-config VALUES of overlay resources (aapt dump --values) for
donor and stock munch overlays and report, per shared resource name, whether
the values differ. Read-only. /c content volume (ro), /out (rw)."""
import json, os, re, subprocess, sys
D, S = '/c/donor-product/overlay', '/c/stock-product/overlay'
NAMES = sys.argv[1:] or ['DevicesAndroidOverlay.apk', 'DevicesOverlay.apk', 'MiuiFrameworkResOverlay.apk', 'AospFrameworkResOverlay.apk',
                         'SettingsRroDeviceHideStatusBarOverlay.apk', 'SettingsRroDeviceTypeOverlay.apk', 'SettingsRroDeviceConfigOverlay.apk', 'MiuiBtRRODeviceConfigOverlay.apk']

def values(apk):
    out = subprocess.run(['aapt', 'dump', '--values', 'resources', apk], capture_output=True, text=True, errors='replace').stdout
    res, cfg, cur = {}, None, None
    for line in out.splitlines():
        m = re.match(r'\s+config (.*):$', line)
        if m: cfg = m.group(1).strip(); cur = None; continue
        m = re.match(r'\s+resource 0x[0-9a-f]+ [^:]+:([^:]+): (.*)$', line)
        if m:
            cur = (m.group(1), cfg); res[cur] = [m.group(2).strip()]; continue
        if cur and line.startswith('          '):
            res[cur].append(line.strip())
    return res

rep = {}
for n in NAMES:
    a, b = values(os.path.join(D, n)), values(os.path.join(S, n))
    da = {k[0]: v for k, v in a.items() if k[1] in ('(default)', '')}
    db = {k[0]: v for k, v in b.items() if k[1] in ('(default)', '')}
    shared = sorted(set(da) & set(db))
    diff = {k: {'donor': da[k][:12], 'stock': db[k][:12]} for k in shared if da[k][1:] != db[k][1:] or re.sub(r'0x[0-9a-f]{8} ', '', da[k][0]) != re.sub(r'0x[0-9a-f]{8} ', '', db[k][0])}
    cfgs = sorted({k[1] for k in a} | {k[1] for k in b})
    rep[n] = {'sharedDefault': len(shared), 'different': len(diff), 'same': len(shared) - len(diff), 'configs': cfgs[:12], 'diff': diff,
              'stockOnly': sorted(set(db) - set(da)), 'donorOnlyCount': len(set(da) - set(db))}
    print('%-44s shared %3d  different %3d  stockOnly %d  configs %s' % (n, len(shared), len(diff), len(rep[n]['stockOnly']), cfgs[:4]))
json.dump(rep, open('/out/overlay-values.json', 'w'), indent=1)
