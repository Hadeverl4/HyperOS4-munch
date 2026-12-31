#!/usr/bin/env python3
"""M4: stage host checkvintf input for the Global rebase — NOT FLASHABLE, read-only on images.

Container hyperos4-elf-lab:local (fsck.erofs, debugfs, python3), --network none:
  /sysimg/system.img   (ro) built system image to test (e.g. system-v1-gl)
  /gl                  (ro) Global partitions dir (system_ext.img, product.img) unless overridden:
  /extimg/system_ext.img, /prodimg/product.img (ro, optional) built images that replace the Global ones
  /vendorvintf         (ro) vendor VINTF tree (checkvintf-input-v2/root/vendor = munch vendor)
  /ov                  (ro) patchset-v3-vintf (system_ext/etc/vintf/manifest.xml with vendor-ndk 30)
  /vndk                (ro) dir with com.android.vndk.v30.apex (project build, goes to /system_ext/apex)
  /out                 (rw, empty) -> p/{system,system_ext,product,vendor,odm,apex}, manifest.json
Every APEX payload (system/system_ext/product + vndk30) is scanned for etc/vintf (EROFS and ext4);
apex-info-list.xml is SYNTHESIZED (all preinstalled APEXes active), not apexd output.
"""
import hashlib, io, json, os, shutil, subprocess, sys, tempfile, zipfile
from xml.sax.saxutils import quoteattr

OUT = '/out/p'
T = '/tmp/scv'
shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
if os.path.exists(OUT) and os.listdir(OUT):
    sys.exit('/out/p must be empty')
os.makedirs(OUT, exist_ok=True)


def run(*a, ok=(0,)):
    r = subprocess.run(a, capture_output=True)
    if r.returncode not in ok:
        sys.exit('FAILED %s: %s' % (' '.join(a), (r.stdout + r.stderr)[-600:]))
    return r.stdout.decode('utf-8', 'replace')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def varint(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 0x7F) << s; s += 7
        if not c & 0x80:
            return v, i


def manifest_fields(pb):
    name = version = None; i = 0
    while i < len(pb):
        tag, i = varint(pb, i); f, wt = tag >> 3, tag & 7
        if wt == 0:
            v, i = varint(pb, i)
            if f == 2: version = v
        elif wt == 2:
            n, i = varint(pb, i)
            if f == 1: name = pb[i:i + n].decode()
            i += n
        elif wt == 1: i += 8
        elif wt == 5: i += 4
        else: sys.exit('protobuf wire type')
    return name, version


def pick(env_dir, name):
    p = os.path.join(env_dir, name)
    return p if os.path.isfile(p) else os.path.join('/gl', name)


imgs = {'system': '/sysimg/system.img', 'system_ext': pick('/extimg', 'system_ext.img'),
        'product': pick('/prodimg', 'product.img')}
src = {}
for part, img in imgs.items():
    d = T + '/' + part
    run('fsck.erofs', '--extract=' + d, img)
    src[part] = {'image': img, 'sha256': sha(open(img, 'rb').read())}
roots = {'system': T + '/system/system', 'system_ext': T + '/system_ext', 'product': T + '/product'}
files = []
for part, r in roots.items():
    vd = os.path.join(r, 'etc', 'vintf')
    if os.path.isdir(vd):
        shutil.copytree(vd, os.path.join(OUT, part, 'etc', 'vintf'))
shutil.copytree('/vendorvintf', os.path.join(OUT, 'vendor'))
os.makedirs(os.path.join(OUT, 'odm'), exist_ok=True)
# munch VINTF patch for system_ext (system FCM files are already inside the system image)
ovm = '/ov/system_ext/etc/vintf/manifest.xml'
dst = os.path.join(OUT, 'system_ext', 'etc', 'vintf', 'manifest.xml')
base_m = open(dst, 'rb').read() if os.path.isfile(dst) else b''
shutil.copyfile(ovm, dst)
files.append({'path': 'system_ext/etc/vintf/manifest.xml', 'from': 'patchset-v3-vintf', 'baseSha256': sha(base_m),
              'sha256': sha(open(ovm, 'rb').read())})

