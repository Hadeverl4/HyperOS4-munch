#!/usr/bin/env python3
"""Static check: every signature|privileged platform permission requested by a priv-app must be in a
privapp-permissions allowlist of its partition, otherwise system_server aborts at boot
(ro.control_privapp_permissions=enforce).
Container hyperos4-apk:local. Usage: privapp-allowlist-check.py <framework-res.apk> <apk> <allowlist.xml>...
"""
import re, subprocess, sys
import xml.etree.ElementTree as ET
fw, apk = sys.argv[1:3]
lists = sys.argv[3:]


def tree(a):
    return subprocess.run(['aapt', 'dump', 'xmltree', a, 'AndroidManifest.xml'], capture_output=True, text=True, errors='replace').stdout


priv = set(); cur = None; inperm = False
for line in tree(fw).splitlines():
    m = re.match(r'\s*E: (\S+)', line)
    if m:
        inperm = m.group(1) == 'permission'; cur = None; continue
    if not inperm: continue
    m = re.search(r'A: android:name\(0x01010003\)="([^"]+)"', line)
    if m: cur = m.group(1); continue
    m = re.search(r'A: android:protectionLevel\(0x01010009\)=\(type 0x1[01]\)0x([0-9a-f]+)', line)
    if m and cur:
        v = int(m.group(1), 16)
        if (v & 0xf) == 2 and (v & 0x10):  # signature base + privileged flag
            priv.add(cur)
pkg = subprocess.run(['aapt', 'dump', 'badging', apk], capture_output=True, text=True, errors='replace').stdout.split("'")[1]
req = set(re.findall(r"uses-permission(?:-sdk-\d+)?: name='([^']+)'", subprocess.run(['aapt', 'dump', 'permissions', apk], capture_output=True, text=True, errors='replace').stdout))
allow = set(); deny = set()
for f in lists:
    for pp in ET.parse(f).getroot().iter('privapp-permissions'):
        if pp.get('package') == pkg:
            allow |= {p.get('name') for p in pp.findall('permission')}
            deny |= {p.get('name') for p in pp.findall('deny-permission')}
need = req & priv
missing = sorted(need - allow - deny)
print('%s: platform signature|privileged permissions known=%d requested=%d allowlisted=%d missing=%d' % (pkg, len(priv), len(need), len(need & (allow | deny)), len(missing)))
for m in missing: print('  MISSING', m)
sys.exit(1 if missing or not priv else 0)
