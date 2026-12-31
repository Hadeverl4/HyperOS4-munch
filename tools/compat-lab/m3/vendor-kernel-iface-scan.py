#!/usr/bin/env python3
"""M3 Q1: which kernel interfaces (/sys, /proc, /dev nodes) does the STOCK munch vendor use, and does the
LineageOS kernel source create them? Read-only, static.

Container hyperos4-elf-lab:local --network none:
  /v/vendor_a.img (ro) stock munch vendor (OS1.0.15.0.ULMCNXM)
  /k/src          (ro) LineageOS android_kernel_xiaomi_sm8250 source (docker volume hyperos4-ksrc)
  /o              (rw) output
Usage: vendor-kernel-iface-scan.py <label>
Paths come from init rc files, ueventd rc and printable strings of vendor ELF files. For each path the last
component (attribute/node name) is searched as a quoted string or DEVICE_ATTR/__ATTR token in the kernel source.
A name not found anywhere in the source = candidate missing interface (heuristic; dynamic names give false hits).
"""
import json, os, re, shutil, subprocess, sys

label = sys.argv[1]
T = '/tmp/vk'
shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
r = subprocess.run(['fsck.erofs', '--extract=' + T + '/v', '/v/vendor_a.img'], capture_output=True, text=True)
if r.returncode:
    sys.exit('extract failed: ' + (r.stdout + r.stderr)[-400:])
V = T + '/v'
PATH = re.compile(rb'/(?:sys|proc|dev)/[A-Za-z0-9_./:@%+-]{3,200}')
uses = {}  # path -> set(files)


def add(p, src):
    p = p.decode('latin-1').rstrip('.,;:)')
    if '%' in p or p.endswith('/'):
        return
    uses.setdefault(p, set()).add(src)


for dp, _, fns in os.walk(V):
    for f in fns:
        fp = os.path.join(dp, f); rel = os.path.relpath(fp, V)
        if os.path.islink(fp) or not os.path.isfile(fp):
            continue
        try:
            data = open(fp, 'rb').read()
        except OSError:
            continue
        if rel.endswith('.rc') or data[:4] == b'\x7fELF' or rel.endswith(('.sh', '.xml', '.conf')):
            for m in PATH.finditer(data):
                add(m.group(0), rel)

# kernel source token index: every quoted string and every identifier used in *_ATTR* macros
tokens = set()
for dp, _, fns in os.walk('/k/src'):
    if '/.git' in dp or '/Documentation' in dp:
        continue
    for f in fns:
        if f.endswith(('.c', '.h', '.dtsi', '.dts')):
            try:
                s = open(os.path.join(dp, f), 'rb').read()
            except OSError:
                continue
            tokens.update(m.group(1) for m in re.finditer(rb'"([A-Za-z0-9_.:@+-]{2,80})"', s))
            tokens.update(m.group(1) for m in re.finditer(rb'(?:DEVICE_ATTR\w*|__ATTR\w*|CLASS_ATTR\w*|DRIVER_ATTR\w*|BUS_ATTR\w*|KERNEL_ATTR\w*|POWER_SUPPLY_ATTR|PARAM\w*|module_param\w*)\(\s*([A-Za-z0-9_]+)', s))
            tokens.update(m.group(1) for m in re.finditer(rb'POWER_SUPPLY_PROP_([A-Z0-9_]+)', s))
low = {t.decode('latin-1').lower() for t in tokens}
GENERIC = {'enable', 'mode', 'value', 'status', 'state', 'name', 'type', 'brightness', 'max_brightness', 'online',
           'present', 'capacity', 'uevent', 'scaling_max_freq', 'scaling_min_freq', 'scaling_governor', 'online'}
rows = []
for p, srcs in sorted(uses.items()):
    leaf = p.rstrip('/').split('/')[-1]
    if not leaf or leaf in GENERIC or re.fullmatch(r'[0-9*]+', leaf):
        continue
    found = leaf.lower() in low
    rows.append({'path': p, 'leaf': leaf, 'inKernelSource': found, 'usedBy': sorted(srcs)[:6], 'users': len(srcs)})
missing = [x for x in rows if not x['inKernelSource']]
# group missing by top directory for review
groups = {}
for x in missing:
    k = '/'.join(x['path'].split('/')[:4])
    groups.setdefault(k, []).append(x['leaf'])
rep = {'label': label, 'pathsTotal': len(uses), 'checked': len(rows), 'missingCount': len(missing),
       'missingByDir': {k: sorted(set(v)) for k, v in sorted(groups.items(), key=lambda kv: -len(kv[1]))},
       'missing': missing, 'present': [x['path'] for x in rows if x['inKernelSource']]}
json.dump(rep, open('/o/vendor-kernel-iface-%s.json' % label, 'w'), indent=1)
print(json.dumps({'pathsTotal': rep['pathsTotal'], 'checked': rep['checked'], 'missingCount': rep['missingCount']}))
for k, v in list(rep['missingByDir'].items())[:40]:
    print(k, len(set(v)), sorted(set(v))[:12])
