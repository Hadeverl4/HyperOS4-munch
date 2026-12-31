#!/usr/bin/env python3
"""Milestone 2.2: stage the overlay directories for product v15 and system_ext v4 and print the
rebuild-remove.py arguments (PC only, nothing is flashed).

Container hyperos4-apk:local --network none:
  /g (Global ROM, ro)  /c (donor-product, stock-product, ro)  /cn/system /cn/system_ext (ro)
  /tools (tools/compat-lab, ro)  /w (work/compat-lab, rw)
Base images: product v14, system_ext v3.
"""
import json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

P = '/w/product-v15/overlay-product'; SE = '/w/system_ext-v4/overlay'
for d in (P, SE):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
m14 = json.load(open('/w/product-v14/out/product.manifest-after.json'))
se3 = json.load(open('/w/system_ext-v3/out/system_ext.manifest-after.json'))

# Global APK -> path in product (APK only: the Global oat files belong to another boot image)
ADD = [
 ('/g/mi_ext/product/priv-app/MiuiMmsGlobal/MiuiMmsGlobal.apk', 'priv-app/MiuiMmsGlobal/MiuiMmsGlobal.apk'),
 ('/g/product/priv-app/MIUIGalleryGlobal/MIUIGalleryGlobal.apk', 'priv-app/MIUIGalleryGlobal/MIUIGalleryGlobal.apk'),
 ('/g/product/app/HyperGalleryPluginGlobal/HyperGalleryPluginGlobal.apk', 'app/HyperGalleryPluginGlobal/HyperGalleryPluginGlobal.apk'),
 ('/g/product/data-app/MIMediaEditorGlobal/MIMediaEditorGlobal.apk', 'data-app/MIMediaEditorGlobal/MIMediaEditorGlobal.apk'),
 ('/g/product/app/MIUIXiaomiAccountGlobal/MIUIXiaomiAccountGlobal.apk', 'app/MIUIXiaomiAccountGlobal/MIUIXiaomiAccountGlobal.apk'),
 ('/g/product/app/XiaomiServiceFrameworkGlobal/XiaomiServiceFrameworkGlobal.apk', 'app/XiaomiServiceFrameworkGlobal/XiaomiServiceFrameworkGlobal.apk'),
 ('/g/product/priv-app/MIUIAccessibility/MIUIAccessibility.apk', 'priv-app/MIUIAccessibility/MIUIAccessibility.apk'),
 ('/g/product/app/MIUIThemeManagerGlobal/MIUIThemeManagerGlobal.apk', 'app/MIUIThemeManagerGlobal/MIUIThemeManagerGlobal.apk'),
 ('/g/product/data-app/MIUIScreenRecorder/MIUIScreenRecorder.apk', 'data-app/MIUIScreenRecorder/MIUIScreenRecorder.apk'),
 ('/g/mi_ext/product/data-app/XMRemoteController/XMRemoteController.apk', 'data-app/XMRemoteController/XMRemoteController.apk'),
 ('/g/mi_ext/product/data-app/SmartHome/SmartHome.apk', 'data-app/SmartHome/SmartHome.apk'),
 ('/g/mi_ext/product/data-app/MIUIHuanjiGlobal/MIUIHuanjiGlobal.apk', 'data-app/MIUIHuanjiGlobal/MIUIHuanjiGlobal.apk'),
 ('/g/product/data-app/MIUIWeatherGlobal/MIUIWeatherGlobal.apk', 'data-app/MIUIWeatherGlobal/MIUIWeatherGlobal.apk'),
 ('/g/product/priv-app/MIUICleanMasterGlobal-cleaner/MIUICleanMasterGlobal-cleaner.apk', 'priv-app/MIUICleanMasterGlobal-cleaner/MIUICleanMasterGlobal-cleaner.apk'),
 ('/g/mi_ext/product/priv-app/MIUIYellowPageGlobal/MIUIYellowPageGlobal.apk', 'priv-app/MIUIYellowPageGlobal/MIUIYellowPageGlobal.apk'),
]
REMOVE = [
 # replaced by the Global build added above
 'priv-app/MiuiMms', 'data-app/MIUIGallery', 'data-app/HyperGalleryPluginCn', 'data-app/MiMediaEditor', 'app/MIUIXiaomiAccount',
 'app/split-XiaomiServiceFrameworkCN', 'priv-app/MIUIAccessibility/oat', 'app/MIUIThemeManager', 'data-app/MIUIHuanji', 'data-app/MIUIWeather',
 'data-app/MIUICleanMaster', 'priv-app/MIUIYellowPage',
 # China-only packages that xiaomi.eu removes as well (logs/compat-lab/eu-keep-replace-remove-v1.md)
 'data-app/MIUIThemeStore', 'priv-app/MIUIQuickSearchBox', 'priv-app/MIUIContentExtension', 'priv-app/RegService', 'data-app/MIUISecurityManager',
 'app/ThirdAppAssistant', 'app/MITSMClient', 'app/MIUIReporter', 'priv-app/NewCall', 'app/WMService', 'app/system', 'app/MIUIAiasstService',
 'priv-app/Toolbox', 'app/MIUISuperMarket', 'priv-app/MetokNLP', 'app/MiGameService_GameAI',
]
SIBLING = {'overlay': 'overlay/MunchDeviceAndroidOverlay3.apk', 'app': 'app/MIUISystemUIPlugin/MIUISystemUIPlugin.apk',
           'priv-app': 'priv-app/MiuiCamera/MiuiCamera.apk', 'data-app': 'data-app/MIUINotes/MIUINotes.apk',
           'etc/permissions': 'etc/permissions/privapp-permissions-product.xml'}
