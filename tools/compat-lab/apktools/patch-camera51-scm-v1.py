#!/usr/bin/env python3
"""M2.8: make the stock K40S camera 5.1 (com.android.camera 5.1.001140.0) build its StreamConfigurationMap on Android 17.

Root cause (logs/compat-lab/m28-device): CameraConstructCompat.getStreamConfigurationMap reflects the hidden Android 14
constructor StreamConfigurationMap(15 config/duration arrays, HighSpeedVideoConfiguration[], ReprocessFormatsMap, boolean).
Android 17 (donor framework.jar) added heicUltraHDR{Configurations,MinFrameDurations,StallDurations}, so the constructor
now has 18 arrays + HSV + reprocess map + boolean (21 params) -> NoSuchMethodException -> null map -> empty picture size list
-> "The supported picture size list return from hal is null!" error dialog in every mode.
Patch (Android U+ branch only): Class[] and Object[] grow from 18 to 21 entries; the three new arrays are passed as null
(like jpegR, which the app already passes as null); HSV / reprocess / boolean move to slots 18/19/20.

Container hyperos4-apk:local --network none:  /in/MiuiCamera.apk (ro)   /out (rw): classes4.dex, report.json
The APK itself is repacked on the host by repack-apk-keep-sigblock.py.
"""
import hashlib, json, os, re, subprocess, sys, zipfile

SRC_SHA = 'dc41c2590601fa397a8a941ea4e4b823cd48bf564859cd2bc3cc4eb02de84d9f'
CLS = 'com/xiaomi/compat/camera2/CameraConstructCompat.smali'
P = 'Landroid/hardware/camera2/params/'
apk = '/in/MiuiCamera.apk'
if hashlib.sha256(open(apk, 'rb').read()).hexdigest() != SRC_SHA: sys.exit('unexpected camera apk')


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True, errors='replace')
    if r.returncode: sys.exit('FAILED %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-2000:]))
    return r.stdout + r.stderr


W = '/tmp/w'; os.makedirs(W, exist_ok=True)
open(W + '/classes4.dex', 'wb').write(zipfile.ZipFile(apk).read('classes4.dex'))
run('baksmali', 'd', W + '/classes4.dex', '-o', W + '/s')
n_before = sum(len(f) for _, _, f in os.walk(W + '/s'))
path = os.path.join(W, 's', CLS)
s = open(path).read()
m = re.search(r'\.method public static getStreamConfigurationMap\(.*?\.end method', s, re.S)
body = m.group(0)
I = r'(?:\s*\.line \d+)*\s*'   # instructions may be separated by .line directives / blank lines


def sub1(pat, rep, txt):
    new, k = re.subn(pat, rep, txt, count=1)
    if k != 1: sys.exit('pattern not found: ' + pat[:120])
    return new


# 1) U-branch array size 18 -> 21 (v5 is used only by the two U-branch new-array instructions)
if body.count('new-array v2, v5,') != 2: sys.exit('unexpected use of v5')
body = sub1(r'const/16 v5, 0x12\n', 'const/16 v5, 0x15\n', body)
# 2) Class[] tail: HSV@15, Reprocess@16, Boolean@17  ->  SC@15, SCD@16, SCD@17, HSV@18, Reprocess@19, Boolean@20
old_cls = (r'const-class v22, \[' + re.escape(P) + r'HighSpeedVideoConfiguration;' + I + r'aput-object v22, v2, v3' + I +
           r'const-class v22, ' + re.escape(P) + r'ReprocessFormatsMap;' + I + r'const/16 v21, 0x10' + I + r'aput-object v22, v2, v21' + I +
           r'sget-object v22, Ljava/lang/Boolean;->TYPE:Ljava/lang/Class;' + I + r'const/16 v20, 0x11' + I + r'aput-object v22, v2, v20\n')
new_cls = ''.join('    const-class v22, %s\n    const/16 v21, %s\n    aput-object v22, v2, v21\n' % (t, i) for t, i in (
    ('[' + P + 'StreamConfiguration;', '0xf'), ('[' + P + 'StreamConfigurationDuration;', '0x10'),
    ('[' + P + 'StreamConfigurationDuration;', '0x11'), ('[' + P + 'HighSpeedVideoConfiguration;', '0x12'),
    (P + 'ReprocessFormatsMap;', '0x13')))
new_cls += '    sget-object v22, Ljava/lang/Boolean;->TYPE:Ljava/lang/Class;\n    const/16 v21, 0x14\n    aput-object v22, v2, v21\n'
body = sub1(old_cls, new_cls, body)
# 3) Object[] tail: null@12..14, p12@15, p13@16, bool@17  ->  null@12..17, p12@18, p13@19, bool@20
old_arg = (r'aput-object v22, v2, v8' + I + r'aput-object v22, v2, v7' + I + r'aput-object v22, v2, v6' + I +
           r'aput-object p12, v2, v3' + I + r'const/16 v3, 0x10' + I + r'aput-object p13, v2, v3' + I +
           r'invoke-static/range \{p14 \.\. p14\}, Ljava/lang/Boolean;->valueOf\(Z\)Ljava/lang/Boolean;' + I +
           r'move-result-object v3' + I + r'const/16 v4, 0x11' + I + r'aput-object v3, v2, v4\n')
new_arg = '    aput-object v22, v2, v8\n    aput-object v22, v2, v7\n    aput-object v22, v2, v6\n'
for i in ('0xf', '0x10', '0x11'):
    new_arg += '    const/16 v3, %s\n    aput-object v22, v2, v3\n' % i
new_arg += ('    const/16 v3, 0x12\n    aput-object p12, v2, v3\n    const/16 v3, 0x13\n    aput-object p13, v2, v3\n'
            '    invoke-static/range {p14 .. p14}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;\n    move-result-object v3\n'
            '    const/16 v4, 0x14\n    aput-object v3, v2, v4\n')
body = sub1(old_arg, new_arg, body)
s = s.replace(m.group(0), body)
open(path, 'w').write(s)
run('smali', 'a', W + '/s', '-o', '/out/classes4.dex', '--api', '28')
run('baksmali', 'd', '/out/classes4.dex', '-o', W + '/v', '--classes', 'Lcom/xiaomi/compat/camera2/CameraConstructCompat;')
v = open(os.path.join(W, 'v', CLS)).read()
if 'const/16 v5, 0x15' not in v or v.count('aput-object p12, v2,') != 2: sys.exit('re-disassembly check failed')
run('baksmali', 'd', '/out/classes4.dex', '-o', W + '/all')
n_after = sum(len(f) for _, _, f in os.walk(W + '/all'))
if n_after != n_before: sys.exit('class count changed %d -> %d' % (n_before, n_after))
d = open('/out/classes4.dex', 'rb').read()
rep = {'status': 'PC_PATCH_NOT_ON_DEVICE', 'class': CLS, 'classes_in_dex': n_after, 'dex_version': d[4:7].decode(),
       'dex_bytes': len(d), 'dex_sha256': hashlib.sha256(d).hexdigest()}
json.dump(rep, open('/out/report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
