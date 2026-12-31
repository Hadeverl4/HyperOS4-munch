#!/usr/bin/env python3
"""Milestone 3 / P2 (read-only): inventory of the kernel modules the munch base must provide.
Reads the KiProject vendor (modules rebuilt for 4.19.325) and the stock vendor (4.19.157): name, modinfo (name, depends,
vermagic, srcversion, license, description), plus whether the LineageOS sm8250 4.19.325 tree has a Kbuild obj for the module.
Container hyperos4-apk:local --network none: /a/vendor_a.img (KiProject) /b/vendor_a.img (stock) /src (kernel source tarball dir, ro) /out
"""
import json, os, re, subprocess, sys, tarfile

roots = {}
for lab, img in (('ki', '/a/vendor_a.img'), ('stock', '/b/vendor_a.img')):
    d = '/tmp/' + lab; os.makedirs(d, exist_ok=True)
    subprocess.run(['fsck.erofs', '--extract=' + d, img], capture_output=True)
    roots[lab] = d


def modinfo(p):
    d = open(p, 'rb').read()
    m = {}
    for k in ('name', 'depends', 'vermagic', 'srcversion', 'license', 'description', 'author'):
        r = re.search(rb'(?:^|\x00)' + k.encode() + rb'=([^\x00]*)', d)
        if r: m[k] = r.group(1).decode(errors='replace')
    return m


mods = {}
for lab, r in roots.items():
    md = os.path.join(r, 'lib/modules')
    for f in sorted(os.listdir(md)) if os.path.isdir(md) else []:
        if f.endswith('.ko'): mods.setdefault(f, {})[lab] = modinfo(os.path.join(md, f))

# kbuild objects in the kernel tree: map "<name>.o" / "<name>-objs" / "<name>-y" appearing in Makefiles/Kbuild
tars = [os.path.join('/src', x) for x in os.listdir('/src') if x.endswith('.tar.gz')]
objs = {}
if tars:
    with tarfile.open(tars[0]) as t:
        for m in t:
            b = os.path.basename(m.name)
            if m.isfile() and (b in ('Makefile', 'Kbuild') or b.endswith('.mk')):
                txt = t.extractfile(m).read().decode(errors='replace')
                for mo in re.finditer(r'obj-\$\((CONFIG_[A-Z0-9_]+)\)\s*\+=\s*([^\n#]+)', txt):
                    for o in mo.group(2).split():
                        if o.endswith('.o'): objs.setdefault(o[:-2], []).append({'config': mo.group(1), 'dir': os.path.dirname(m.name).split('/', 1)[-1]})
                for mo in re.finditer(r'^\s*([a-z0-9_\-]+)-(?:objs|y)\s*[:+]?=', txt, re.M):
                    objs.setdefault(mo.group(1), []).append({'config': 'composite', 'dir': os.path.dirname(m.name).split('/', 1)[-1]})
rows = []
for f, v in sorted(mods.items()):
    kname = (v.get('ki') or v.get('stock') or {}).get('name') or f[:-3]
    cand = objs.get(kname) or objs.get(f[:-3]) or objs.get(kname.replace('_dlkm', '')) or []
    rows.append({'file': f, 'modname': kname, 'inKi': 'ki' in v, 'inStock': 'stock' in v,
                 'kiVermagic': (v.get('ki') or {}).get('vermagic'), 'depends': (v.get('ki') or v.get('stock') or {}).get('depends'),
                 'description': (v.get('ki') or v.get('stock') or {}).get('description'), 'kbuildInLineageTree': cand[:4]})
json.dump({'status': 'READ_ONLY_INVENTORY', 'modules': rows, 'kernelTarball': tars[:1]}, open('/out/m3-module-inventory-v1.json', 'w'), indent=1)
found = sum(1 for r in rows if r['kbuildInLineageTree'])
print('modules', len(rows), 'with a Kbuild object in the LineageOS tree', found)
for r in rows:
    print('%-32s %-28s ki=%s stock=%s kbuild=%s' % (r['file'], r['modname'], r['inKi'], r['inStock'], (r['kbuildInLineageTree'][0]['dir'] + ':' + r['kbuildInLineageTree'][0]['config']) if r['kbuildInLineageTree'] else '-'))
