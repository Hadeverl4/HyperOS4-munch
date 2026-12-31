#!/usr/bin/env python3
"""Milestone 3 / P1 (read-only, PC): compare two vendor EROFS images, e.g. KiProject vendor vs stock munch vendor.
Container hyperos4-apk:local --network none:  /a/vendor_a.img (label A)  /b/vendor_a.img (label B)  /out (rw)
usage: compare-vendors.py <labelA> <labelB>
Reports: build props, VINTF HAL instances, kernel module vermagic, camera libs/configs, thermal/perf configs, file-level diff counts.
"""
import hashlib, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

LA, LB = sys.argv[1], sys.argv[2]
roots = {}
for lab, img in ((LA, '/a/vendor_a.img'), (LB, '/b/vendor_a.img')):
    d = '/tmp/' + lab
    os.makedirs(d, exist_ok=True)
    r = subprocess.run(['fsck.erofs', '--extract=' + d, img], capture_output=True, text=True)
    if r.returncode: sys.exit('extract failed ' + img + r.stderr[-300:])
    roots[lab] = d


def files(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        for f in fns + [x for x in dns if os.path.islink(os.path.join(dp, x))]:
            p = os.path.join(dp, f); rel = os.path.relpath(p, root)
            if os.path.islink(p): out[rel] = 'link:' + os.readlink(p)
            elif os.path.isfile(p):
                h = hashlib.sha256()
                with open(p, 'rb') as fh:
                    for b in iter(lambda: fh.read(1 << 20), b''): h.update(b)
                out[rel] = h.hexdigest()
    return out


def props(root):
    p = {}
    for f in ('build.prop', 'default.prop', 'etc/build.prop'):
        fp = os.path.join(root, f)
        if os.path.isfile(fp):
            for line in open(fp, errors='replace'):
                if '=' in line and not line.startswith('#'):
                    k, v = line.strip().split('=', 1); p[k] = v
    keep = [k for k in p if re.search(r'fingerprint|incremental|first_api_level|vndk|sdk|security_patch|board|platform|product.vendor.device|treble', k)]
    return {k: p[k] for k in sorted(keep)}


def vintf(root):
    hals = set(); level = set()
    for dp, _, fns in os.walk(os.path.join(root, 'etc/vintf')):
        for f in fns:
            if not f.endswith('.xml'): continue
            try: t = ET.parse(os.path.join(dp, f)).getroot()
            except ET.ParseError: continue
            if t.tag == 'manifest' and t.get('target-level'): level.add(t.get('target-level'))
            for h in t.iter('hal'):
                name = (h.findtext('name') or '').strip()
                vers = [v.text.strip() for v in h.findall('version') if v.text] or [(h.findtext('fqname') or '').strip()]
                for i in h.iter('instance'): hals.add('%s %s %s/%s' % (h.get('format', 'hidl'), name, ','.join(vers), (i.text or '').strip()))
                for fq in h.iter('fqname'): hals.add('%s %s %s' % (h.get('format', 'hidl'), name, (fq.text or '').strip()))
    return sorted(level), hals


def modules(root):
    out = {}
    for dp, _, fns in os.walk(root):
        for f in fns:
            if f.endswith('.ko'):
                d = open(os.path.join(dp, f), 'rb').read()
                m = re.search(rb'vermagic=([^\x00]+)', d)
                out[os.path.relpath(os.path.join(dp, f), root)] = m.group(1).decode(errors='replace') if m else None
    return out


rep = {'labels': [LA, LB]}
F = {lab: files(r) for lab, r in roots.items()}
a, b = F[LA], F[LB]
rep['fileCounts'] = {LA: len(a), LB: len(b)}
rep['onlyIn_' + LA] = sorted(set(a) - set(b))
rep['onlyIn_' + LB] = sorted(set(b) - set(a))
rep['differ'] = sorted(k for k in set(a) & set(b) if a[k] != b[k])
rep['same'] = len([k for k in set(a) & set(b) if a[k] == b[k]])
rep['props'] = {lab: props(r) for lab, r in roots.items()}
V = {lab: vintf(r) for lab, r in roots.items()}
rep['vintfTargetLevel'] = {lab: V[lab][0] for lab in V}
rep['halOnlyIn_' + LA] = sorted(V[LA][1] - V[LB][1]); rep['halOnlyIn_' + LB] = sorted(V[LB][1] - V[LA][1])
M = {lab: modules(r) for lab, r in roots.items()}
rep['moduleVermagic'] = {lab: sorted(set(v for v in M[lab].values() if v)) for lab in M}
rep['moduleCount'] = {lab: len(M[lab]) for lab in M}
def grp(prefix_re, keys): return sorted(k for k in keys if re.search(prefix_re, k))
for name, rx in (('camera', r'(^|/)(camera|camx|mialgo|libanc|chi|com\.qti\.sensormodule|libcamx)'), ('thermal', r'thermal'), ('perf', r'(^|/)perf|miperf|powerhint')):
    rep[name] = {'onlyIn_' + LA: grp(rx, rep['onlyIn_' + LA]), 'onlyIn_' + LB: grp(rx, rep['onlyIn_' + LB]), 'differ': grp(rx, rep['differ'])}
json.dump(rep, open('/out/m3-vendor-compare-%s-vs-%s.json' % (LA, LB), 'w'), indent=1)
summary = {k: (v if not isinstance(v, list) else len(v)) for k, v in rep.items() if k not in ('props', 'camera', 'thermal', 'perf')}
summary['camera'] = {k: len(v) for k, v in rep['camera'].items()}
print(json.dumps(summary, indent=1))
print(json.dumps(rep['props'], indent=1))
