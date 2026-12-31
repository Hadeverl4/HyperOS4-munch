#!/usr/bin/env python3
"""M16: static linker-namespace sweep of EVERY dynamic ELF in the original munch
vendor (and odm) against the hybrid: munch vendor + munch VNDK30 APEX + donor
Android 17 system LLNDK/bionic. Same transcribed AOSP android17 linkerconfig
rules as M15 (see m15-linker-resolution.py). SOURCE-LEVEL ONLY; nothing is
executed or loaded.

Three outputs in one JSON:
  A. per-ELF DT_NEEDED closure: unresolved libraries, undefined symbols that no
     library of the closure exports (classified by where else they exist)
  B. LLNDK ABI regression: dynamic symbols exported by a stock Android 14 LLNDK
     library but not by the donor Android 17 one, and the vendor ELFs importing them
  C. dlopen candidates: "*.so" strings inside vendor ELFs that resolve nowhere
     a vendor process may load from (diagnostic, many are optional)

Container hyperos4-kbuild:local, --network none. Mounts as in M15:
  /m (ro) /dsys (ro) /dsext (ro, donor system_ext) /drt (ro) /ssys (ro) /odm (ro, stock odm tree)
  /m15 (ro, M15 report json: decoded donor linker.config.pb) /out (rw)
"""
import hashlib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, errors='replace').stdout

def lines(p):
    return [l.strip() for l in open(p, encoding='utf-8', errors='replace') if l.strip() and not l.startswith('#')]

VNDKSP = set(lines('/m/vndk30/etc/vndksp.libraries.30.txt'))
VNDKCORE = set(lines('/m/vndk30/etc/vndkcore.libraries.30.txt'))
LLNDK30 = set(lines('/m/vndk30/etc/llndk.libraries.30.txt'))
LLNDK_DONOR = set(lines('/dsys/etc/llndk.libraries.txt'))
SYSTEM_REQUIRES_FROM_APEX = set(json.load(open('/m15'))['linkerConfig']['donorA17']['requireLibs'])

def is_elf(p):
    try:
        with open(p, 'rb') as f:
            h = f.read(20)
        return h[:4] == b'\x7fELF' and h[16] in (2, 3) and h[18] in (0x28, 0xB7)  # ET_EXEC/ET_DYN, ARM/AArch64
    except OSError:
        return False

def elf_info(path):
    h = sh('llvm-readelf', '-h', '-d', '-l', path)
    cls = 'ELF64' if 'ELF64' in h else 'ELF32'
    needed = re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]', h)
    soname = re.search(r'\(SONAME\)\s+Library soname: \[([^\]]+)\]', h)
    und, dfn = set(), set()
    for l in sh('llvm-nm', '-D', path).splitlines():
        m = re.match(r'^\s*([0-9a-f]*)\s+([A-Za-z])\s+(\S+)$', l)
        if not m: continue
        name = m.group(3).split('@')[0]
        if m.group(2) == 'U': und.add(name)
        elif m.group(2) in 'wv' and not m.group(1).strip('0'): pass
        else: dfn.add(name)
    return {'cls': cls, 'needed': needed, 'und': und, 'dfn': dfn, 'interp': 'INTERP' in h, 'dynamic': 'DYNAMIC' in h or bool(needed),
            'soname': soname.group(1) if soname else None}

cache = {}
def info(path):
    if path not in cache: cache[path] = elf_info(path)
    return cache[path]

# Negative control: M16_NO_VNDK=1 pretends the VNDK30 APEX is not installed.
NO_VNDK = os.environ.get('M16_NO_VNDK') == '1'
OUT = '/out/m16-vendor-static-linker-sweep-%s.json' % ('control-no-vndk30-v1' if NO_VNDK else 'v1')

def first(*paths):
    for p in paths:
        if NO_VNDK and p.startswith('/m/vndk30/'): continue
        if os.path.isfile(p): return p
    return None

