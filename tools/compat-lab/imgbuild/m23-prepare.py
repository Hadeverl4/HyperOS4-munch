#!/usr/bin/env python3
"""Milestone 2.3: stage the overlay directory for product v16 (base: product v15) and print the
rebuild-remove.py arguments (PC only, nothing is flashed).

Owner decision 2026-11-25: stay on the CN base, replace every remaining CN-flavour app that has a Global build by the
Global build (dialer / contacts / messages stay Xiaomi's), Xiaomi look for the permission dialogs, Google setup pages kept.
Also carries the brightness fix (MiuiFrameworkResOverlay.apk rebuilt with munch values, overlays-munch-v5).

Container hyperos4-apk:local --network none:
  /g (Global ROM, ro)  /c (donor-product, ro)  /cn/system /cn/system_ext (ro)  /tools (tools/compat-lab, ro)  /w (work/compat-lab, rw)
"""
import json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

P = '/w/product-v16/overlay-product'
shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
base = json.load(open('/w/product-v15/out/product.manifest-after.json'))

G, M = '/g/product/', '/g/mi_ext/product/'
def same(root, sub, name, dst=None):   # <root><sub>/<name>/<name>.apk -> <dst or sub>/<name>/<name>.apk
    return (root + '%s/%s/%s.apk' % (sub, name, name), '%s/%s/%s.apk' % (dst or sub, name, name))
ADD = [
 # group 1: user apps
 same(G, 'data-app', 'MIUIDeskClockGlobal'), same(G, 'data-app', 'MIUICalculatorGlobal'), same(M, 'data-app', 'MIUICompassGlobal'),
 same(M, 'data-app', 'MIUISoundRecorderTargetSdk30Global'), same(M, 'data-app', 'MIUINotes'), same(M, 'data-app', 'MiuiScanner'),
 same(G, 'app', 'MediaViewerGlobal'), same(G, 'app', 'MiuixEditor_global'), same(G, 'app', 'MIUIFileExplorerGlobal'),
 same(G, 'data-app', 'MiGalleryLockScreenGlobalOs4'), same(G, 'priv-app', 'MIServiceGlobal'), same(M, 'data-app', 'MiuiCalendarGlobal'),
 same(G, 'app', 'Calendar'),
 # group 2: Xiaomi background services
 same(G, 'app', 'MIUICloudServiceGlobal'), same(G, 'priv-app', 'MIUICloudBackupGlobal'), same(G, 'app', 'MIUIMiCloudSyncGlobal'),
 same(G, 'priv-app', 'MiuiFindDevice'), same(G, 'priv-app', 'MIShareGlobal'), same(G, 'app', 'MiLinkOS4Global'),
 same(G, 'app', 'XiaomiSimActivateServiceGlobal'), same(G, 'app', 'MIUIGuardProviderGlobal'), same(G, 'app', 'MiBugReportOS4Global'),
 same(G, 'app', 'XMSFKeeperAll'), same(G, 'app', 'AiAsstVision'), same(G, 'app', 'MiSightServiceGlobal'),
 # group 3: system core
 same(G, 'priv-app', 'MIUISecurityCenterGlobal'), same(G, 'app', 'MIUISecurityAdd'),
]
REMOVE = [
 # replaced by the Global build added above
 'data-app/MIUIDeskClock', 'data-app/MIUICalculator', 'data-app/MIUICompass', 'data-app/MIUISoundRecorderTargetSdk30', 'app/MediaViewer',
 'app/MiuixEditor', 'app/MIUIFileExplorer', 'data-app/MIGalleryLockscreen', 'data-app/MIService', 'data-app/MIUICalendar',
 'app/MIUICloudService', 'priv-app/MIUICloudBackup', 'app/MIUIMiCloudSync', 'priv-app/MIUIFindDeviceCN', 'priv-app/MIShare', 'app/MiLinkOS4Cn',
 'app/XiaomiSimActivateServiceCn', 'app/MIUIGuardProvider', 'app/MiBugReportOS4', 'app/XMSFKeeperCN', 'app/AiasstVision', 'app/MiSightServiceCn',
 'priv-app/MIUISecurityCenter', 'app/MIUISecurityAdd/oat',
 # China-only, no Global counterpart
 'data-app/MIUIEmail', 'data-app/MIUIBestPhotos', 'priv-app/AutoRegistration',
]
SIBLING = {'overlay': 'overlay/MunchDeviceAndroidOverlay3.apk', 'app': 'app/MIUISystemUIPlugin/MIUISystemUIPlugin.apk',
           'priv-app': 'priv-app/MiuiCamera/MiuiCamera.apk', 'data-app': 'data-app/MIUINotes/MIUINotes.apk',
           'etc/permissions': 'etc/permissions/privapp-permissions-product.xml'}
