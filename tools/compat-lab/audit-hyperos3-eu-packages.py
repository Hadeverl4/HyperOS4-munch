#!/usr/bin/env python3
"""Read-only: what does xiaomi.eu (HyperOS 3, Xiaomi 17) keep / replace / remove relative to the
China ROM of the same generation?  For every APK of both ROMs: path, package, versionName,
versionCode; plus the build.prop lines that carry the region / international flag.
Container hyperos4-apk:local --network none:  /ref (hyperos3-ref, ro)  /out
Extraction goes to the container's /tmp and disappears with the container.
"""
import json, os, re, subprocess, sys

SRC = {
 'eu': {'system': '/ref/eu/partitions/system_a.img', 'system_ext': '/ref/eu/partitions/system_ext_a.img', 'product': '/ref/eu/partitions/product_a.img'},
 'cn': {'system': '/ref/china/system.img', 'system_ext': '/ref/china/system_ext.img', 'product': '/ref/china/product.img'},
}
PROP = re.compile(r'^(ro\.product\.mod_device|ro\.miui\.[a-z_.]*region[a-z_.]*|ro\.product\.locale|ro\.miui\.has_gmscore|ro\.com\.google\.[a-z_.]+|ro\.setupwizard\.[a-z_.]+|setupwizard\.[a-z_.]+|ro\.miui\.cust_variant|ro\.rom\.zone|persist\.sys\.(language|country|timezone)|ro\.config\.[a-z_]*|ro\.miui\.[a-z_.]*(google|gms|international|global)[a-z_.]*|ro\.build\.(version\.incremental|host|user|flavor)|ro\.product\.(system|product|system_ext)\.(device|name|model)|ro\.control_privapp_permissions)=')
out = {'status': 'READ_ONLY_REFERENCE_AUDIT', 'roms': {}}
for rom, parts in SRC.items():
    apks = []; props = {}; etc = {}
    for part, img in parts.items():
        d = '/tmp/x/%s/%s' % (rom, part)
        os.makedirs(d)
        r = subprocess.run(['fsck.erofs', '--extract=' + d, img], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit('extract failed %s: %s' % (img, (r.stdout + r.stderr)[-600:]))
        for dp, _, fns in os.walk(d):
            for f in sorted(fns):
                p = os.path.join(dp, f); rel = part + '/' + os.path.relpath(p, d)
                if os.path.islink(p):
                    continue
                if f.endswith('.apk'):
                    b = subprocess.run(['aapt', 'dump', 'badging', p], capture_output=True, text=True, errors='replace').stdout
                    m = re.search(r"package: name='([^']*)' versionCode='([^']*)' versionName='([^']*)'", b)
                    apks.append({'path': rel, 'package': m.group(1) if m else None, 'versionCode': m.group(2) if m else None,
                                 'versionName': m.group(3) if m else None, 'bytes': os.path.getsize(p),
                                 'overlayTarget': (re.search(r"overlay.*targetPackage='([^']*)'", b) or [None, None])[1] if 'overlay' in b else None})
                elif f == 'build.prop':
                    props[rel] = [l.strip() for l in open(p, errors='replace') if PROP.match(l)]
                elif '/etc/' in '/' + rel and (dp.endswith(('/permissions', '/sysconfig', '/default-permissions', '/device_features', '/preferred-apps')) ):
                    etc[rel] = os.path.getsize(p)
        subprocess.run(['rm', '-rf', d])
        print(rom, part, 'done', len(apks), flush=True)
    out['roms'][rom] = {'apks': apks, 'buildProps': props, 'etcFiles': etc}
json.dump(out, open('/out/hyperos3-eu-packages-v1.json', 'w'), indent=1)
print('OK')
