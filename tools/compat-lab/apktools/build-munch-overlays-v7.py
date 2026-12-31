#!/usr/bin/env python3
"""M2.5: static RRO on `android` with the munch maximum backlight for HyperOS 4.
HyperOS 4 framework (BrightnessSynchronizer.MIUI_BRIGHTNESS_ON) converts the backlight float to the hardware level with
android:integer/config_screenBrightnessSettingMaximum_hyper; the donor AospFrameworkResOverlay sets it to 16383 (pudding,
14-bit). Stock munch uses 4095 (its AospFrameworkResOverlay sets config_screenBrightnessSettingMaximum=4095; HyperOS 1
did not have the _hyper name). Measured on M2.4: level = float x 16383, wrap at 8192 -> brightness drop near the top.
Container hyperos4-apk:local --network none: /key (testkey.p12) /out (rw) /cn/system (donor system, ro)
"""
import hashlib, json, os, re, subprocess, sys

W = '/tmp/v7'; os.makedirs(W + '/res/values', exist_ok=True)
NAME, PKG, PRIO = 'MunchDeviceAndroidOverlay7', 'com.hyperos4munch.overlay.android7', 3010
open(W + '/res/values/munch.xml', 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <integer name="config_screenBrightnessSettingMaximum_hyper">4095</integer>
</resources>
''')
open(W + '/AndroidManifest.xml', 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="%s" android:versionCode="1" android:versionName="munch-m25">
    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>
    <overlay android:targetPackage="android" android:priority="%d" android:isStatic="true"/>
    <application android:hasCode="false"/>
</manifest>
''' % (PKG, PRIO))


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True, errors='replace')
    if r.returncode: sys.exit('FAILED %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1500:]))
    return r.stdout + r.stderr


fw = os.path.expanduser('~/.local/share/apktool/framework/1.apk')   # apktool's bundled android framework (as in v1-v5)
if not os.path.exists(fw):
    subprocess.run(['apktool', 'd', '-s', '-f', '-o', W + '/dec', '/cn/system/app/ExtShared/ExtShared.apk'], capture_output=True)
if not os.path.exists(fw): sys.exit('apktool framework not installed')
out = '/out/%s.apk' % NAME
run('aapt', 'package', '-f', '-M', W + '/AndroidManifest.xml', '-S', W + '/res', '-I', fw, '-F', W + '/u.apk')
run('zipalign', '-f', '4', W + '/u.apk', W + '/a.apk')
run('apksigner', 'sign', '--ks', '/key/testkey.p12', '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, W + '/a.apk')
if os.path.exists(out + '.idsig'): os.remove(out + '.idsig')
run('apksigner', 'verify', out)
dump = run('aapt', 'dump', '--values', 'resources', out)
m = re.search(r'integer/config_screenBrightnessSettingMaximum_hyper: t=0x10 d=0x([0-9a-f]{8})', dump)
if not m or int(m.group(1), 16) != 4095: sys.exit('value check failed:\n' + dump[-800:])
rep = {'status': 'PC_TEST_OVERLAY_TEST_KEY_NOT_FOR_RELEASE', 'file': NAME + '.apk', 'package': PKG, 'target': 'android', 'priority': PRIO, 'isStatic': True,
       'values': {'integer/config_screenBrightnessSettingMaximum_hyper': 4095}, 'bytes': os.path.getsize(out),
       'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest()}
json.dump(rep, open('/out/report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
