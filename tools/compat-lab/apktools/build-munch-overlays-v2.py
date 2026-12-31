#!/usr/bin/env python3
"""Second set of munch hardware overlays (PC TEST ARTIFACTS, test-key signed).

build-munch-overlays.py only covered names present in BOTH the donor overlay and the
stock munch overlay. This set adds stock-munch-only names, restricted to names that
  * the KiProject reference (boots on this device with Android 17) also carries in the
    same overlay file (logs/compat-lab/ki-overlay-compare-v1.json, kiOnly with a stock value), and
  * exist with the same type in the CN donor target package (checked in its resources.arsc).
Values are taken verbatim from the STOCK munch overlay (not from KiProject).
Container hyperos4-apk:local, --network none: /c content volume, /cn/system, /cn/system_ext,
/cmp/ki-overlay-compare-v1.json, /tools, /key (ro), /out
"""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
import xml.etree.ElementTree as ET
sys.path.insert(0, '/tools')
from arsc import Table, manifest_package

STOCK = '/c/stock-product/overlay'
PLAN = [  # new overlay, package suffix, priority, stock source apk
    ('MunchDeviceAndroidOverlay2', 'android2', 3001, 'AospFrameworkResOverlay.apk'),
    ('MunchDeviceMiuiOverlay2', 'miui2', 3001, 'MiuiFrameworkResOverlay.apk'),
]
cmp_ = json.load(open('/cmp/ki-overlay-compare-v1.json'))
W = '/tmp/ovl2'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
ks = '/key/testkey.p12'


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1200:]))
    return r.stdout + r.stderr


def find_target(pkgname):
    for root in ('/cn/system/framework', '/cn/system_ext/framework', '/cn/system_ext', '/cn/system', '/c/donor-product'):
        for dp, _, fs in os.walk(root):
            if '/overlay' in dp: continue
            for f in fs:
                if not f.endswith('.apk'): continue
                try:
                    if manifest_package(zipfile.ZipFile(os.path.join(dp, f)).read('AndroidManifest.xml')) == pkgname: return os.path.join(dp, f)
                except Exception:
                    continue
    return None


def dump(a):
    o = run('aapt', 'dump', '--values', 'resources', a); dd = {}; cfg = cur = None
    for line in o.splitlines():
        m = re.match(r'\s+config (.*):$', line)
        if m: cfg = re.sub(r'-v\d+$', '', m.group(1).strip()); cur = None; continue
        m = re.match(r'\s+resource 0x[0-9a-f]+ [^:]+:([^:]+): (.*)$', line)
        if m:
            cur = (m.group(1), cfg)
            dd[cur] = [re.sub(r't=0x[0-9a-f]+ d=0x[0-9a-f]{8} |\(s=0x[0-9a-f]+ r=0x[0-9a-f]+\)', '', m.group(2)).strip()]; continue
        if cur and line.startswith('          '):
            dd[cur].append(re.sub(r'\(Key=0x[0-9a-f]{8}\)|d=0x[0-9a-f]{8} ', '', line.strip()))
    return dd


report = {'status': 'PC_TEST_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE', 'overlays': []}
for name, suffix, prio, apk in PLAN:
    d = os.path.join(W, 'dec_' + apk)
    run('apktool', 'd', '-s', '-f', '-o', d, os.path.join(STOCK, apk))
    target = re.search(r'targetPackage="([^"]+)"', open(os.path.join(d, 'AndroidManifest.xml'), encoding='utf-8').read()).group(1)
    tapk = find_target(target)
    if not tapk: sys.exit('no CN package named %s for %s' % (target, apk))
    names = Table(zipfile.ZipFile(tapk).read('resources.arsc'), (), all_names=True).pkgs[0]['names']
    want = {k for k, v in cmp_[apk]['kiOnly'].items() if v['stockMunch'] is not None}
    exist = {k for k in want if tuple(k.split('/', 1)) in names}
    res = os.path.join(W, name, 'res'); os.makedirs(res)
    per_dir = {}; picked = []; found = set()
    for vd in sorted(x for x in os.listdir(os.path.join(d, 'res')) if x.startswith('values')):
        for fn in sorted(os.listdir(os.path.join(d, 'res', vd))):
            if fn == 'public.xml': continue
            for el in ET.parse(os.path.join(d, 'res', vd, fn)).getroot():
                typ = el.get('type') if el.tag == 'item' else {'integer-array': 'array', 'string-array': 'array'}.get(el.tag, el.tag)
                key = '%s/%s' % (typ, el.get('name'))
                if key in exist:
                    per_dir.setdefault(vd, []).append(el); found.add(key); picked.append({'name': key, 'config': vd})
    if found != exist: sys.exit('not located in decoded stock overlay: %s' % sorted(exist - found))
    for vd, els in per_dir.items():
        os.makedirs(os.path.join(res, vd), exist_ok=True)
        root = ET.Element('resources'); root.extend(els)
        ET.ElementTree(root).write(os.path.join(res, vd, 'munch.xml'), encoding='utf-8', xml_declaration=True)
    pkg = 'com.hyperos4munch.overlay.' + suffix
    man = os.path.join(W, name, 'AndroidManifest.xml')
    open(man, 'w').write('<?xml version="1.0" encoding="utf-8"?>\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="%s" android:versionCode="1" android:versionName="1">\n'
        '    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>\n'
        '    <overlay android:targetPackage="%s" android:priority="%d" android:isStatic="true"/>\n'
        '    <application android:hasCode="false"/>\n</manifest>\n' % (pkg, target, prio))
    fw = os.path.expanduser('~/.local/share/apktool/framework/1.apk')
    unsigned = os.path.join(W, name + '.unsigned.apk'); aligned = os.path.join(W, name + '.aligned.apk')
    run('aapt', 'package', '-f', '-M', man, '-S', res, '-I', fw, '-F', unsigned)
    run('zipalign', '-f', '4', unsigned, aligned)
    out = '/out/%s.apk' % name
    run('apksigner', 'sign', '--ks', ks, '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, aligned)
    if os.path.exists(out + '.idsig'): os.remove(out + '.idsig')
    run('apksigner', 'verify', out)
    built = dump(out); st = dump(os.path.join(STOCK, apk)); bad = []
    for (n, cfg), v in st.items():
        if n in exist:
            b = built.get((n, cfg))
            if b != v and not (b and len(b) == len(v) and b[1:] == v[1:]):
                bad.append([n, cfg, v[:3], (b or ['MISSING'])[:3]])
    report['overlays'].append({'file': name + '.apk', 'package': pkg, 'target': target, 'targetApk': tapk, 'priority': prio, 'isStatic': True,
        'fromStockOverlay': apk, 'resources': sorted(exist), 'kiNamesWithStockValueNotInCnTarget': sorted(want - exist),
        'entries': len(picked), 'configs': sorted(per_dir), 'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(),
        'bytes': os.path.getsize(out), 'valueMismatches': bad})
    print('%s -> %s (%s): %d names of %d wanted, entries %d, mismatches %d' % (name, target, tapk, len(exist), len(want), len(picked), len(bad)))
report['signer'] = 'self-generated PC test key (work/compat-lab/overlays-munch-v1/key); NOT a platform or release key'
json.dump(report, open('/out/report.json', 'w'), indent=1)
if any(o['valueMismatches'] for o in report['overlays']): sys.exit('VALUE MISMATCH between built overlay and stock munch overlay')
print('OK overlays v2')
