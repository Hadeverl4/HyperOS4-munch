#!/usr/bin/env python3
"""M3 Q3: comment out the kernel-module loads of the STOCK munch vendor (OS1.0.15.0) init files, same rule and pattern as
P3 prepare-vendor-m3-v1.py (CP-0674) used on the KiProject vendor: kernel v6 has these drivers built in (Lineage style;
evidence logs/compat-lab/m3/q3-vendor-modules.json) and its CONFIG_MODVERSIONS rejects the 4.19.157 .ko files anyway.
Only the 5 init files that load modules change; the .ko files stay (unused). slad.rc (sla.ko, no built-in equivalent) and
init.qcom.rc (pronto, property-gated legacy) are left as shipped.
Usage: q3-vendor-rc-overlay.py <stock vendor dir> <overlay dir> <changes.json>
"""
import hashlib, json, os, re, sys

V, O, OUT = sys.argv[1:4]
FILES = ['etc/init/exfat.rc', 'etc/init/init.fpc1540_ko.rc', 'etc/init/init.gf_spi_ko.rc', 'etc/init/netmgrd.rc',
         'etc/init/hw/init.target.rc']
PAT = re.compile(r'^(\s*)((?:exec|exec_background)\s+u:r:vendor_modprobe:s0\s+--\s+/vendor/bin/modprobe\b.*|insmod\s+/vendor/lib/modules/.*)$')
changes = {}
for rel in FILES:
    raw = open(os.path.join(V, rel), 'rb').read()
    lines = raw.decode('utf-8').split('\n')
    out, n = [], []
    for i, l in enumerate(lines, 1):
        m = PAT.match(l.rstrip('\r'))
        if m:
            cr = '\r' if l.endswith('\r') else ''
            out.append('%s# HyperOS4-munch M3: driver built into the kernel, module load disabled: %s%s' % (m.group(1), m.group(2), cr))
            n.append(i)
        else:
            out.append(l)
    if not n: sys.exit('no module load found in ' + rel)
    data = '\n'.join(out).encode('utf-8')
    d = os.path.join(O, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, 'wb').write(data)
    changes[rel] = {'linesCommented': n, 'sourceSha256': hashlib.sha256(raw).hexdigest(),
                    'outputSha256': hashlib.sha256(data).hexdigest()}
json.dump(changes, open(OUT, 'w'), indent=1)
print(json.dumps({k: len(v['linesCommented']) for k, v in changes.items()}), 'total', sum(len(v['linesCommented']) for v in changes.values()))
