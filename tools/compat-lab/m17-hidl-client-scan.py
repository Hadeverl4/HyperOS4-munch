#!/usr/bin/env python3
"""M17: does the donor Android 17 framework still contain CLIENT code for the
HIDL HALs that the original munch vendor provides?

Static string evidence only. A HIDL interface descriptor
("android.hardware.foo@1.2::IFoo") is embedded as a string constant in every
generated Java class (dex) and native library that uses the interface. This
script scans donor system, system_ext, product and all donor APEX payloads for
such descriptors and joins them with the HIDL HALs declared in the munch vendor
VINTF manifest. Presence of a descriptor shows the code is still shipped, not
that it is reached at runtime; absence is strong evidence the feature has no
framework client left.

Container hyperos4-erofs:local (python3, fsck.erofs, debugfs), --network none:
  /dsys (ro)  donor system tree      /dsext (ro) donor system_ext tree
  /c (ro)     content volume (donor-product, donor-mi_ext)
  /papex (ro) donor product APEX dir /vintf (ro) munch vendor etc/vintf (manifest.xml + manifest/)
  /out (rw)
"""
import hashlib, io, json, os, re, subprocess, sys, tempfile, zipfile
import xml.etree.ElementTree as ET

HIDL = re.compile(rb'((?:android|vendor|com)\.[a-z0-9_]+(?:\.[a-zA-Z0-9_]+)+)@(\d+)\.(\d+)::(I[A-Za-z0-9_]+)')
found = {}      # (pkg, major) -> {(minor, iface): set(sources)}
stats = {'filesScanned': 0, 'zipEntriesScanned': 0, 'bytesScanned': 0, 'apexPayloads': 0, 'errors': []}

def note(data, src):
    stats['bytesScanned'] += len(data)
    for m in set(HIDL.findall(data)):
        pkg, ma, mi, itf = m[0].decode(), int(m[1]), int(m[2]), m[3].decode()
        found.setdefault((pkg, ma), {}).setdefault((mi, itf), set()).add(src)

def scan_zip(data, src, depth=0):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        return False
    for n in z.namelist():
        if n.endswith(('.dex', '.so', '.jar', '.apk')) or (depth == 0 and n == 'original_apex'):
            try: d = z.read(n)
            except Exception as e:
                stats['errors'].append('%s!%s: %s' % (src, n, e)); continue
            stats['zipEntriesScanned'] += 1
            if n.endswith(('.jar', '.apk')) or n == 'original_apex':
                if not scan_zip(d, src + '!' + n, depth + 1): note(d, src + '!' + n)
            else:
                note(d, src + '!' + n)
    return True

def scan_file(p, label):
    try: data = open(p, 'rb').read()
    except OSError as e:
        stats['errors'].append('%s: %s' % (label, e)); return
    stats['filesScanned'] += 1
    if data[:2] == b'PK':
        if scan_zip(data, label): return
    note(data, label)

def scan_tree(root, tag):
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            if os.path.islink(p): continue
            if fn.endswith(('.jar', '.apk', '.so', '.dex', '.odex', '.vdex', '.oat')) or '/bin/' in p + '/' or dp.endswith('/bin') or dp.endswith('/bin/hw'):
                scan_file(p, tag + p[len(root):])

def scan_apex(p, tag):
    data = open(p, 'rb').read()
    z = zipfile.ZipFile(io.BytesIO(data))
    if 'original_apex' in z.namelist():
        z = zipfile.ZipFile(io.BytesIO(z.read('original_apex')))
    payload = z.read('apex_payload.img')
    with tempfile.TemporaryDirectory() as t:
        img = os.path.join(t, 'p.img'); open(img, 'wb').write(payload); x = os.path.join(t, 'x'); os.makedirs(x)
        if payload[1024:1028] == bytes.fromhex('e2e1f5e0'):
            r = subprocess.run(['fsck.erofs', '--extract=' + x, '--overwrite', img], capture_output=True)
        else:
            r = subprocess.run(['debugfs', '-R', 'rdump / ' + x, img], capture_output=True)
        if not os.listdir(x):
            stats['errors'].append('apex payload extraction failed: ' + tag); return
        stats['apexPayloads'] += 1
        scan_tree(x, tag + '!')

scan_tree('/dsys', 'system')
scan_tree('/dsext', 'system_ext')
for d, tag in (('/c/donor-product', 'product'), ('/c/donor-mi_ext', 'mi_ext')):
    if os.path.isdir(d): scan_tree(d, tag)
for d, tag in (('/dsys/apex', 'system/apex'), ('/dsext/apex', 'system_ext/apex'), ('/papex', 'product/apex')):
    if not os.path.isdir(d): continue
    for fn in sorted(os.listdir(d)):
        if fn.endswith(('.apex', '.capex')) and fn != 'com.android.vndk.v34.apex':
            try: scan_apex(os.path.join(d, fn), tag + '/' + fn)
            except Exception as e: stats['errors'].append('%s: %s' % (fn, e))

