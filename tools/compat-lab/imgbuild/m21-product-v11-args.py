#!/usr/bin/env python3
"""Print the rebuild-remove.py argument list for product v11 (milestone 2.1), built from product v10.
Run from the project root.
"""
import json, os, sys
m = json.load(open('work/compat-lab/product-v10/out/product.manifest-after.json'))
REMOVE = [
 # owner request 4: Gboard only (xiaomi.eu ships no Sogou / security keyboard either)
 'app/MIUISecurityInputMethod', 'app/SogouIME', 'app/MiType',
 # owner request 13: Chrome (from the official Global ROM) replaces Mi Browser
 'priv-app/MIUIBrowser',
 # owner request 5: Global Google configuration instead of the CN one
 'overlay/GmsCnConfigOverlay.apk', 'overlay/GmsCnSettingsOverlay.apk', 'overlay/GmsCnSystemUIOverlay.apk', 'overlay/GmsCnTelecommOverlay.apk',
 'etc/permissions/cn.google.services.xml',
]
SIBLING = {'overlay': 'overlay/MunchDeviceAndroidOverlay2.apk', 'app': 'app/MIUIThemeManager/MIUIThemeManager.apk',
           'priv-app': 'priv-app/MiuiCamera/MiuiCamera.apk', 'etc/permissions': 'etc/permissions/privapp-permissions-product.xml',
           'etc/sysconfig': 'etc/sysconfig/google.xml', 'etc/default-permissions': 'etc/default-permissions/default-permissions-google-cn.xml'}
for r in REMOVE:
    if r not in m:
        sys.exit('not in v10 manifest: ' + r)
for s in SIBLING.values():
    if s not in m or any(s == r or s.startswith(r + '/') for r in REMOVE):
        sys.exit('bad sibling: ' + s)
O = 'work/compat-lab/product-v11/overlay-product'
refs = []; replaced = []
for dp, _, fns in os.walk(O):
    for f in sorted(fns):
        rel = os.path.relpath(os.path.join(dp, f), O).replace(os.sep, '/')
        if rel in m:
            replaced.append(rel); continue
        key = next((k for k in sorted(SIBLING, key=len, reverse=True) if rel.startswith(k + '/')), None)
        if not key:
            sys.exit('no sibling rule for ' + rel)
        refs.append(rel + '=' + SIBLING[key])
print(' '.join(REMOVE + sorted(refs)))
print(len(REMOVE), 'removals,', len(refs), 'new files,', len(replaced), 'replaced:', sorted(replaced), file=sys.stderr)
