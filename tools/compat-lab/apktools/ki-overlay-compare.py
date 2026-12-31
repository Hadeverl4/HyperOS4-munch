#!/usr/bin/env python3
"""Read-only: default-config values of KiProject's device overlays versus the project's
effective values (CN donor overlay + project Munch overlay of the same target).
Container hyperos4-apk:local: /k (KiProject volume) /c (content volume) /m (overlays-munch-v1/out) /out
"""
import json, re, subprocess
PAIRS = [('DevicesAndroidOverlay.apk', 'MunchDeviceAndroidOverlay.apk'), ('AospFrameworkResOverlay.apk', 'MunchDeviceAndroidOverlay.apk'),
         ('MiuiFrameworkResOverlay.apk', 'MunchDeviceMiuiOverlay.apk'), ('DevicesOverlay.apk', 'MunchDeviceSystemUIOverlay.apk')]
def dump(apk):
    r = subprocess.run(['aapt', 'dump', '--values', 'resources', apk], capture_output=True, text=True, errors='replace')
    d = {}; cfg = cur = None
    for line in r.stdout.splitlines():
        m = re.match(r'\s+config (.*):$', line)
        if m: cfg = re.sub(r'-v\d+$', '', m.group(1).strip()); cur = None; continue
        m = re.match(r'\s+resource 0x[0-9a-f]+ [^:]+:([^:]+): (.*)$', line)
        if m:
            cur = (m.group(1), cfg); d[cur] = [re.sub(r't=0x[0-9a-f]+ d=0x[0-9a-f]{8} |\(s=0x[0-9a-f]+ r=0x[0-9a-f]+\)', '', m.group(2)).strip()]; continue
        if cur and line.startswith('          '):
            d[cur].append(re.sub(r'\(Key=0x[0-9a-f]{8}\)|d=0x[0-9a-f]{8} ', '', line.strip()))
    return {k[0]: v for k, v in d.items() if k[1] in ('(default)', 'default', '')}, r.returncode
out = {}
for name, munch in PAIRS:
    ki, r1 = dump('/k/product/overlay/' + name); dn, r2 = dump('/c/donor-product/overlay/' + name); mu, r3 = dump('/m/' + munch)
    st, r4 = dump('/c/stock-product/overlay/' + name)
    eff = dict(dn); eff.update({k: v for k, v in mu.items()})
    diff = {k: {'ki': ki[k], 'project': eff[k], 'stockMunch': st.get(k)} for k in ki if k in eff and ki[k] != eff[k]}
    ki_only = {k: {'ki': ki[k], 'stockMunch': st.get(k)} for k in ki if k not in eff}
    out[name] = {'aaptExit': [r1, r2, r3, r4], 'kiNames': len(ki), 'projectNames': len(eff), 'differentValue': diff, 'kiOnly': ki_only,
                 'projectOnlyCount': sum(1 for k in eff if k not in ki)}
    print(name, 'ki', len(ki), 'project', len(eff), 'different', len(diff), 'kiOnly', len(ki_only), 'aapt', [r1, r2, r3, r4])
json.dump(out, open('/out/ki-overlay-compare-v1.json', 'w'), indent=1)
