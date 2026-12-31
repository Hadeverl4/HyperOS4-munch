#!/usr/bin/env python3
"""M2.3: rebuild /product/overlay/MiuiFrameworkResOverlay.apk (package android.miui.overlay) = donor content with the
munch values of MunchDeviceMiuiOverlay + MunchDeviceMiuiOverlay2 merged in.

Why: libmiui_runtime (nativeCreateIdmapsForStaticOverlaysTargetingMiui) only creates idmaps for a FIXED list of paths
(/product/overlay/MiuiFrameworkResOverlay.apk, MiuiFrameworkTelephonyResOverlay.apk, MiuiDefaultConfigOverlay.apk,
CcmMiuiFrameworkResOverlay.apk, FrameworkExtResCustomizedRegionOverlay.apk, MiuiProcessResOverlay.apk), so the munch
overlays with other file names never reach system_server / SystemUI (measured: config_backlightBit 14 instead of 12).

Container hyperos4-apk:local --network none:  /in (ro: the 3 APKs)  /key (testkey.p12)  /out (rw)
PC TEST ARTIFACT, test-key signed.
"""
import copy, hashlib, json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

W = '/tmp/v5'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
DONOR = '/in/MiuiFrameworkResOverlay.apk'
MUNCH = ['/in/MunchDeviceMiuiOverlay.apk', '/in/MunchDeviceMiuiOverlay2.apk']   # later one wins

def run(*a):
    r = subprocess.run(a, capture_output=True, text=True, errors='replace')
    if r.returncode: sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1500:]))
    return r.stdout + r.stderr

def key(el):
    typ = el.get('type') if el.tag == 'item' else {'integer-array': 'array', 'string-array': 'array'}.get(el.tag, el.tag)
    return '%s/%s' % (typ, el.get('name'))

def decode(apk):
    d = os.path.join(W, 'dec_' + os.path.basename(apk)); run('apktool', 'd', '-s', '-f', '-o', d, apk); return d

def value_files(d):
    for vd in sorted(x for x in os.listdir(os.path.join(d, 'res')) if x.startswith('values')):
        for fn in sorted(os.listdir(os.path.join(d, 'res', vd))):
            if fn != 'public.xml': yield vd, os.path.join(d, 'res', vd, fn)

# munch values (default configuration only is expected)
munch = {}
for apk in MUNCH:
    d = decode(apk)
    for vd, p in value_files(d):
        if vd != 'values': sys.exit('unexpected non-default config in %s: %s' % (apk, vd))
        for el in ET.parse(p).getroot(): munch[key(el)] = el

dd = decode(DONOR)
other = sorted(x for x in os.listdir(os.path.join(dd, 'res')) if not x.startswith('values'))
replaced, removed_cfg = [], []
seen = set()
for vd, p in list(value_files(dd)):
    t = ET.parse(p); root = t.getroot(); ch = False
    for i, el in enumerate(list(root)):
        k = key(el)
        if k in munch:
            if vd == 'values':
                root.remove(el); root.insert(i, copy.deepcopy(munch[k])); replaced.append(k); seen.add(k)
            else:
                root.remove(el); removed_cfg.append([k, vd])
            ch = True
    if ch: t.write(p, encoding='utf-8', xml_declaration=True)
added = sorted(set(munch) - seen)
if added:
    root = ET.Element('resources'); root.extend(copy.deepcopy(munch[k]) for k in added)
    ET.ElementTree(root).write(os.path.join(dd, 'res', 'values', 'munch_added.xml'), encoding='utf-8', xml_declaration=True)
for vd in os.listdir(os.path.join(dd, 'res')):
    p = os.path.join(dd, 'res', vd, 'public.xml')
    if os.path.exists(p): os.remove(p)

# manifest: same package / target / priority / static flag as the donor overlay
mt = run('aapt', 'dump', 'xmltree', DONOR, 'AndroidManifest.xml')
def attr(n, default=None):
    m = re.search(r'A: (?:android:)?%s(?:\(0x[0-9a-f]+\))?=(?:"([^"]*)"|\(type 0x[0-9a-f]+\)(0x[0-9a-f]+))' % n, mt)
    if not m: return default
    return m.group(1) if m.group(1) is not None else int(m.group(2), 16)
