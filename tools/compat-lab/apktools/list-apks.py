#!/usr/bin/env python3
"""Read-only: list every APK under the given roots with package, versionName, versionCode, sharedUserId.
Container hyperos4-apk:local. Usage: list-apks.py <out.json> <label=root>...
"""
import json, os, re, subprocess, sys
out = sys.argv[1]; res = []
for arg in sys.argv[2:]:
    label, root = arg.split('=', 1)
    for dp, _, fns in os.walk(root):
        for f in sorted(fns):
            p = os.path.join(dp, f)
            if not f.endswith('.apk') or os.path.islink(p) or os.path.getsize(p) == 0:
                continue
            b = subprocess.run(['aapt', 'dump', 'badging', p], capture_output=True, text=True, errors='replace').stdout
            m = re.search(r"package: name='([^']*)' versionCode='([^']*)' versionName='([^']*)'", b)
            res.append({'path': label + '/' + os.path.relpath(p, root), 'package': m.group(1) if m else None,
                        'versionCode': m.group(2) if m else None, 'versionName': m.group(3) if m else None, 'bytes': os.path.getsize(p)})
    print(label, len(res), flush=True)
json.dump(res, open(out, 'w'), indent=1)
print('OK', len(res))
