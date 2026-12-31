#!/usr/bin/env python3
"""Read-only: string resources (default / vi configs) of an APK whose value contains a text.
Container hyperos4-apk:local. Usage: list-strings-containing.py <text> <apk>...
"""
import sys, zipfile
sys.path.insert(0, '/tools/apktools')
from arsc import Table
text = sys.argv[1]
for apk in sys.argv[2:]:
    t = Table(zipfile.ZipFile(apk).read('resources.arsc'))
    for pkg in t.pkgs:
        rows = {}
        for cfg, res in pkg['res'].items():
            for (tn, name), val in res.items():
                if val[0] == 's' and val[1] and text in (val[1][0] or ''):
                    rows.setdefault(name, {})[cfg or 'default'] = val[1][0]
        print('%s (%s): %d string names contain %r' % (apk, pkg['name'], len(rows), text))
        for n in sorted(rows):
            print('  %-58s %s' % (n, ' || '.join('%s=%s' % (c, v[:70].replace('\n', '\\n')) for c, v in sorted(rows[n].items()))))