# ---- munch vendor HIDL HALs from the VINTF manifest + fragments ----
vendor = {}   # pkg -> {'versions': set, 'interfaces': set, 'transport': str}
files = ['/vintf/manifest.xml'] + sorted(os.path.join('/vintf/manifest', f) for f in os.listdir('/vintf/manifest'))
aidl_vendor = set(); unparsed = []
for f in files:
    try: root = ET.parse(f).getroot()
    except ET.ParseError:
        unparsed.append(os.path.basename(f)); continue
    for hal in root.findall('hal'):
        name = hal.findtext('name')
        if hal.get('format', 'hidl') != 'hidl':
            aidl_vendor.add(name); continue
        e = vendor.setdefault(name, {'versions': set(), 'interfaces': set(), 'transport': hal.findtext('transport') or ''})
        for v in hal.findall('version'): e['versions'].add(v.text.strip())
        for i in hal.findall('interface'): e['interfaces'].add(i.findtext('name'))
        for fq in hal.findall('fqname'):
            m = re.match(r'@(\d+\.\d+)::(I\w+)', fq.text.strip())
            if m: e['versions'].add(m.group(1)); e['interfaces'].add(m.group(2))

NOT_CLIENTS = {'libdumputils.so', 'lshal', 'libvintf.so', 'vintf', 'libhidlmetadata.so', 'dumpstate', 'libdumpstateutil.so'}
rows = []
for pkg in sorted(vendor):
    v = vendor[pkg]
    majors = sorted({int(x.split('.')[0]) for x in v['versions']})
    vmax = {ma: max(int(x.split('.')[1]) for x in v['versions'] if int(x.split('.')[0]) == ma) for ma in majors}
    best = {'pkg': pkg, 'vendorVersions': sorted(v['versions']), 'vendorInterfaces': sorted(x for x in v['interfaces'] if x), 'transport': v['transport']}
    refs = []
    # Not clients: the generated interface library/jar of the package itself, and tools that only carry
    # a list of HAL names (libdumputils, lshal, vintf data).
    def consumer(src):
        b = src.split('/')[-1].split('!')[-1]
        first = src.split('!')[0].split('/')[-1]
        if b.startswith(pkg + '@') or b.startswith(pkg + '-V') or first.startswith(pkg + '@') or first.startswith(pkg + '-V'): return False
        return b not in NOT_CLIENTS and first not in NOT_CLIENTS
    for ma in majors:
        for (mi, itf), srcs in sorted(found.get((pkg, ma), {}).items()):
            cons = sorted(x for x in srcs if consumer(x))
            refs.append({'version': '%d.%d' % (ma, mi), 'interface': itf, 'sources': len(srcs), 'consumers': len(cons), 'sample': cons[:6]})
    usable = [r for r in refs if r['consumers'] and int(r['version'].split('.')[1]) <= vmax[int(r['version'].split('.')[0])]]
    main_if = set(best['vendorInterfaces'])
    best['donorReferences'] = refs
    best['donorReferencesAtOrBelowVendorVersion'] = len(usable)
    best['mainInterfaceReferenced'] = any(r['interface'] in main_if for r in usable) if main_if else bool(usable)
    best['donorMaxMinorReferenced'] = max((r['version'] for r in refs), default=None, key=lambda s: tuple(map(int, s.split('.'))))
    anycons = any(r['consumers'] for r in refs)
    best['status'] = ('CLIENT_STRINGS_FOUND' if best['mainInterfaceReferenced'] else 'ONLY_OTHER_INTERFACES_OR_HIGHER_VERSIONS' if anycons else 'ONLY_INTERFACE_LIBRARY_OR_NAME_LISTS' if refs else 'NO_CLIENT_STRING_IN_DONOR')
    best['consumerSample'] = sorted({x for r in usable for x in r['sample']})[:8]
    best['clientLocations'] = sorted({s.split('/')[0].split('!')[0] + ('/apex' if '/apex/' in s else '') for r in usable for s in r['sample']})
    rows.append(best)

summary = {}
for r in rows:
    k = ('aosp:' if r['pkg'].startswith('android.') else 'vendor-ext:') + r['status']
    summary[k] = summary.get(k, 0) + 1
out = {'status': 'M17_DONOR_A17_HIDL_CLIENT_STRING_EVIDENCE_SOURCE_ONLY_NOT_RUNTIME', 'scan': {k: (v if not isinstance(v, list) else v[:20]) for k, v in stats.items()},
       'scanErrorCount': len(stats['errors']), 'vendorHidlHalCount': len(rows), 'vendorAidlHalCount': len(aidl_vendor), 'vendorAidlHals': sorted(aidl_vendor),
       'vendorManifestFilesUnparsed': unparsed, 'summary': summary, 'hals': rows,
       'distinctDescriptorPackagesInDonor': len({k[0] for k in found}),
       'limits': ['string presence only: shipped code, not proven reachable or working', 'vendor manifest fragments that are not well-formed XML are skipped',
                  'vndk.v34 APEX excluded (vendor-side copies, not framework clients)', 'AIDL HAL versions not analysed']}
json.dump(out, open('/out/m17-donor-hidl-client-evidence-v2.json', 'w'), indent=1, sort_keys=True)
print(json.dumps(out['scan'])[:400]); print('summary', summary)
for r in rows:
    if r['status'] != 'CLIENT_STRINGS_FOUND': print('  %-52s %-12s %s' % (r['pkg'], ','.join(r['vendorVersions'])[:12], r['status']))