for r in REMOVE:
    if r not in base: sys.exit('not in product v15: ' + r)
for s in SIBLING.values():
    if s not in base or any(s == r or s.startswith(r + '/') for r in REMOVE): sys.exit('bad sibling: ' + s)
for src, rel in ADD:
    if not os.path.isfile(src): sys.exit('missing in the Global ROM: ' + src)


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout


def put(src, rel):
    d = os.path.join(P, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)


report = {'added': [], 'removed': REMOVE, 'checks': [], 'notes': []}
declared = {'micloud-sdk'}   # declared by the RtMiCloudSDK APK (system_ext/priv-app) with a <library> tag
if not os.path.isfile('/cn/system_ext/priv-app/RtMiCloudSDK/RtMiCloudSDK.apk'): sys.exit('RtMiCloudSDK missing')
for root in ('/cn/system', '/cn/system_ext', '/c/donor-product', '/c/donor-mi_ext', '/c/donor-mi_ext/product'):
    d = os.path.join(root, 'etc/permissions')
    for f in (os.listdir(d) if os.path.isdir(d) else []):
        if f.endswith('.xml'):
            declared |= set(re.findall(r'<library[^>]*?name="([^"]+)"', open(os.path.join(d, f), errors='replace').read()))
gl_lists = []
for root in ('/g/product', '/g/mi_ext/product', '/g/system_ext', '/g/system/system'):
    d = os.path.join(root, 'etc/permissions')
    gl_lists += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.xml')] if os.path.isdir(d) else []
# packages of the base that stay: a Global package must not collide with a package kept elsewhere in product v15
allow = {}; bad = 0; pkgs = {}
for src, rel in ADD:
    b = sh('aapt', 'dump', 'badging', src)
    pkg = re.search(r"package: name='([^']*)'.*versionName='([^']*)'", b)
    lab = re.search(r"^application-label:'([^']*)'", b, flags=re.M)
    need = sorted(set(re.findall(r"^uses-library:'([^']+)'", b, flags=re.M)))
    missing = [x for x in need if x not in declared]
    xt = sh('aapt', 'dump', 'xmltree', src, 'AndroidManifest.xml')
    su = re.search(r'android:sharedUserId\(0x0101000b\)="([^"]+)"', xt)
    put(src, rel)
    e = {'package': pkg.group(1), 'version': pkg.group(2), 'label': lab.group(1) if lab else None, 'path': rel, 'replacesInPlace': rel in base,
         'sharedUserId': su.group(1) if su else None, 'requiredLibraries': need, 'librariesNotDeclaredInBase': missing, 'bytes': os.path.getsize(src)}
    if pkg.group(1) in pkgs: sys.exit('package twice in ADD: ' + pkg.group(1))
    pkgs[pkg.group(1)] = rel
    if rel.startswith('priv-app/'):
        perms = set(); deny = set()
        for f in gl_lists:
            try:
                for pp in ET.parse(f).getroot().iter('privapp-permissions'):
                    if pp.get('package') == pkg.group(1):
                        perms |= {p.get('name') for p in pp.findall('permission')}; deny |= {p.get('name') for p in pp.findall('deny-permission')}
            except ET.ParseError:
                pass
        allow[pkg.group(1)] = (sorted(perms), sorted(deny)); e['allowlisted'] = len(perms)
    report['added'].append(e)
    print('%-36s %-22s %-18s %-64s libs-missing=%s' % (e['package'], e['version'][:22], (e['label'] or '')[:18], rel, missing or '-'))
    bad += bool(missing)
x = ['<?xml version="1.0" encoding="utf-8"?>', '<!-- HyperOS4-munch milestone 2.3: allowlists of the Global priv-apps placed in product; entries copied from the official Global ROM lists -->', '<permissions>']
for pkg, (perms, deny) in sorted(allow.items()):
    x.append('    <privapp-permissions package="%s">' % pkg)
    x += ['        <permission name="%s"/>' % p for p in perms] + ['        <deny-permission name="%s"/>' % p for p in deny]
    x.append('    </privapp-permissions>')
x.append('</permissions>')
os.makedirs(P + '/etc/permissions')
al = P + '/etc/permissions/privapp-permissions-munch-m23.xml'
open(al, 'w', encoding='utf-8').write('\n'.join(x) + '\n')
for src, rel in ADD:
    if rel.startswith('priv-app/'):
        r = subprocess.run(['python3', '/tools/apktools/privapp-allowlist-check.py', '/cn/system/framework/framework-res.apk', os.path.join(P, rel), al], capture_output=True, text=True)
        print('  allowlist', r.stdout.strip().replace('\n', ' | ')[:300])
        report['checks'].append(r.stdout.strip()); bad += r.returncode != 0

