#!/usr/bin/env python3
"""Milestone 3 / P3: vendor-m3-v1 overlay = KiProject vendor with every kernel-module load commented out (kernel v4 has
these drivers built in, Lineage style). Only the 5 init files that load modules change; the .ko files stay (unused).
Input: work/compat-lab/vendor-m3-v1/in/{exfat.rc,init.fpc1540_ko.rc,init.gf_spi_ko.rc,netmgrd.rc,init.target.rc} (extracted
from work/reference-ki/partitions/vendor_a.img). Output: work/compat-lab/vendor-m3-v1/overlay/etc/init/... + changes.json
"""
import json, os, re, sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
S = os.path.join(R, 'work/compat-lab/vendor-m3-v1')
FILES = {'exfat.rc': 'etc/init/exfat.rc', 'init.fpc1540_ko.rc': 'etc/init/init.fpc1540_ko.rc', 'init.gf_spi_ko.rc': 'etc/init/init.gf_spi_ko.rc',
         'netmgrd.rc': 'etc/init/netmgrd.rc', 'init.target.rc': 'etc/init/hw/init.target.rc'}
PAT = re.compile(r'^(\s*)((?:exec|exec_background)\s+u:r:vendor_modprobe:s0\s+--\s+/vendor/bin/modprobe\b.*|insmod\s+/vendor/lib/modules/.*)$')
changes = {}
for src, rel in FILES.items():
    lines = open(os.path.join(S, 'in', src), encoding='utf-8', newline='').read().split('\n')
    out = []; n = 0
    for l in lines:
        m = PAT.match(l.rstrip('\r'))
        if m:
            cr = '\r' if l.endswith('\r') else ''
            out.append('%s# HyperOS4-munch M3: driver built into the kernel, module load disabled: %s%s' % (m.group(1), m.group(2), cr)); n += 1
        else:
            out.append(l)
    if n == 0: sys.exit('no module load found in ' + src)
    d = os.path.join(S, 'overlay', rel); os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, 'w', encoding='utf-8', newline='').write('\n'.join(out))
    changes[rel] = n
json.dump(changes, open(os.path.join(S, 'changes.json'), 'w'), indent=1)
print(json.dumps(changes, indent=1), 'total', sum(changes.values()))
