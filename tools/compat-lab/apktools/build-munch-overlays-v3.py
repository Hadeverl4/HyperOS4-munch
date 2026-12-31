#!/usr/bin/env python3
"""Third set of munch overlays: status bar / cut-out / island geometry (PC TEST ARTIFACTS, test-key signed).

Why: after the first device boot (CP-0570..0575) the owner reported the HyperOS 4 island and the
status-bar clock misplaced relative to the munch punch hole. The CN donor ships pudding's
SystemUI device overlay (DevicesOverlay.apk, ~1,600 pudding values, removed from the image
separately); the stock munch values (status bar 80 px, HyperOS 1 era) do not fit the HyperOS 4 island.
Values below are the geometry numbers used by the KiProject reference that runs HyperOS 4 on this
panel (read with aapt from its DevicesOverlay/DevicesAndroidOverlay; plain numbers, no code or
assets copied). Every name must exist with the same type in the CN donor target package.
Container hyperos4-apk:local, --network none: /cn/system, /cn/system_ext, /tools, /key (ro), /out
"""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
sys.path.insert(0, '/tools')
from arsc import Table, manifest_package

PLAN = [
 ('MunchDeviceAndroidOverlay3', 'android3', 'android', 3002, [
   ('dimen', 'status_bar_height_default', '94px'), ('dimen', 'status_bar_height_portrait', '94px'),
   # Corner radius: 70 px (KiProject) looked squarer than the glass (owner photo, CP-0582); the stock munch
   # value 106 px relied on SystemUI's corner mask, which is off here, and left a hairline gap during the
   # app-open animation (owner photo, CP-0586). 96 px is a first estimate between the two, to be confirmed by eye.
   ('dimen', 'rounded_corner_radius', '96px'), ('dimen', 'rounded_corner_radius_top', '96px'), ('dimen', 'rounded_corner_radius_bottom', '96px'),
   ('string', 'config_mainBuiltInDisplayCutout', 'M 0,0 H -28 V 94 H 28 V 0 H 0 Z'),
 ]),
 ('MunchDeviceSystemUIOverlay3', 'systemui3', 'com.android.systemui', 3002, [
   ('bool', 'support_round_corner', 'false'),
   ('dimen', 'cut_out_center_y', '56px'), ('dimen', 'rounded_corner_content_padding', '100px'),
   # 94 px bar: 30 + 52 + 12, content centred on the punch hole (56 px); 34/20 left 40 px and cut descenders (owner photo, CP-0581)
   ('dimen', 'status_bar_padding_top', '30px'), ('dimen', 'status_bar_padding_bottom', '12px'),
 ]),
 # Island height is NOT overridden any more: 28dp squeezed the island content (owner screenshot with layout
 # bounds, CP-0586); the owner prefers the stock 34dp island at centre 76 px and accepts the off-centre punch hole.
]
W = '/tmp/ovl3'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1200:]))
    return r.stdout + r.stderr


def find_target(pkgname):
    for root in ('/cn/system/framework', '/cn/system_ext/priv-app', '/c/donor-product/app', '/cn/system_ext', '/cn/system'):
        for dp, _, fs in os.walk(root):
            if '/overlay' in dp: continue
            for f in fs:
                if not f.endswith('.apk'): continue
                try:
                    if manifest_package(zipfile.ZipFile(os.path.join(dp, f)).read('AndroidManifest.xml')) == pkgname: return os.path.join(dp, f)
                except Exception:
                    continue
    return None


report = {'status': 'PC_TEST_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE', 'valueSource': 'geometry numbers as used by the KiProject reference on munch', 'overlays': []}
for name, suffix, target, prio, vals in PLAN:
    tapk = find_target(target)
    if not tapk: sys.exit('no CN package ' + target)
    names = Table(zipfile.ZipFile(tapk).read('resources.arsc'), (), all_names=True).pkgs[0]['names']
    missing = [t + '/' + n for t, n, _ in vals if (t, n) not in names]
    if missing: sys.exit('%s: names not in CN target %s: %s' % (name, tapk, missing))
    x = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>']
    for t, n, v in vals:
        x.append('    <%s name="%s">%s</%s>' % (t, n, v, t))
    x.append('</resources>')
    # The v1 project overlays define the same names under 440dpi too; a more specific configuration
    # beats overlay priority, so every value is written to both configurations.
    for vd in ('values', 'values-440dpi'):
        res = os.path.join(W, name, 'res', vd); os.makedirs(res)
        open(os.path.join(res, 'munch.xml'), 'w', encoding='utf-8').write('\n'.join(x) + '\n')
    pkg = 'com.hyperos4munch.overlay.' + suffix
    man = os.path.join(W, name, 'AndroidManifest.xml')
    open(man, 'w').write('<?xml version="1.0" encoding="utf-8"?>\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="%s" android:versionCode="1" android:versionName="1">\n'
        '    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>\n'
        '    <overlay android:targetPackage="%s" android:priority="%d" android:isStatic="true"/>\n'
        '    <application android:hasCode="false"/>\n</manifest>\n' % (pkg, target, prio))
    fw = os.path.expanduser('~/.local/share/apktool/framework/1.apk')
    if not os.path.exists(fw):  # apktool installs its bundled framework on first decode
        run('apktool', 'd', '-s', '-f', '-o', os.path.join(W, 'fwinit'), '/c/stock-product/overlay/AospFrameworkResOverlay.apk')
    unsigned = os.path.join(W, name + '.unsigned.apk'); aligned = os.path.join(W, name + '.aligned.apk')
    run('aapt', 'package', '-f', '-M', man, '-S', os.path.join(W, name, 'res'), '-I', fw, '-F', unsigned)
    run('zipalign', '-f', '4', unsigned, aligned)
    out = '/out/%s.apk' % name
    run('apksigner', 'sign', '--ks', '/key/testkey.p12', '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, aligned)
    if os.path.exists(out + '.idsig'): os.remove(out + '.idsig')
    run('apksigner', 'verify', out)
    dumped = run('aapt', 'dump', '--values', 'resources', out)
    got = sorted(set(re.findall(r'resource 0x[0-9a-f]+ [^:]+:([a-z]+/[A-Za-z0-9_]+):', dumped)))
    want = sorted(t + '/' + n for t, n, _ in vals)
    if got != want: sys.exit('%s: built names %s != wanted %s' % (name, got, want))
    report['overlays'].append({'file': name + '.apk', 'package': pkg, 'target': target, 'targetApk': tapk, 'priority': prio, 'isStatic': True,
        'values': [{'name': t + '/' + n, 'value': v} for t, n, v in vals], 'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(out)})
    print('%s -> %s (%s): %d values' % (name, target, tapk, len(vals)))
json.dump(report, open('/out/report.json', 'w'), indent=1)
print('OK overlays v3')