def resolve(lib, cls, ns, origin_dir=None):
    L = 'lib64' if cls == 'ELF64' else 'lib'
    def system():
        # system namespace: /system/${LIB}, /system_ext/${LIB}, bionic from the runtime APEX; libraries that the
        # donor system declares as required from APEXes (linker.config.pb requireLibs) are accepted by name only.
        p = first('/dsys/%s/%s' % (L, lib), '/dsext/%s/%s' % (L, lib), '/drt/%s/bionic/%s' % (L, lib), '/drt/%s/%s' % (L, lib))
        if p: return ('DONOR_SYSTEM' if p.startswith('/dsys') else 'DONOR_SYSTEM_EXT' if p.startswith('/dsext') else 'DONOR_RUNTIME_APEX'), p
        if lib in SYSTEM_REQUIRES_FROM_APEX: return 'DONOR_APEX_BY_SYSTEM_REQUIRELIBS_FILE_NOT_CHECKED', None
        return 'MISSING_IN_DONOR_SYSTEM', None
    if ns == 'system': return system()
    if ns == 'default':
        cand = ['/odm/%s/%s' % (L, lib), '/m/vendor/%s/%s' % (L, lib), '/m/vendor/%s/hw/%s' % (L, lib), '/m/vendor/%s/egl/%s' % (L, lib)]
        p = first(*cand)
        if p: return 'VENDOR', p
    if ns in ('default', 'vndk') and (lib in VNDKSP or lib in VNDKCORE):
        p = first('/m/vendor/%s/vndk-sp/%s' % (L, lib), '/m/vendor/%s/vndk/%s' % (L, lib), '/m/vndk30/%s/%s' % (L, lib))
        if p: return ('VNDK30_APEX' if p.startswith('/m/vndk30') else 'VENDOR_VNDK_DIR'), p
        return 'VNDK_LISTED_BUT_FILE_MISSING', None
    if lib in LLNDK30 or lib in LLNDK_DONOR:
        lab, p = system()
        if lab.startswith('DONOR') and lib not in LLNDK_DONOR: lab += '_BUT_NOT_IN_DONOR_LLNDK_LIST'
        return lab, p
    if ns == 'vndk':
        p = first('/m/vendor/%s/%s' % (L, lib))
        if p: return 'VENDOR', p
    # not in the AOSP search paths: remember whether the file sits next to the requester (subdir namespaces, RUNPATH-less)
    if origin_dir:
        p = first(os.path.join(origin_dir, lib))
        if p: return 'VENDOR_SAME_DIRECTORY_NOT_IN_DEFAULT_SEARCH_PATH', p
    return 'UNRESOLVED', None

NS_OF = {'VENDOR': 'default', 'VENDOR_VNDK_DIR': 'vndk', 'VNDK30_APEX': 'vndk', 'VENDOR_SAME_DIRECTORY_NOT_IN_DEFAULT_SEARCH_PATH': 'default'}

# ---- enumerate vendor/odm dynamic ELFs ----
roots = [('/m/vendor', 'vendor'), ('/odm', 'odm')]
elfs = []
for root, tag in roots:
    if not os.path.isdir(root): continue
    for dp, _, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            if not os.path.islink(p) and is_elf(p): elfs.append((tag, p))
with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
    list(ex.map(lambda t: info(t[1]), elfs))
elfs = [(t, p) for t, p in elfs if info(p)['dynamic']]

# global export index of everything a vendor process could conceivably reach
pool = [p for _, p in elfs]
for L in ('lib', 'lib64'):
    d = '/m/vndk30/' + L
    pool += [os.path.join(d, f) for f in os.listdir(d) if f.endswith('.so') and os.path.isfile(os.path.join(d, f))]
    for lib in sorted(LLNDK30 | LLNDK_DONOR):
        p = first('/dsys/%s/%s' % (L, lib), '/drt/%s/bionic/%s' % (L, lib))
        if p: pool.append(p)
with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
    list(ex.map(info, pool))
export_index = {'ELF32': {}, 'ELF64': {}}
for p in pool:
    i = info(p)
    for s in i['dfn']: export_index[i['cls']].setdefault(s, p)

def closure(path):
    i = info(path); cls = i['cls']
    seen, problems = {}, []
    queue = [(n, 'default', path) for n in i['needed']]
    while queue:
        lib, ns, parent = queue.pop(0)
        if lib in seen: continue
        lab, p = resolve(lib, cls, ns, os.path.dirname(parent))
        seen[lib] = (lab, p)
        if not p:
            problems.append({'lib': lib, 'requestedBy': parent.replace('/m/vendor/', 'vendor/'), 'result': lab}); continue
        if info(p)['cls'] != cls:
            problems.append({'lib': lib, 'requestedBy': parent.replace('/m/vendor/', 'vendor/'), 'result': 'ELF_CLASS_MISMATCH'}); continue
        queue += [(n, NS_OF.get(lab.split('_BUT_')[0], 'system'), p) for n in info(p)['needed']]
    exports = set(i['dfn'])
    for lab, p in seen.values():
        if p: exports |= info(p)['dfn']
    return seen, problems, sorted(i['und'] - exports)

