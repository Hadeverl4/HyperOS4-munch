#!/usr/bin/env python3
"""Read-only reference scan for CN debloat batch 1.
For every candidate package: (a) is a package of that name present in the official Global ROM,
(b) which donor files outside the candidate's own directory mention the package name
(text config files; and inside APK/JAR members: dex, resources.arsc, binary XML; ASCII and UTF-16LE).
Container hyperos4-apk:local --network none; mounts /cn/system /cn/system_ext /c /g /tools /out.
"""
import json, os, sys, zipfile
sys.path.insert(0, '/tools/apktools')
from arsc import Table
CAND = {'cn.wps.moffice_eng.xiaomi.lite': 'wps-lite', 'com.baidu.input_mi': 'BaiduIME', 'com.iflytek.inputmethod.miui': 'iFlytekIME',
        'com.miui.virtualsim': 'MIUIVirtualSim', 'com.miui.voiceassistProxy': 'VoiceAssistProxy', 'com.xiaomi.mibrain.speech': 'MIUIXiaoAiSpeechEngine',
        'com.xiaomi.smarthome': 'SmartHome', 'com.xiaomi.vipaccount': 'OS4VipAccount', 'com.miui.miservice': 'MIService', 'com.miui.newmidrive': 'MIUIMiDrive'}
ROOTS = {'system': '/cn/system', 'system_ext': '/cn/system_ext', 'product': '/c/donor-product', 'mi_ext': '/c/donor-mi_ext'}
needles = {p: (p.encode(), p.encode('utf-16-le')) for p in CAND}
gl = set()
for root in ('/g/system', '/g/system_ext', '/g/product', '/g/mi_ext'):
    for d, _, fs in os.walk(root):
        for f in fs:
            if f.endswith('.apk'):
                try:
                    t = Table(zipfile.ZipFile(os.path.join(d, f)).read('resources.arsc'), ())
                    gl.update(x['name'] for x in t.pkgs)
                except Exception: pass
refs = {p: [] for p in CAND}; scanned = 0
def hit(data, where):
    for p, (a, u) in needles.items():
        if '/data-app/%s/' % CAND[p] in where: continue
        if a in data or u in data: refs[p].append(where)
for part, root in ROOTS.items():
    for d, _, fs in os.walk(root):
        for f in fs:
            path = os.path.join(d, f); rel = part + ':' + os.path.relpath(path, root)
            if os.path.islink(path): continue
            scanned += 1
            if f.endswith(('.apk', '.jar', '.apex', '.capex')):
                try:
                    z = zipfile.ZipFile(path)
                    for n in z.namelist():
                        if n.endswith(('.dex', '.arsc', '.xml', '.json', '.txt', '.conf', '.properties')) and z.getinfo(n).file_size < 300 << 20:
                            hit(z.read(n), '/' + rel + '!' + n)
                except Exception: pass
            elif os.path.getsize(path) < 8 << 20 and not f.endswith(('.so', '.odex', '.vdex', '.art', '.oat', '.ttf', '.otf', '.png', '.jpg', '.webp', '.ogg', '.mp3', '.mp4')):
                try: hit(open(path, 'rb').read(), '/' + rel)
                except OSError: pass
out = {'status': 'READ_ONLY_REFERENCE_SCAN', 'filesScanned': scanned, 'globalPackageNames': len(gl),
       'candidates': [{'package': p, 'dir': 'data-app/' + CAND[p], 'presentInGlobalRom': p in gl, 'references': sorted(set(refs[p]))} for p in sorted(CAND)]}
json.dump(out, open('/out/debloat-refs-v1.json', 'w'), indent=1)
for c in out['candidates']: print(c['package'], 'inGlobal=%s' % c['presentInGlobalRom'], 'refs=%d' % len(c['references']))
