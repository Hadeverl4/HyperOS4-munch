#!/usr/bin/env python3
"""Build small static runtime resource overlays (RRO) that put munch hardware
values on top of the donor's device overlays. PC TEST ARTIFACTS, test-key signed.

For every resource NAME that exists in BOTH the donor overlay and the stock
munch overlay of the same file name and whose default value DIFFERS
(logs/compat-lab/content/overlay-values.json), the stock munch value is taken
verbatim (all configurations present in the stock overlay) by decoding the
stock overlay with apktool and copying the XML elements. Donor overlays are
not modified; the new overlays simply have a higher priority.

Excluded on purpose: string/config_dozeComponent (software component name of
the donor SystemUI) and array/TIME_STAMP (build stamps).

Container hyperos4-apk:local, --network none:
  /c (content volume, ro)  /vals/overlay-values.json (ro)  /out (rw)  /key (rw: test keystore, created once)
"""
import hashlib, json, os, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

STOCK = '/c/stock-product/overlay'
PLAN = [  # new overlay, package suffix, target package, priority, [(stock source apk, excluded names)]
    ('MunchDeviceAndroidOverlay', 'android', 'android', 3000,
     [('DevicesAndroidOverlay.apk', {'string/config_dozeComponent'}), ('AospFrameworkResOverlay.apk', set())]),
    ('MunchDeviceMiuiOverlay', 'miui', 'com.miui.rom', 3000, [('MiuiFrameworkResOverlay.apk', set())]),
    ('MunchDeviceSystemUIOverlay', 'systemui', 'com.android.systemui', 3000, [('DevicesOverlay.apk', set())]),
]
vals = json.load(open('/vals/overlay-values.json'))
W = '/tmp/ovl'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)

def run(*a, **k):
    r = subprocess.run(a, capture_output=True, text=True, **k)
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1200:]))
    return r.stdout + r.stderr

ks = '/key/testkey.p12'
if not os.path.exists(ks):
    run('keytool', '-genkeypair', '-keystore', ks, '-storetype', 'PKCS12', '-storepass', 'android', '-keypass', 'android',
        '-alias', 'test', '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000', '-dname', 'CN=hyperos4-munch PC test key (not a release key)')

report = {'status': 'PC_TEST_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE', 'overlays': []}
decoded = {}
for name, suffix, target, prio, sources in PLAN:
    res = os.path.join(W, name, 'res'); os.makedirs(res)
    picked = []
    per_dir = {}
    for apk, excluded in sources:
        want = set(vals[apk]['diff']) - excluded - {'array/TIME_STAMP'}
        if apk not in decoded:
            d = os.path.join(W, 'dec_' + apk)
            run('apktool', 'd', '-s', '-f', '-o', d, os.path.join(STOCK, apk))
            decoded[apk] = d
        d = decoded[apk]
        found = set()
        for vd in sorted(x for x in os.listdir(os.path.join(d, 'res')) if x.startswith('values')):
            for fn in sorted(os.listdir(os.path.join(d, 'res', vd))):
                if fn == 'public.xml':
                    continue
                for el in ET.parse(os.path.join(d, 'res', vd, fn)).getroot():
                    typ = el.get('type') if el.tag == 'item' else {'integer-array': 'array', 'string-array': 'array'}.get(el.tag, el.tag)
                    key = '%s/%s' % (typ, el.get('name'))
                    if key in want:
                        per_dir.setdefault(vd, []).append(el); found.add(key)
                        picked.append({'name': key, 'config': vd, 'from': apk})
        missing = want - found
        if missing:
            sys.exit('could not locate in decoded stock overlay %s: %s' % (apk, sorted(missing)))
    for vd, els in per_dir.items():
        os.makedirs(os.path.join(res, vd), exist_ok=True)
        root = ET.Element('resources'); root.extend(els)
        ET.ElementTree(root).write(os.path.join(res, vd, 'munch.xml'), encoding='utf-8', xml_declaration=True)
    pkg = 'com.hyperos4munch.overlay.' + suffix
    man = os.path.join(W, name, 'AndroidManifest.xml')
    open(man, 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="%s" android:versionCode="1" android:versionName="1">
    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>
    <overlay android:targetPackage="%s" android:priority="%d" android:isStatic="true"/>
    <application android:hasCode="false"/>
</manifest>
''' % (pkg, target, prio))
    fw = os.path.expanduser('~/.local/share/apktool/framework/1.apk')
    unsigned = os.path.join(W, name + '.unsigned.apk'); aligned = os.path.join(W, name + '.aligned.apk')
    run('aapt', 'package', '-f', '-M', man, '-S', res, '-I', fw, '-F', unsigned)
    run('zipalign', '-f', '4', unsigned, aligned)
    out = '/out/%s.apk' % name
    run('apksigner', 'sign', '--ks', ks, '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, aligned)
    if os.path.exists(out + '.idsig'):
        os.remove(out + '.idsig')
    run('apksigner', 'verify', out)
    # verify: every picked default-config value in the built APK equals the stock overlay's value
    def dump(apk):
        o = run('aapt', 'dump', '--values', 'resources', apk); d = {}; cfg = cur = None
        for line in o.splitlines():
            m = re.match(r'\s+config (.*):$', line)
            if m: cfg = re.sub(r'-v\d+$', '', m.group(1).strip()); cur = None; continue  # aapt1 adds an implicit -vN qualifier
            m = re.match(r'\s+resource 0x[0-9a-f]+ [^:]+:([^:]+): (.*)$', line)
            if m: cur = (m.group(1), cfg); d[cur] = [re.sub(r'd=0x[0-9a-f]{8} ', '', m.group(2)) if '(string' in line or 'string8' in m.group(2) else m.group(2)]; continue
            if cur and line.startswith('          '): d[cur].append(line.strip())
        return d
    built = dump(out); bad = []
    for apk, _ in sources:
        st = dump(os.path.join(STOCK, apk))
        for (n, cfg), v in st.items():
            if any(p['name'] == n and p['from'] == apk for p in picked):
                b = built.get((n, cfg))
                # ignore string-pool indexes and bag key ids (aapt1 numbers array items 0x02000000+i, the stock
                # APK 0x01000001+i); element order and values are what the runtime reads for arrays
                norm = lambda x: [re.sub(r't=0x03 d=0x[0-9a-f]{8} |^d=0x[0-9a-f]{8} |\(Key=0x[0-9a-f]{8}\)', '', y) for y in x] if x else x
                if norm(b) != norm(v) and not (b and v and b[-1] == v[-1] and len(b) == len(v)):
                    bad.append([n, cfg, v[:3], (b or ['MISSING'])[:3]])
    report['overlays'].append({'file': name + '.apk', 'package': pkg, 'target': target, 'priority': prio, 'isStatic': True,
        'resources': sorted({p['name'] for p in picked}), 'entries': len(picked), 'configs': sorted(per_dir),
        'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(out), 'valueMismatches': bad})
    print('%s: %d resource names, %d entries, configs %s, mismatches %d' % (name, len({p['name'] for p in picked}), len(picked), sorted(per_dir), len(bad)))
report['signer'] = 'self-generated PC test key (work/compat-lab/overlays-munch-v1/key); NOT a platform or release key'
json.dump(report, open('/out/report.json', 'w'), indent=1)
if any(o['valueMismatches'] for o in report['overlays']):
    sys.exit('VALUE MISMATCH between built overlay and stock munch overlay')
print('OK overlays')
