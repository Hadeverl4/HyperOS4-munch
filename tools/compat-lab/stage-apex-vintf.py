#!/usr/bin/env python3
"""Stage a host-side /apex directory for AOSP checkvintf — NOT FLASHABLE.

SYNTHESIZED, not produced by apexd/apexd_host: every preinstalled APEX of the
hybrid (donor system + donor system_ext + munch com.android.vndk.v30 from
patchset-v2) is listed as active in apex-info-list.xml, using the module name
and version read from each archive's apex_manifest.pb. etc/vintf fragments are
copied only where the earlier payload audit found them (com.android.virt,
re-extracted here with fsck.erofs and SHA256-checked).

Runs inside hyperos4-erofs:local (python3 + erofs-utils), --network none:
  /sys_apex (ro) /sysext_apex (ro) /vndk30 (ro, dir with com.android.vndk.v30.apex)
  /product_apex (ro, optional: donor product APEX extracted from product.img)
  /out (rw, must be empty)
Usage: stage-apex-vintf.py            create
       stage-apex-vintf.py --verify   re-hash /out against its manifest.json
"""
import hashlib, io, json, os, subprocess, sys, tempfile, zipfile
from xml.sax.saxutils import quoteattr

OUT = '/out'
VIRT_XML_SHA256 = '24fe8c0384583e2ba1cde204ac9083699650ebcd7199884c81cd1b30ce525d76'
GROUPS = [('/sys_apex', 'SYSTEM', '/system/apex'), ('/sysext_apex', 'SYSTEM_EXT', '/system_ext/apex'),
          ('/vndk30', 'SYSTEM_EXT', '/system_ext/apex'), ('/product_apex', 'PRODUCT', '/product/apex')]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def need(c, m):
    if not c:
        sys.exit('STAGE APEX VINTF FAILED: ' + m)


