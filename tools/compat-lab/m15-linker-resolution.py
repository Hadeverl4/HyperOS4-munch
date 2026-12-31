#!/usr/bin/env python3
"""M15: static linker-namespace resolution of the original munch vendor HAL ELFs
against the hybrid (munch vendor + munch VNDK30 APEX + donor Android 17 system).

SOURCE-LEVEL ONLY. Nothing is executed or loaded. The rules below are a manual
transcription of the pinned AOSP android17 linkerconfig sources
(contents/namespace/vendordefault.cc, vndk.cc, section/vendor.cc):

  vendor "default" namespace : /odm/${LIB}, /vendor/${LIB}, /vendor/${LIB}/hw, /vendor/${LIB}/egl
    -> link "vndk"   for names in vndksp + vndkcore lists of the vendor VNDK version
    -> link system   for LLNDK names
  "vndk" namespace           : /odm|/vendor/${LIB}/vndk-sp, /vndk, /apex/com.android.vndk.v<ver>/${LIB}
    -> link system   for LLNDK names;  -> link "default" (allow all)
  system namespace           : /system/${LIB} (+ bionic from the runtime APEX)

Simplifications (reported in the output): only DT_NEEDED is followed (no
dlopen), Xiaomi may have changed linkerconfig, symbol versions are ignored,
weak undefined symbols are not required.

Container hyperos4-kbuild:local (python3, llvm-readelf, llvm-nm), --network none:
  /m (ro)          volume from m15-extract.sh: vendor/, vndk30/
  /elf (ro)        work/compat-lab/m13-stock-hal-elf/vendor (the 11 SHA-pinned HAL ELFs)
  /dsys (ro)       donor system tree (donor-system-full/system)
  /drt (ro)        donor runtime APEX payload root (donor-runtime-root)
  /ssys (ro)       stock system tree (for linker.config.pb comparison)
  /m13 (ro)        M13 report json
  /out (rw)
"""
import hashlib, json, os, re, subprocess, sys

def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def lines(p):
    return [l.strip() for l in open(p, encoding='utf-8', errors='replace') if l.strip() and not l.startswith('#')]

# ---- linker.config.pb (schema: pinned build/soong linkerconfig/proto/linker_config.proto) ----
def varint(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 0x7F) << s; s += 7
        if not c & 0x80: return v, i

def decode_linker_config(p):
    b = open(p, 'rb').read(); i = 0
    out = {'permittedPaths': [], 'visible': False, 'provideLibs': [], 'requireLibs': [], 'contributions': [], 'unknownFields': []}
    names = {1: 'permittedPaths', 3: 'provideLibs', 4: 'requireLibs'}
    while i < len(b):
        tag, i = varint(b, i); f, wt = tag >> 3, tag & 7
        if wt == 0:
            v, i = varint(b, i)
            if f == 2: out['visible'] = bool(v)
            else: out['unknownFields'].append(f)
        elif wt == 2:
            n, i = varint(b, i); data = b[i:i + n]; i += n
            if f in names: out[names[f]].append(data.decode('utf-8'))
            elif f == 5:
                j = 0; c = {'namespace': None, 'paths': []}
                while j < len(data):
                    t, j = varint(data, j); n2, j = varint(data, j); s = data[j:j + n2].decode('utf-8'); j += n2
                    if t >> 3 == 1: c['namespace'] = s
                    elif t >> 3 == 2: c['paths'].append(s)
                out['contributions'].append(c)
            else: out['unknownFields'].append(f)
        else:
            sys.exit('unexpected wire type in ' + p)
    out['sha256'] = sha(p); out['bytes'] = len(b)
    return out

lc_stock = decode_linker_config('/ssys/etc/linker.config.pb')
lc_donor = decode_linker_config('/dsys/etc/linker.config.pb')

# ---- library universes ----
VNDKSP = set(lines('/m/vndk30/etc/vndksp.libraries.30.txt'))
VNDKCORE = set(lines('/m/vndk30/etc/vndkcore.libraries.30.txt'))
LLNDK30 = set(lines('/m/vndk30/etc/llndk.libraries.30.txt'))
LLNDK_DONOR = set(lines('/dsys/etc/llndk.libraries.txt'))