files, lib_missing, sym_missing_nowhere, apex_named = [], {}, {}, {}
summary = {'elfs': 0, 'executables': 0, 'sharedObjects': 0, 'withLibraryProblems': 0, 'executablesWithUnexportedSymbols': 0,
           'sharedObjectsWithUnexportedSymbols': 0, 'clean': 0, 'samedirOnly': 0}
for tag, p in sorted(elfs, key=lambda x: x[1]):
    i = info(p); seen, problems, missing = closure(p)
    rel = p.replace('/m/vendor/', 'vendor/').replace('/odm/', 'odm/')
    hard = [x for x in problems if x['result'] not in ('VENDOR_SAME_DIRECTORY_NOT_IN_DEFAULT_SEARCH_PATH', 'DONOR_APEX_BY_SYSTEM_REQUIRELIBS_FILE_NOT_CHECKED')]
    apex_by_name = sorted({x['lib'] for x in problems if x['result'] == 'DONOR_APEX_BY_SYSTEM_REQUIRELIBS_FILE_NOT_CHECKED'})
    for l in apex_by_name: apex_named.setdefault(l, set()).add(rel)
    samedir = sorted(l for l, (lab, _) in seen.items() if lab == 'VENDOR_SAME_DIRECTORY_NOT_IN_DEFAULT_SEARCH_PATH')
    nowhere = [s for s in missing if s not in export_index[i['cls']]]
    elsewhere = [s for s in missing if s in export_index[i['cls']]]
    summary['elfs'] += 1
    summary['executables' if i['interp'] else 'sharedObjects'] += 1
    if hard: summary['withLibraryProblems'] += 1
    if missing: summary['executablesWithUnexportedSymbols' if i['interp'] else 'sharedObjectsWithUnexportedSymbols'] += 1
    if not hard and not missing: summary['clean'] += 1
    if samedir: summary['samedirOnly'] += 1
    for x in hard: lib_missing.setdefault(x['lib'], {'result': x['result'], 'requesters': set()})['requesters'].add(rel)
    for s in nowhere: sym_missing_nowhere.setdefault(s, set()).add(rel)
    if hard or missing or samedir:
        files.append({'path': rel, 'elfClass': i['cls'], 'executable': i['interp'], 'libraryProblems': hard, 'sameDirectoryOnly': samedir,
                      'unexportedSymbolsCount': len(missing), 'unexportedExistNowhereInHybrid': nowhere[:40], 'unexportedExistNowhereCount': len(nowhere),
                      'unexportedExportedElsewhereCount': len(elsewhere), 'unexportedExportedElsewhereSample': [[s, export_index[i['cls']][s].replace('/m/', '')] for s in elsewhere[:8]]})

# ---- B. LLNDK ABI regression stock A14 -> donor A17 ----
llndk = []
for L, cls in (('lib64', 'ELF64'), ('lib', 'ELF32')):
    for lib in sorted(LLNDK30):
        sp, dp = first('/ssys/%s/%s' % (L, lib)), first('/dsys/%s/%s' % (L, lib), '/drt/%s/bionic/%s' % (L, lib))
        row = {'lib': lib, 'arch': L, 'stockFile': bool(sp), 'donorFile': bool(dp)}
        if sp and dp:
            removed = info(sp)['dfn'] - info(dp)['dfn']
            users = {}
            for _, p in elfs:
                i = info(p)
                if i['cls'] == cls:
                    hit = i['und'] & removed
                    if hit: users[p.replace('/m/vendor/', 'vendor/')] = sorted(hit)[:20]
            row.update({'stockExports': len(info(sp)['dfn']), 'donorExports': len(info(dp)['dfn']), 'removedInDonor': len(removed),
                        'vendorElfsImportingRemoved': users})
        llndk.append(row)