def varint(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1
        v |= (c & 0x7F) << s; s += 7
        if not c & 0x80:
            return v, i


def manifest_fields(pb):
    """apex_manifest.proto: 1 = name (string), 2 = version (int64)."""
    name = version = None
    i = 0
    while i < len(pb):
        tag, i = varint(pb, i)
        field, wt = tag >> 3, tag & 7
        if wt == 0:
            v, i = varint(pb, i)
            if field == 2: version = v
        elif wt == 2:
            n, i = varint(pb, i)
            if field == 1: name = pb[i:i + n].decode('utf-8')
            i += n
        elif wt == 1: i += 8
        elif wt == 5: i += 4
        else: need(False, 'unexpected protobuf wire type')
    need(name and version is not None, 'apex_manifest.pb lacks name/version')
    return name, version


def open_apex(path):
    z = zipfile.ZipFile(path)
    if 'original_apex' in z.namelist():  # compressed APEX
        z = zipfile.ZipFile(io.BytesIO(z.read('original_apex')))
    return z


def verify():
    mf = json.load(open(os.path.join(OUT, 'manifest.json'), encoding='utf-8'))
    for f in mf['files']:
        need(sha(open(os.path.join(OUT, f['path']), 'rb').read()) == f['sha256'], 'changed: ' + f['path'])
    print('PASS: apex stage %d files, %d modules, %d VINTF fragment(s); SYNTHESIZED, NOT apexd output'
          % (len(mf['files']), len(mf['modules']), len(mf['fragments'])))


def main():
    if '--verify' in sys.argv:
        return verify()
    need(os.path.isdir(OUT) and not os.listdir(OUT), '/out must exist and be empty')
    modules, fragments, files = [], [], []
    for d, partition, devdir in GROUPS:
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(('.apex', '.capex')):
                continue
            p = os.path.join(d, fn)
            z = open_apex(p)
            name, version = manifest_fields(z.read('apex_manifest.pb'))
            modules.append({'moduleName': name, 'versionCode': version, 'partition': partition,
                            'modulePath': devdir + '/' + fn, 'archiveSha256': sha(open(p, 'rb').read())})
            # Payload scan: com.android.virt (known fragment) and every PRODUCT APEX
            # (not covered by the earlier 73-archive system/system_ext audit).
            if name == 'com.android.virt' or partition == 'PRODUCT':
                with tempfile.TemporaryDirectory() as t:
                    img = os.path.join(t, 'apex_payload.img')
                    payload = z.read('apex_payload.img')
                    open(img, 'wb').write(payload)
                    found = {}
                    if payload[1024:1028] == bytes.fromhex('e2e1f5e0'):  # EROFS
                        r = subprocess.run(['fsck.erofs', '--extract=' + os.path.join(t, 'x'), img], capture_output=True)
                        need(r.returncode == 0, 'fsck.erofs failed for ' + fn)
                        vd = os.path.join(t, 'x', 'etc', 'vintf')
                        if os.path.isdir(vd):
                            for dp, _, fns in os.walk(vd):
                                for x in fns:
                                    found[os.path.relpath(os.path.join(dp, x), vd).replace(os.sep, '/')] = open(os.path.join(dp, x), 'rb').read()
                        fstype = 'erofs'
                    else:
                        need(payload[1080:1082] == bytes.fromhex('53ef'), 'unknown payload filesystem in ' + fn)
                        r = subprocess.run(['debugfs', '-R', 'ls -p /etc/vintf', img], capture_output=True)
                        listing = [l for l in r.stdout.decode('utf-8', 'replace').splitlines() if l.startswith('/')]
                        need(not listing, 'ext4 payload of ' + fn + ' has etc/vintf; add extraction support before staging')
                        fstype = 'ext4'
                    modules[-1]['payloadScan'] = {'fs': fstype, 'payloadSha256': sha(payload), 'vintfFiles': sorted(found)}
                    if name == 'com.android.virt':
                        need(list(found) == ['virtualizationservice.xml'] and sha(found['virtualizationservice.xml']) == VIRT_XML_SHA256, 'unexpected virt VINTF fragment set')
                    for x, data in sorted(found.items()):
                        rel = name + '/etc/vintf/' + x
                        os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True)
                        open(os.path.join(OUT, rel), 'wb').write(data)
                        fragments.append(rel)
                        files.append({'path': rel, 'sha256': sha(data), 'bytes': len(data), 'source': p + '!apex_payload.img'})
    names = [m['moduleName'] for m in modules]
    need(len(names) == len(set(names)), 'duplicate APEX module names')
    need('com.android.vndk.v30' in names and 'com.android.virt' in names and fragments, 'expected modules/fragment missing')
    xml = ['<?xml version="1.0" encoding="utf-8"?>',
           '<!-- SYNTHESIZED for host checkvintf; NOT produced by apexd. All preinstalled APEXes assumed active. -->',
           '<apex-info-list>']
    for m in modules:
        xml.append('    <apex-info moduleName=%s modulePath=%s preinstalledModulePath=%s versionCode="%d" versionName="" '
                   'isFactory="true" isActive="true" provideSharedApexLibs="false" partition="%s"/>'
                   % (quoteattr(m['moduleName']), quoteattr(m['modulePath']), quoteattr(m['modulePath']), m['versionCode'], m['partition']))
    xml.append('</apex-info-list>')
    data = ('\n'.join(xml) + '\n').encode('utf-8')
    open(os.path.join(OUT, 'apex-info-list.xml'), 'wb').write(data)
    files.append({'path': 'apex-info-list.xml', 'sha256': sha(data), 'bytes': len(data), 'source': 'synthesized from apex_manifest.pb of each archive'})
    json.dump({'status': 'SYNTHESIZED_APEX_INFO_NOT_APEXD_NOT_FLASHABLE',
               'assumptions': ['every preinstalled APEX is active', 'no /data APEX updates', 'munch vendor_a/product_a and donor mi_ext have no /apex directory (dump.erofs listing); donor product APEX included when /product_apex is mounted',
                               'VINTF fragments only where the 73-archive payload audit found them'],
               'modules': modules, 'fragments': fragments, 'files': files},
              open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8'), indent=1)
    print('CREATED apex stage: modules=%d fragments=%s' % (len(modules), fragments))


main()