def elf_info(path):
    h = sh('llvm-readelf', '-h', '-d', path)
    cls = 'ELF64' if 'ELF64' in h else 'ELF32'
    needed = re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]', h)
    und, dfn = set(), set()
    for l in sh('llvm-nm', '-D', path).splitlines():
        m = re.match(r'^\s*([0-9a-f]*)\s+([A-Za-z])\s+(\S+)$', l)
        if not m: continue
        name = m.group(3).split('@')[0]
        if m.group(2) == 'U': und.add(name)
        elif m.group(2) in 'wv' and not m.group(1).strip('0'): pass  # weak undefined: optional
        elif m.group(2) not in 'Uwv' or m.group(1).strip('0'): dfn.add(name)
    return cls, needed, und, dfn

cache = {}
def info(path):
    if path not in cache: cache[path] = elf_info(path)
    return cache[path]

# Negative control: M15_NO_VNDK=1 pretends the VNDK30 APEX is not installed (as on the unmodified donor).
NO_VNDK = os.environ.get('M15_NO_VNDK') == '1'
OUT = '/out/m15-linker-namespace-resolution-%s.json' % ('control-no-vndk30-v1' if NO_VNDK else 'v1')

def first(*paths):
    for p in paths:
        if NO_VNDK and p.startswith('/m/vndk30/'): continue
        if os.path.isfile(p): return p
    return None

def resolve(lib, cls, ns):
    """return (provider label, real path in container) following the transcribed rules"""
    L = 'lib64' if cls == 'ELF64' else 'lib'
    def system():
        p = first('/dsys/%s/%s' % (L, lib), '/drt/%s/bionic/%s' % (L, lib), '/drt/%s/%s' % (L, lib))
        if p: return ('DONOR_SYSTEM' if p.startswith('/dsys') else 'DONOR_RUNTIME_APEX'), p
        return 'MISSING_IN_DONOR_SYSTEM', None
    if ns == 'system':
        return system()
    if ns == 'default':
        p = first('/m/vendor/%s/%s' % (L, lib), '/m/vendor/%s/hw/%s' % (L, lib), '/m/vendor/%s/egl/%s' % (L, lib))
        if p: return 'VENDOR', p
    if ns in ('default', 'vndk') and (lib in VNDKSP or lib in VNDKCORE):
        p = first('/m/vendor/%s/vndk-sp/%s' % (L, lib), '/m/vendor/%s/vndk/%s' % (L, lib), '/m/vndk30/%s/%s' % (L, lib))
        if p: return ('VNDK30_APEX' if p.startswith('/m/vndk30') else 'VENDOR_VNDK_DIR'), p
        return 'VNDK_LISTED_BUT_FILE_MISSING', None
    if lib in LLNDK30 or lib in LLNDK_DONOR:
        lab, p = system()
        if lab.startswith('DONOR') and lib not in LLNDK_DONOR: lab += '_BUT_NOT_IN_DONOR_LLNDK_LIST'
        return lab, p
    if ns == 'vndk':  # vndk -> default: allow all
        p = first('/m/vendor/%s/%s' % (L, lib))
        if p: return 'VENDOR', p
    return 'UNRESOLVED', None

NS_OF = {'VENDOR': 'default', 'VENDOR_VNDK_DIR': 'vndk', 'VNDK30_APEX': 'vndk'}

def closure(root_path):
    cls, needed, und, _ = info(root_path)
    seen, order, problems, edges = {}, [], [], []
    queue = [(n, 'default', os.path.basename(root_path)) for n in needed]
    while queue:
        lib, ns, parent = queue.pop(0)
        if lib in seen: continue
        lab, p = resolve(lib, cls, ns)
        seen[lib] = (lab, p); order.append(lib); edges.append([parent, lib, lab])
        if not p:
            problems.append({'lib': lib, 'requestedBy': parent, 'result': lab}); continue
        c2, n2, _, _ = info(p)
        if c2 != cls:
            problems.append({'lib': lib, 'requestedBy': parent, 'result': 'ELF_CLASS_MISMATCH'}); continue
        nxt = NS_OF.get(lab.split('_BUT_')[0], 'system')
        queue += [(n, nxt, lib) for n in n2]
    exports = set()
    for lib, (lab, p) in seen.items():
        if p: exports |= info(p)[3]
    missing_syms = sorted(und - exports)
    return cls, needed, seen, order, problems, missing_syms, len(und)