# ---- C. dlopen string candidates ----
all_vendor_names = {}
for _, p in elfs: all_vendor_names.setdefault(os.path.basename(p), p)
vndk_names = set(os.listdir('/m/vndk30/lib64')) | set(os.listdir('/m/vndk30/lib'))
donor_sys = set(os.listdir('/dsys/lib64')) | (set(os.listdir('/dsys/lib')) if os.path.isdir('/dsys/lib') else set())
stock_sys = set(os.listdir('/ssys/lib64')) | (set(os.listdir('/ssys/lib')) if os.path.isdir('/ssys/lib') else set())
pat = re.compile(rb'(?<![A-Za-z0-9_.@+-])((?:lib|android\.|vendor\.)[A-Za-z0-9_.@+-]{2,80}\.so)(?![A-Za-z0-9_])')
cand = {}
for _, p in elfs:
    try: data = open(p, 'rb').read()
    except OSError: continue
    for m in set(pat.findall(data)):
        cand.setdefault(m.decode(), set()).add(p.replace('/m/vendor/', 'vendor/'))
nowhere_names = []
dl = {'referencedNames': len(cand), 'inVendor': 0, 'inVndk30': 0, 'llndk': 0, 'donorSystemOnlyNotLlndk': [], 'stockSystemOnlyGoneInDonor': [], 'nowhere': 0}
for name, users in sorted(cand.items()):
    if name in all_vendor_names: dl['inVendor'] += 1
    elif name in vndk_names: dl['inVndk30'] += 1
    elif name in LLNDK_DONOR or name in LLNDK30: dl['llndk'] += 1
    elif name in donor_sys: dl['donorSystemOnlyNotLlndk'].append({'lib': name, 'users': len(users), 'sample': sorted(users)[:3], 'alsoInStockSystem': name in stock_sys})
    elif name in stock_sys: dl['stockSystemOnlyGoneInDonor'].append({'lib': name, 'users': len(users), 'sample': sorted(users)[:3]})
    else:
        dl['nowhere'] += 1; nowhere_names.append([name, len(users), sorted(users)[:2]])

report = {'status': 'M16_FULL_VENDOR_STATIC_LINKER_SWEEP_SOURCE_ONLY_NOT_RUNTIME', 'summary': summary,
          'missingLibraries': {k: {'result': v['result'], 'requesterCount': len(v['requesters']), 'requesters': sorted(v['requesters'])[:12]} for k, v in sorted(lib_missing.items())},
          'symbolsExportedNowhere': {'count': len(sym_missing_nowhere), 'top': [[s, len(u), sorted(u)[:3]] for s, u in sorted(sym_missing_nowhere.items(), key=lambda x: -len(x[1]))[:60]]},
          'donorApexLibrariesAcceptedByNameOnly': {k: len(v) for k, v in sorted(apex_named.items())},
          'dlopenNowhereTop': [],
          'filesWithFindings': files, 'llndkAbi': llndk, 'dlopenCandidates': dl,
          'limits': ['DT_NEEDED closure only; dlopen strings are a heuristic', 'shared objects may legitimately get symbols from the loading executable',
                     'rules transcribed from AOSP linkerconfig; Xiaomi may differ', 'symbol versions and C++ ABI not checked', 'stock bionic not available for the LLNDK ABI diff']}
report['dlopenNowhereTop'] = sorted(nowhere_names, key=lambda x: -x[1])[:131]
report['negativeControlWithoutVndk30'] = NO_VNDK
report['summary']['undefinedSymbolReferencesChecked'] = sum(len(info(p)['und']) for _, p in elfs)
report['summary']['elfsWithUndefinedSymbols'] = sum(1 for _, p in elfs if info(p)['und'])
json.dump(report, open(OUT, 'w'), indent=1, sort_keys=True, default=sorted)
print(json.dumps(summary))
print('missing libraries:', {k: v['requesterCount'] for k, v in report['missingLibraries'].items()})
print('symbols exported nowhere:', len(sym_missing_nowhere), '| donor APEX libs accepted by name:', {k: len(v) for k, v in apex_named.items()})
print('LLNDK with removed symbols:', [(r['lib'], r['arch'], r['removedInDonor'], len(r['vendorElfsImportingRemoved'])) for r in llndk if r.get('removedInDonor')])
print('LLNDK missing donor file:', [(r['lib'], r['arch']) for r in llndk if r['stockFile'] and not r['donorFile']])
print('dlopen:', {k: (v if isinstance(v, int) else len(v)) for k, v in dl.items()})
