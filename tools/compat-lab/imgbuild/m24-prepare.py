#!/usr/bin/env python3
"""Milestone 2.4: stage product v17 (base: product v16), PC only, nothing is flashed.
- App Vault: Global build (com.mi.globalminusscreen, MIUIGlobalMinusScreenWidget) instead of the CN com.miui.personalassistant
  (owner request: CN shows Chinese content). The launcher (same native code in CN and Global MiuiHome) knows both packages.
- AOD: munch device_features gains support_aod_fullscreen=true (pudding has it; the AOD app reads it via FeatureParser to
  offer the full-screen / wallpaper AOD style). Everything else in munch.xml unchanged.
Container hyperos4-apk:local --network none: /g (Global ROM, ro) /c (donor-product, ro) /cn/system /cn/system_ext (ro)
  /tools (tools/compat-lab, ro) /w (work/compat-lab, rw)
"""
import json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

P = '/w/product-v17/overlay-product'
shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
base = json.load(open('/w/product-v16/out/product.manifest-after.json'))
ADD = [('/g/mi_ext/product/priv-app/MIUIGlobalMinusScreenWidget/MIUIGlobalMinusScreenWidget.apk',
        'priv-app/MIUIGlobalMinusScreenWidget/MIUIGlobalMinusScreenWidget.apk')]
REMOVE = ['priv-app/MIUIPersonalAssistantPhoneOS4']
SIBLING = {'priv-app': 'priv-app/MiuiCamera/MiuiCamera.apk', 'etc/permissions': 'etc/permissions/privapp-permissions-product.xml'}
for r in REMOVE:
    if r not in base: sys.exit('not in product v16: ' + r)


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout


def put(src, rel):
    d = os.path.join(P, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)


report = {'added': [], 'removed': REMOVE, 'checks': []}
declared = {'micloud-sdk'}
for root in ('/cn/system', '/cn/system_ext', '/c/donor-product', '/c/donor-mi_ext', '/c/donor-mi_ext/product'):
    d = os.path.join(root, 'etc/permissions')
    for f in (os.listdir(d) if os.path.isdir(d) else []):
        if f.endswith('.xml'):
            declared |= set(re.findall(r'<library[^>]*?name="([^"]+)"', open(os.path.join(d, f), errors='replace').read()))
gl_lists = []
for root in ('/g/product', '/g/mi_ext/product', '/g/system_ext', '/g/system/system'):
    d = os.path.join(root, 'etc/permissions')
    gl_lists += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.xml')] if os.path.isdir(d) else []
bad = 0; allow = {}
for src, rel in ADD:
    b = sh('aapt', 'dump', 'badging', src)
    pkg = re.search(r"package: name='([^']*)'.*versionName='([^']*)'", b)
    need = sorted(set(re.findall(r"^uses-library:'([^']+)'", b, flags=re.M)))
    missing = [x for x in need if x not in declared]
    put(src, rel)
    perms = set(); deny = set()
    for f in gl_lists:
        try:
            for pp in ET.parse(f).getroot().iter('privapp-permissions'):
                if pp.get('package') == pkg.group(1):
                    perms |= {p.get('name') for p in pp.findall('permission')}; deny |= {p.get('name') for p in pp.findall('deny-permission')}
        except ET.ParseError:
            pass
    allow[pkg.group(1)] = (sorted(perms), sorted(deny))
    report['added'].append({'package': pkg.group(1), 'version': pkg.group(2), 'path': rel, 'requiredLibraries': need, 'librariesNotDeclaredInBase': missing,
                            'allowlisted': len(perms)})
    print(pkg.group(1), pkg.group(2), rel, 'libs-missing=%s' % (missing or '-'))
    bad += bool(missing)
x = ['<?xml version="1.0" encoding="utf-8"?>', '<!-- HyperOS4-munch milestone 2.4: allowlist of the Global App Vault; entries copied from the official Global ROM lists -->', '<permissions>']
for pkg, (perms, deny) in sorted(allow.items()):
    x.append('    <privapp-permissions package="%s">' % pkg)
    x += ['        <permission name="%s"/>' % p for p in perms] + ['        <deny-permission name="%s"/>' % p for p in deny]
    x.append('    </privapp-permissions>')
x.append('</permissions>')
os.makedirs(P + '/etc/permissions')
al = P + '/etc/permissions/privapp-permissions-munch-m24.xml'
open(al, 'w', encoding='utf-8').write('\n'.join(x) + '\n')
for src, rel in ADD:
    r = subprocess.run(['python3', '/tools/apktools/privapp-allowlist-check.py', '/cn/system/framework/framework-res.apk', os.path.join(P, rel), al], capture_output=True, text=True)
    print('  allowlist', r.stdout.strip()); report['checks'].append(r.stdout.strip()); bad += r.returncode != 0

# device features: add support_aod_fullscreen right after support_aod (file pulled read-only from the device = product v16 file)
src = '/w/product-v17/in/munch.xml'
s = open(src, encoding='utf-8', newline='').read()
if 'support_aod_fullscreen' in s: sys.exit('munch.xml already has support_aod_fullscreen')
m = re.search(r'([ \t]*)<bool name="support_aod">true</bool>(\r?\n)', s)
if not m or s.count('<bool name="support_aod">') != 1: sys.exit('support_aod anchor not unique')
ins = '%s<!-- HyperOS4-munch M2.4: full-screen (wallpaper) AOD style, as in pudding.xml -->%s%s<bool name="support_aod_fullscreen">true</bool>%s' % (m.group(1), m.group(2), m.group(1), m.group(2))
s = s[:m.end()] + ins + s[m.end():]
ET.fromstring(s.encode('utf-8'))
os.makedirs(P + '/etc/device_features')
open(P + '/etc/device_features/munch.xml', 'w', encoding='utf-8', newline='').write(s)

refs = []; replaced = []
for dp, _, fns in os.walk(P):
    for f in sorted(fns):
        rel = os.path.relpath(os.path.join(dp, f), P)
        if rel in base and not any(rel.startswith(r + '/') for r in REMOVE):
            replaced.append(rel); continue
        key = next((k for k in sorted(SIBLING, key=len, reverse=True) if rel.startswith(k + '/')), None)
        if not key: sys.exit('no sibling rule for ' + rel)
        refs.append(rel + '=' + SIBLING[key])
open('/w/product-v17/args.txt', 'w').write(' '.join(REMOVE + sorted(refs)) + '\n')
report['productReplacedInPlace'] = sorted(replaced); report['productNewFiles'] = sorted(refs)
json.dump(report, open('/w/product-v17/m24-prepare-report.json', 'w'), indent=1)
print('product: %d removals, %d new files, replaced in place %s' % (len(REMOVE), len(refs), sorted(replaced)))
sys.exit(1 if bad else 0)