m13 = json.load(open('/m13'))
report = {'status': 'M15_STATIC_LINKER_NAMESPACE_RESOLUTION_SOURCE_ONLY_NOT_RUNTIME',
          'rulesTranscribedFrom': 'AOSP platform/system/linkerconfig @ f6b4bd983b909a907cf7e9fae8a6365d827638b6 (android17-release): vendordefault.cc, vndk.cc, section/vendor.cc',
          'limits': ['DT_NEEDED only; dlopen/HIDL passthrough loads not followed', 'Xiaomi linkerconfig may differ from AOSP',
                     'symbol versions ignored; C++ ABI/layout not checked', 'no ELF executed or loaded'],
          'lists': {'vndksp30': len(VNDKSP), 'vndkcore30': len(VNDKCORE), 'llndk30': len(LLNDK30), 'llndkDonorA17': len(LLNDK_DONOR),
                    'llndk30NotInDonorList': sorted(LLNDK30 - LLNDK_DONOR), 'donorLlndkNotIn30': sorted(LLNDK_DONOR - LLNDK30)},
          'linkerConfig': {'stockA14': lc_stock, 'donorA17': lc_donor,
                           'provideLibsOnlyStock': sorted(set(lc_stock['provideLibs']) - set(lc_donor['provideLibs'])),
                           'provideLibsOnlyDonor': sorted(set(lc_donor['provideLibs']) - set(lc_stock['provideLibs'])),
                           'requireLibsOnlyStock': sorted(set(lc_stock['requireLibs']) - set(lc_donor['requireLibs'])),
                           'requireLibsOnlyDonor': sorted(set(lc_donor['requireLibs']) - set(lc_stock['requireLibs']))},
          'files': []}
for f in m13['files']:
    p = '/elf/' + f['path']
    if sha(p) != f['sha256']: sys.exit('M13 ELF changed: ' + f['path'])
    if sha('/m/vendor/' + f['path']) != f['sha256']: sys.exit('volume copy differs from M13 ELF: ' + f['path'])
    cls, needed, seen, order, problems, missing, nund = closure(p)
    if sorted(needed) != sorted(f['dynamicNeeded']): sys.exit('NEEDED differs from M13 for ' + f['path'])
    report['files'].append({'path': f['path'], 'sha256': f['sha256'], 'elfClass': cls,
        'directNeeded': [{'lib': n, 'provider': seen[n][0]} for n in needed],
        'closureLibraries': len(order), 'closureByProvider': {k: sum(1 for l in order if seen[l][0] == k) for k in sorted({seen[l][0] for l in order})},
        'libraryProblems': problems, 'undefinedSymbols': nund, 'undefinedSymbolsNotExportedByClosure': missing[:60],
        'undefinedSymbolsNotExportedCount': len(missing)})
    print('%-58s %s direct %2d closure %3d problems %d undef %4d unresolved-syms %d' % (f['path'], cls, len(needed), len(order), len(problems), nund, len(missing)))

# focused question from M14: who provides android::wifi_system::InterfaceTool for the stock wifi HAL?
w = '/m/vndk30/lib64/libwifi-system-iface.so'
report['wifiSystemIface'] = {'inVndkCore30': 'libwifi-system-iface.so' in VNDKCORE, 'inVndkSp30': 'libwifi-system-iface.so' in VNDKSP,
    'vndk30ApexFile': os.path.isfile(w), 'vndk30ApexSha256': sha(w) if os.path.isfile(w) else None,
    'interfaceToolSymbolsExported': sorted(s for s in info(w)[3] if 'InterfaceTool' in s) if os.path.isfile(w) else [],
    'inDonorSystemLib64': os.path.isfile('/dsys/lib64/libwifi-system-iface.so')}
uniq = {}
for f in report['files']:
    for d in f['directNeeded']: uniq.setdefault(d['lib'], set()).add(d['provider'])
report['uniqueDirectNeeded'] = {k: sorted(v) for k, v in sorted(uniq.items())}
report['uniqueDirectNeededCount'] = len(uniq)
report['providerSummary'] = {}
for k, v in uniq.items():
    for x in v: report['providerSummary'][x] = report['providerSummary'].get(x, 0) + 1
report['negativeControlWithoutVndk30'] = NO_VNDK
json.dump(report, open(OUT, 'w'), indent=1, sort_keys=True)
print('unique direct NEEDED', len(uniq), report['providerSummary'])
print('wifi-system-iface', {k: (v if not isinstance(v, list) else len(v)) for k, v in report['wifiSystemIface'].items()})
print('linker.config diff: provide only stock', len(report['linkerConfig']['provideLibsOnlyStock']), 'only donor', len(report['linkerConfig']['provideLibsOnlyDonor']),
      '| require only stock', len(report['linkerConfig']['requireLibsOnlyStock']), 'only donor', len(report['linkerConfig']['requireLibsOnlyDonor']))