# APEX scan
groups = [(roots['system'] + '/apex', 'SYSTEM', '/system/apex'), (roots['system_ext'] + '/apex', 'SYSTEM_EXT', '/system_ext/apex'),
          ('/vndk', 'SYSTEM_EXT', '/system_ext/apex'), (roots['product'] + '/apex', 'PRODUCT', '/product/apex')]
modules, fragments = [], []
for d, partition, devdir in groups:
    if not os.path.isdir(d):
        continue
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(('.apex', '.capex')):
            continue
        z = zipfile.ZipFile(os.path.join(d, fn))
        if 'original_apex' in z.namelist():
            z = zipfile.ZipFile(io.BytesIO(z.read('original_apex')))
        name, version = manifest_fields(z.read('apex_manifest.pb'))
        if any(m['moduleName'] == name for m in modules):
            if devdir == '/system_ext/apex' and d == '/vndk':
                continue
            sys.exit('duplicate module ' + name)
        payload = z.read('apex_payload.img')
        found = {}
        with tempfile.TemporaryDirectory() as t:
            img = os.path.join(t, 'p.img'); open(img, 'wb').write(payload)
            x = os.path.join(t, 'x')
            if payload[1024:1028] == bytes.fromhex('e2e1f5e0'):
                run('fsck.erofs', '--extract=' + x, img); fs = 'erofs'
            elif payload[1080:1082] == bytes.fromhex('53ef'):
                os.makedirs(x); run('debugfs', '-R', 'rdump /etc ' + x, img, ok=(0, 1)); x = x if os.path.isdir(x + '/etc') else x; fs = 'ext4'
                x = x  # rdump /etc -> x/etc
            else:
                sys.exit('unknown payload fs ' + fn)
            vd = os.path.join(x, 'etc', 'vintf')
            if os.path.isdir(vd):
                for dp, _, fns in os.walk(vd):
                    for f in fns:
                        found[os.path.relpath(os.path.join(dp, f), vd)] = open(os.path.join(dp, f), 'rb').read()
        for rel, data in sorted(found.items()):
            p = os.path.join(OUT, 'apex', name, 'etc', 'vintf', rel)
            os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)
            fragments.append({'module': name, 'file': rel, 'sha256': sha(data)})
        modules.append({'moduleName': name, 'versionCode': version, 'partition': partition, 'modulePath': devdir + '/' + fn,
                        'payloadFs': fs, 'vintf': sorted(found)})
xml = ['<?xml version="1.0" encoding="utf-8"?>',
       '<!-- SYNTHESIZED for host checkvintf; NOT produced by apexd. All preinstalled APEXes assumed active. -->',
       '<apex-info-list>']
for m in modules:
    xml.append('    <apex-info moduleName=%s modulePath=%s preinstalledModulePath=%s versionCode="%d" versionName="" '
               'isFactory="true" isActive="true" provideSharedApexLibs="false" partition="%s"/>'
               % (quoteattr(m['moduleName']), quoteattr(m['modulePath']), quoteattr(m['modulePath']), m['versionCode'], m['partition']))
xml.append('</apex-info-list>')
open(os.path.join(OUT, 'apex', 'apex-info-list.xml') if os.path.isdir(os.path.join(OUT, 'apex')) else
     (os.makedirs(os.path.join(OUT, 'apex')) or os.path.join(OUT, 'apex', 'apex-info-list.xml')), 'w').write('\n'.join(xml) + '\n')
inv = []
for dp, _, fns in os.walk(OUT):
    for f in fns:
        p = os.path.join(dp, f); inv.append({'path': os.path.relpath(p, OUT), 'sha256': sha(open(p, 'rb').read())})
json.dump({'status': 'OFFLINE_CHECKVINTF_INPUT_NOT_FLASHABLE', 'sources': src, 'overlay': files, 'modules': modules,
           'fragments': fragments, 'files': sorted(inv, key=lambda e: e['path'])}, open('/out/manifest.json', 'w'), indent=1)
print('modules', len(modules), 'fragments', [(f['module'], f['file']) for f in fragments], 'files', len(inv))
