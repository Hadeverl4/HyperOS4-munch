#!/usr/bin/env python3
"""Diagnostic only: test the stock munch 4.19.157 kernel config against the
UNCONDITIONAL kernel requirements that the donor's lowest framework matrix
(FCM 7) lists for its oldest kernel (5.10). The versions differ, so this is
NOT a libvintf verdict; it only shows which generic options a 5.10-era
Android userspace expects that this 4.19 build does not provide.
Usage: kernel-a17-gap.py <compatibility_matrix.7.xml> <kernel config> <out.json>"""
import json, re, sys
import xml.etree.ElementTree as ET
mx, cfgp, outp = sys.argv[1:4]
cfg = {}
for l in open(cfgp, encoding='utf-8', errors='replace'):
    m = re.match(r'(CONFIG_\w+)=(.*)', l.strip())
    if m: cfg[m.group(1)] = m.group(2).strip('"')
    m = re.match(r'# (CONFIG_\w+) is not set', l.strip())
    if m: cfg[m.group(1)] = 'n'
root = ET.parse(mx).getroot()
ks = [k for k in root.findall('kernel') if k.get('version', '').startswith('5.10') and k.find('conditions') is None]
if len(ks) != 1: sys.exit('expected exactly one unconditional 5.10 kernel block, got %d' % len(ks))
miss, ok = [], 0
for c in ks[0].findall('config'):
    k = c.find('key').text; v = c.find('value'); want = v.text or ''; t = v.get('type')
    have = cfg.get(k, 'n' if t == 'tristate' else None)
    good = (have == want) if t != 'int' else (have is not None and int(have, 0) == int(want, 0))
    if good: ok += 1
    else: miss.append({'key': k, 'want': want, 'have': have})
json.dump({'status': 'DIAGNOSTIC_ONLY_CROSS_VERSION', 'matrixKernel': ks[0].get('version'), 'requirements': ok + len(miss),
           'satisfied': ok, 'notSatisfied': miss}, open(outp, 'w'), indent=1)
print('requirements', ok + len(miss), 'satisfied', ok, 'not satisfied', len(miss))
print(' '.join('%s(want %s, have %s)' % (m['key'].replace('CONFIG_', ''), m['want'], m['have']) for m in miss))