for r in REMOVE:
    if r not in m14: sys.exit('not in product v14: ' + r)
for s in SIBLING.values():
    if s not in m14 or any(s == r or s.startswith(r + '/') for r in REMOVE): sys.exit('bad sibling: ' + s)


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout


def put(src, rel, root=P):
    d = os.path.join(root, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)


report = {'added': [], 'removed': REMOVE, 'checks': []}
# ---- 1. apps
declared = {'micloud-sdk'}   # declared by the RtMiCloudSDK APK (system_ext/priv-app) with a <library> tag, not by an XML file; the CN apps require it too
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
allow = {}
bad = 0
for src, rel in ADD:
    b = sh('aapt', 'dump', 'badging', src)
    pkg = re.search(r"package: name='([^']*)'.*versionName='([^']*)'", b)
    need = sorted(set(re.findall(r"^uses-library:'([^']+)'", b, flags=re.M)))
    missing = [x for x in need if x not in declared]
    put(src, rel)
    e = {'package': pkg.group(1), 'version': pkg.group(2), 'path': rel, 'replacesInPlace': rel in m14, 'requiredLibraries': need, 'librariesNotDeclaredInBase': missing}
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
    print('%-34s %-24s %-62s libs-missing=%s' % (e['package'], e['version'][:24], rel, missing or '-'))
    bad += bool(missing)
x = ['<?xml version="1.0" encoding="utf-8"?>', '<!-- HyperOS4-munch milestone 2.2: allowlists of the Global priv-apps placed in product; entries copied from the official Global ROM lists -->', '<permissions>']
for pkg, (perms, deny) in sorted(allow.items()):
    x.append('    <privapp-permissions package="%s">' % pkg)
    x += ['        <permission name="%s"/>' % p for p in perms] + ['        <deny-permission name="%s"/>' % p for p in deny]
    x.append('    </privapp-permissions>')
x.append('</permissions>')
os.makedirs(P + '/etc/permissions')
al = P + '/etc/permissions/privapp-permissions-munch-m22.xml'
open(al, 'w', encoding='utf-8').write('\n'.join(x) + '\n')
for src, rel in ADD:
    if rel.startswith('priv-app/'):
        r = subprocess.run(['python3', '/tools/apktools/privapp-allowlist-check.py', '/cn/system/framework/framework-res.apk', os.path.join(P, rel), al], capture_output=True, text=True)
        print('  allowlist', r.stdout.strip().replace('\n', ' | ')[:300])
        report['checks'].append(r.stdout.strip()); bad += r.returncode != 0
