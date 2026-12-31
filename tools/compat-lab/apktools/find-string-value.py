#!/usr/bin/env python3
"""Read-only: which APKs carry a given text in resources.arsc (and optionally in dex), and under which string names.
Container hyperos4-apk:local. Usage: find-string-value.py <text> <root>...
"""
import os, re, subprocess, sys, zipfile
text = sys.argv[1]
needles = (text.encode(), text.encode('utf-16-le'))
for root in sys.argv[2:]:
    for dp, _, fns in os.walk(root):
        for f in sorted(fns):
            if not f.endswith('.apk'):
                continue
            p = os.path.join(dp, f)
            try:
                z = zipfile.ZipFile(p)
                arsc = z.read('resources.arsc') if 'resources.arsc' in z.namelist() else b''
            except Exception:
                continue
            n = sum(arsc.count(x) for x in needles)
            dexn = 0
            for m in z.namelist():
                if re.fullmatch(r'classes\d*\.dex', m):
                    d = z.read(m); dexn += d.count(needles[0])
            if not n and not dexn:
                continue
            names = []
            if n:
                out = subprocess.run(['aapt', 'dump', '--values', 'resources', p], capture_output=True, text=True, errors='replace').stdout.splitlines()
                cfg = ''
                for i, l in enumerate(out):
                    s = l.strip()
                    if s.startswith('config '):
                        cfg = s
                    if text in l and i and 'resource 0x' in out[i - 1] and ('(default)' in cfg or cfg.startswith('config vi')):
                        m = re.search(r':(\w+/[\w.]+):', out[i - 1])
                        v = re.search(r'"(.*)"', l)
                        names.append('%s [%s] = %s' % (m.group(1) if m else '?', cfg.split()[1].rstrip(':'), (v.group(1) if v else l.strip())[:90]))
            print('%s  arsc=%d dex=%d' % (p, n, dexn))
            for x in names[:40]:
                print('    ' + x)
