#!/usr/bin/env python3
"""Milestone 2.3 survey (same logic as m22-survey.py, other package list) (read-only): for every package to be swapped CN -> Global, show both APKs,
their signer, sharedUserId, the app directory contents, and the allowlist state of the Global APK.
Container hyperos4-apk:local --network none: /g (Global ROM) /c (donor-product, donor-mi_ext) /cn/system /cn/system_ext /tools /out
"""
import hashlib, json, os, re, subprocess, sys

SWAP = ['com.android.calendar', 'com.xiaomi.calendar', 'com.android.deskclock', 'com.miui.calculator', 'com.miui.compass', 'com.android.soundrecorder', 'com.miui.notes', 'com.xiaomi.scanner', 'com.miui.mediaviewer', 'com.miuix.editor', 'com.android.fileexplorer', 'com.mi.android.globalFileexplorer', 'com.mfashiongallery.emag', 'com.miui.android.fashiongallery', 'com.miui.miservice', 'com.android.providers.downloads.ui', 'com.android.email', 'com.xiaomi.bestphotos', 'com.xiaomi.registration', 'com.miui.cloudservice', 'com.miui.cloudbackup', 'com.miui.micloudsync', 'com.xiaomi.finddevice', 'com.miui.mishare.connectivity', 'com.milink.service', 'com.xiaomi.simactivate.service', 'com.miui.guardprovider', 'com.miui.bugreport', 'com.xiaomi.xmsfkeeper', 'com.xiaomi.barrage', 'com.xiaomi.aiasst.vision', 'com.miui.misightservice', 'com.xiaomi.joyose', 'com.xiaomi.aon', 'com.miui.securitycenter', 'com.miui.securityadd', 'com.miui.securitycore', 'com.miui.global.packageinstaller', 'com.miui.packageinstaller', 'com.google.android.packageinstaller', 'com.android.packageinstaller', 'com.miui.thirdappassistant', 'com.miui.player', 'com.miui.videoplayer', 'com.miui.personalassistant', 'com.mi.globalminusscreen', 'com.miui.contentcatcher', 'com.miui.passwords', 'com.xiaomi.healthkit', 'com.xiaomi.macro', 'com.os.callservice', 'com.fido.asm', 'com.xiaomi.digitalkey', 'com.android.contacts', 'com.android.incallui', 'com.miui.analytics', 'com.xiaomi.mis', 'com.xiaomi.payment', 'com.lbe.security.miui', 'com.android.provision', 'com.miui.cotaservice', 'com.mi.globallayout']
ROOTS = {'cn': {'product': '/c/donor-product', 'mi_ext': '/c/donor-mi_ext', 'system_ext': '/cn/system_ext', 'system': '/cn/system'},
         'gl': {'product': '/g/product', 'mi_ext': '/g/mi_ext', 'system_ext': '/g/system_ext', 'system': '/g/system/system'}}


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout


def scan(roots):
    d = {}
    for part, root in roots.items():
        for dp, _, fns in os.walk(root):
            for f in fns:
                p = os.path.join(dp, f)
                if f.endswith('.apk') and not os.path.islink(p) and os.path.getsize(p):
                    b = sh('aapt', 'dump', 'badging', p)
                    m = re.search(r"package: name='([^']*)' versionCode='([^']*)' versionName='([^']*)'", b)
                    if m and m.group(1) in SWAP:
                        d.setdefault(m.group(1), []).append((part, root, p, m.group(3)))
    return d


def info(part, root, p, ver):
    certs = sh('apksigner', 'verify', '--print-certs', '--min-sdk-version', '33', p)
    sig = re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]+)', certs)
    xt = sh('aapt', 'dump', 'xmltree', p, 'AndroidManifest.xml')
    su = re.search(r'android:sharedUserId\(0x0101000b\)="([^"]+)"', xt)
    appdir = os.path.dirname(p)
    files = []
    for dp, _, fns in os.walk(appdir):
        for f in fns:
            files.append(os.path.relpath(os.path.join(dp, f), appdir))
    return {'partition': part, 'path': os.path.relpath(p, root), 'version': ver, 'signer': sig.group(1)[:16] if sig else None,
            'sharedUserId': su.group(1) if su else None, 'bytes': os.path.getsize(p), 'dirFiles': len(files),
            'dirOther': sorted(f for f in files if not f.endswith('.apk'))[:8],
            'usesLibrary': sorted(set(re.findall(r"uses-library(?:-not-required)?:'([^']+)'", sh('aapt', 'dump', 'badging', p))))}


cn = scan(ROOTS['cn']); gl = scan(ROOTS['gl'])
ALLOW = []
for root in ROOTS['gl'].values():
    for sub in ('etc/permissions', 'product/etc/permissions'):
        d = os.path.join(root, sub)
        if os.path.isdir(d):
            ALLOW += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.xml')]
out = {}
for pkg in SWAP:
    e = {'cn': [info(*x) for x in cn.get(pkg, [])], 'global': [info(*x) for x in gl.get(pkg, [])]}
    for x, raw in zip(e['global'], gl.get(pkg, [])):
        if '/priv-app/' in '/' + x['path']:
            r = subprocess.run(['python3', '/tools/apktools/privapp-allowlist-check.py', '/cn/system/framework/framework-res.apk', raw[2]] + ALLOW, capture_output=True, text=True)
            x['allowlistVsGlobalLists'] = r.stdout.strip().splitlines()[:1] + [l.strip() for l in r.stdout.splitlines() if 'MISSING' in l][:6]
            where = []
            for a in ALLOW:
                try:
                    if 'package="%s"' % pkg in open(a, errors='replace').read(): where.append(a)
                except Exception: pass
            x['allowlistFiles'] = where
    out[pkg] = e
    c = e['cn'][0] if e['cn'] else None; g = e['global'][0] if e['global'] else None
    print('%-36s CN %-52s %-22s %s %s' % (pkg, (c['partition'] + '/' + os.path.dirname(c['path'])) if c else '-', c['version'][:22] if c else '', c['signer'] if c else '', c['sharedUserId'] or '' if c else ''))
    for g in e['global']:
        print('%-36s GL %-52s %-22s %s %s %s' % ('', g['partition'] + '/' + os.path.dirname(g['path']), g['version'][:22], g['signer'], g['sharedUserId'] or '', (g.get('allowlistVsGlobalLists') or [''])[0].split(': ')[-1][-40:]))
json.dump(out, open('/out/m23-survey-v1.json', 'w'), indent=1)