pkg, target, prio, static = attr('package'), attr('targetPackage'), attr('priority', 0), attr('isStatic', 0)
if pkg != 'android.miui.overlay' or target != 'com.miui.rom': sys.exit('unexpected donor manifest: %s -> %s' % (pkg, target))
man = os.path.join(W, 'AndroidManifest.xml')
open(man, 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="%s" android:versionCode="1" android:versionName="munch-m23">
    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>
    <overlay android:targetPackage="%s" android:priority="%d" android:isStatic="%s"/>
    <application android:hasCode="false"/>
</manifest>
''' % (pkg, target, prio, 'true' if static else 'false'))
fw = os.path.expanduser('~/.local/share/apktool/framework/1.apk')
un, al, out = W + '/u.apk', W + '/a.apk', '/out/MiuiFrameworkResOverlay.apk'
run('aapt', 'package', '-f', '-M', man, '-S', os.path.join(dd, 'res'), '-I', fw, '-F', un)
run('zipalign', '-f', '4', un, al)
run('apksigner', 'sign', '--ks', '/key/testkey.p12', '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, al)
if os.path.exists(out + '.idsig'): os.remove(out + '.idsig')
run('apksigner', 'verify', out)

# verify by value dump: munch names == munch overlays, every other donor name == donor
def dump(apk):
    o = run('aapt', 'dump', '--values', 'resources', apk); d = {}; cfg = cur = None
    for line in o.splitlines():
        m = re.match(r'\s+config (.*):$', line)
        if m: cfg = re.sub(r'-v\d+$', '', m.group(1).strip()); cur = None; continue
        m = re.match(r'\s+resource 0x[0-9a-f]+ [^:]+:([^:]+): (.*)$', line)
        if m: cur = (m.group(1), cfg); d[cur] = [m.group(2)]; continue
        if cur and line.startswith('          '): d[cur].append(line.strip())
    return d
norm = lambda x: [re.sub(r't=0x03 d=0x[0-9a-f]{8} |\(Key=0x[0-9a-f]{8}\)|^\(string\d*\) |Parent=0x[0-9a-f]+', '', y) for y in x] if x else x
built, don = dump(out), dump(DONOR)
mun = {}
for apk in MUNCH: mun.update(dump(apk))
bad = []
for (n, cfg), v in mun.items():
    b = built.get((n, cfg))
    if norm(b) != norm(v) and not (b and len(b) == len(v) and b[-1] == v[-1]): bad.append(['munch', n, cfg, v[:3], (b or ['MISSING'])[:3]])
mnames = {n for n, _ in mun}
for (n, cfg), v in don.items():
    if n in mnames: continue
    b = built.get((n, cfg))
    if norm(b) != norm(v) and not (b and len(b) == len(v) and b[-1] == v[-1]): bad.append(['donor', n, cfg, v[:3], (b or ['MISSING'])[:3]])
extra = sorted({n for n, _ in built} - {n for n, _ in don} - mnames)
changed = {n: {'donor': (don.get((n, c)) or ['ABSENT'])[-1], 'munch': v[-1]} for (n, c), v in sorted(mun.items())}
rep = {'status': 'PC_TEST_OVERLAY_TEST_KEY_NOT_FOR_RELEASE', 'file': 'MiuiFrameworkResOverlay.apk', 'package': pkg, 'target': target,
       'priority': prio, 'isStatic': bool(static), 'donorNames': len({n for n, _ in don}), 'builtNames': len({n for n, _ in built}),
       'replaced': sorted(replaced), 'added': added, 'removedFromOtherConfigs': removed_cfg, 'nonValueResDirs': other,
       'changedValues': changed, 'valueMismatches': bad, 'unexpectedNames': extra,
       'bytes': os.path.getsize(out), 'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest()}
json.dump(rep, open('/out/report.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != 'changedValues'}, indent=1)[:3000])
for n, v in changed.items(): print('%-48s %s  ->  %s' % (n, v['donor'][:40], v['munch'][:40]))
if bad or extra: sys.exit('VERIFY FAILED')
print('OK')