# ---- 2. font: the international flag makes MultiLangHelper use MiSansLatinVF.ttf first; give it the full Mi Sans
put('/c/donor-product/fonts/MiSansVF.ttf', 'fonts/MiSansLatinVF.ttf')
# ---- 3. boot animation drawn for 1080x2400 (stock munch file) instead of pudding's 1220x2656
put('/w/bootanimation-hyperix/bootanimation.zip', 'media/bootanimation.zip')   # stock munch frames with the "Xiaomi HyperixOS" wordmark (make-bootanimation-hyperix.py)
# ---- 3b. list of removable preinstalled apps: follow the renamed / removed data-app directories
s = open('/c/donor-product/etc/removable_apk_info.xml', encoding='utf-8', newline='').read()
for old, new in (('/product/data-app/MiMediaEditor/MiMediaEditor.apk', '/product/data-app/MIMediaEditorGlobal/MIMediaEditorGlobal.apk'),
                 ('/product/data-app/MIUIHuanji/MIUIHuanji.apk', '/product/data-app/MIUIHuanjiGlobal/MIUIHuanjiGlobal.apk'),
                 ('/product/data-app/MIUIWeather/MIUIWeather.apk', '/product/data-app/MIUIWeatherGlobal/MIUIWeatherGlobal.apk')):
    if s.count('<item>%s</item>' % old) != 1: sys.exit('removable list: ' + old)
    s = s.replace(old, new)
for gone in ('com.miui.gallery', '/product/data-app/MIUIGallery/MIUIGallery.apk', 'com.hyper.gallery.plugin', '/product/data-app/HyperGalleryPluginCn/HyperGalleryPluginCn.apk',
             'com.miui.cleanmaster', '/product/data-app/MIUICleanMaster/MIUICleanMaster.apk', 'com.miui.securitymanager',
             '/product/data-app/MIUISecurityManager/MIUISecurityManager.apk', 'com.miui.themestore', '/product/data-app/MIUIThemeStore/MIUIThemeStore.apk'):
    pat = r'[ \t]*<item>%s</item>\r?\n' % re.escape(gone)
    n = len(re.findall(pat, s))
    if n != 1: sys.exit('removable list: %s x%d' % (gone, n))
    s = re.sub(pat, '', s)
ET.fromstring('<r>' + s + '</r>')   # the file holds two top-level string-arrays
os.makedirs(P + '/etc', exist_ok=True)
open(P + '/etc/removable_apk_info.xml', 'w', encoding='utf-8', newline='').write(s)
# ---- 4. overlays v4
for f in ('MunchDevicePluginOverlay4.apk', 'MunchSettingsLogoOverlay4.apk'):
    put('/w/overlays-munch-v4/out/' + f, 'overlay/' + f)
# ---- product arguments
refs = []; replaced = []
for dp, _, fns in os.walk(P):
    for f in sorted(fns):
        rel = os.path.relpath(os.path.join(dp, f), P)
        if rel in m14 and not any(rel.startswith(r + '/') for r in REMOVE):
            replaced.append(rel); continue
        key = next((k for k in sorted(SIBLING, key=len, reverse=True) if rel.startswith(k + '/')), None)
        if not key: sys.exit('no sibling rule for ' + rel)
        refs.append(rel + '=' + SIBLING[key])
open('/w/product-v15/args.txt', 'w').write(' '.join(REMOVE + sorted(refs)) + '\n')
report['productReplacedInPlace'] = sorted(replaced); report['productNewFiles'] = sorted(refs)
# ---- 5. system_ext: region folders of the Global ROM (the Settings region list is the list of these folders)
n = 0; srefs = []
for cc in sorted(os.listdir('/g/system_ext/etc/cust')):
    s = '/g/system_ext/etc/cust/%s/cust.prop' % cc
    if not os.path.isfile(s): sys.exit('unexpected cust entry ' + cc)
    rel = 'etc/cust/%s/cust.prop' % cc
    put(s, rel, SE); n += 1
    if rel not in se3: srefs.append(rel + '=etc/cust/cn/cust.prop')
if 'etc/cust/cn/cust.prop' not in se3: sys.exit('etc/cust/cn/cust.prop not in system_ext v3')
# (the shared library global-cleaner-empty.jar needed by the Global CleanMaster is already declared by platform-miui.xml of the CN system_ext)
still = sorted({x for e in report['added'] for x in e['librariesNotDeclaredInBase']})
if still: sys.exit('libraries missing in the base: %s' % still)
open('/w/system_ext-v4/args.txt', 'w').write(' '.join(sorted(srefs)) + '\n')
report['systemExtRegions'] = n
json.dump(report, open('/w/product-v15/m22-prepare-report.json', 'w'), indent=1)
print('product: %d removals, %d new files, %d replaced in place %s' % (len(REMOVE), len(refs), len(replaced), sorted(replaced)))
print('system_ext: %d region folders, %d new' % (n, len(srefs)))
sys.exit(1 if bad else 0)