# ---- list of removable preinstalled apps: follow the renamed / removed data-app directories (start from the v15 file)
s = open('/w/product-v15/overlay-product/etc/removable_apk_info.xml', encoding='utf-8', newline='').read()
def swap(old, new, must=True):
    global s
    n = s.count('<item>%s</item>' % old)
    if n != 1:
        if must: sys.exit('removable list: %s x%d' % (old, n))
        report['notes'].append('removable list: %s x%d, left as is' % (old, n)); return
    s = s.replace('<item>%s</item>' % old, '<item>%s</item>' % new)
def drop(item, must=True):
    global s
    pat = r'[ \t]*<item>%s</item>\r?\n' % re.escape(item); n = len(re.findall(pat, s))
    if n != 1:
        if must: sys.exit('removable list: %s x%d' % (item, n))
        report['notes'].append('removable list: %s x%d, nothing dropped' % (item, n)); return
    s = re.sub(pat, '', s)
D = '/product/data-app/'
swap(D + 'MIUIDeskClock/MIUIDeskClock.apk', D + 'MIUIDeskClockGlobal/MIUIDeskClockGlobal.apk')
swap(D + 'MIUICalculator/MIUICalculator.apk', D + 'MIUICalculatorGlobal/MIUICalculatorGlobal.apk')
swap(D + 'MIUICompass/MIUICompass.apk', D + 'MIUICompassGlobal/MIUICompassGlobal.apk')
swap(D + 'MIUISoundRecorderTargetSdk30/MIUISoundRecorderTargetSdk30.apk', D + 'MIUISoundRecorderTargetSdk30Global/MIUISoundRecorderTargetSdk30Global.apk')
swap(D + 'MIUICalendar/MIUICalendar.apk', D + 'MiuiCalendarGlobal/MiuiCalendarGlobal.apk')
swap('com.android.calendar', 'com.xiaomi.calendar', must=False)
swap(D + 'MIGalleryLockscreen/MIGalleryLockscreen.apk', D + 'MiGalleryLockScreenGlobalOs4/MiGalleryLockScreenGlobalOs4.apk')
swap('com.mfashiongallery.emag', 'com.miui.android.fashiongallery', must=False)
for path, pkg in ((D + 'MIService/MIService.apk', 'com.miui.miservice'), (D + 'MIUIEmail/MIUIEmail.apk', 'com.android.email'),
                  (D + 'MIUIBestPhotos/MIUIBestPhotos.apk', 'com.xiaomi.bestphotos')):
    drop(path); drop(pkg, must=False)
ET.fromstring('<r>' + s + '</r>')
os.makedirs(P + '/etc', exist_ok=True)
open(P + '/etc/removable_apk_info.xml', 'w', encoding='utf-8', newline='').write(s)

# ---- overlays: brightness fix (in place, fixed path read by libmiui_runtime) and the Xiaomi permission dialog styles
put('/w/overlays-munch-v5/out/MiuiFrameworkResOverlay.apk', 'overlay/MiuiFrameworkResOverlay.apk')
put('/w/overlays-munch-v6/out/MiuiPermissionControllerOverlay.apk', 'overlay/MiuiPermissionControllerOverlay.apk')
if 'overlay/MiuiFrameworkResOverlay.apk' not in base or 'overlay/MiuiPermissionControllerOverlay.apk' in base: sys.exit('overlay base state unexpected')

refs = []; replaced = []
for dp, _, fns in os.walk(P):
    for f in sorted(fns):
        rel = os.path.relpath(os.path.join(dp, f), P)
        if rel in base and not any(rel.startswith(r + '/') for r in REMOVE):
            replaced.append(rel); continue
        key = next((k for k in sorted(SIBLING, key=len, reverse=True) if rel.startswith(k + '/')), None)
        if not key: sys.exit('no sibling rule for ' + rel)
        if rel.count('/') > key.count('/') + 2: sys.exit('more than one new directory level: ' + rel)
        refs.append(rel + '=' + SIBLING[key])
open('/w/product-v16/args.txt', 'w').write(' '.join(REMOVE + sorted(refs)) + '\n')
report['productReplacedInPlace'] = sorted(replaced); report['productNewFiles'] = sorted(refs)
still = sorted({x for e in report['added'] for x in e['librariesNotDeclaredInBase']})
report['librariesMissing'] = still
json.dump(report, open('/w/product-v16/m23-prepare-report.json', 'w'), indent=1)
print('product: %d removals, %d new files, %d replaced in place %s' % (len(REMOVE), len(refs), len(replaced), sorted(replaced)))
print('notes:', report['notes'])
print('added bytes: %.0f MB' % (sum(e['bytes'] for e in report['added']) / 1e6))
if still: sys.exit('libraries missing in the base: %s' % still)
sys.exit(1 if bad else 0)
