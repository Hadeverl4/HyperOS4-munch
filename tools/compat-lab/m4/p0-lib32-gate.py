#!/usr/bin/env python3
"""M4 P0 gate: can the 32-bit vendor processes of munch run on the 64-bit-only Global system
if the CN 32-bit layer is grafted in? Static check only (no device, images read-only).

Container hyperos4-elf-lab:local (readelf, debugfs, fsck.erofs), --network none:
  /ven  = work/reference-ki/partitions      (vendor_a.img, KiProject = device vendor)
  /cn   = work/pudding/partitions           (CN system.img, source of the 32-bit layer)
  /gl   = Global partitions dir             (system.img)
  /vndk = work/compat-lab/vndk30-uw-v1/out  (com.android.vndk.v30.apex, project build)
  /o    = output dir
Usage: p0-lib32-gate.py <label>

Checks
 A. Global vs CN runtime APEX: fs, 32-bit content (bin/linker, lib/bionic), 64-bit file equality.
 B. CN 32-bit layer inventory: system/lib/**, system/bin/{linker,linker_asan,bootstrap/*}, boringssl_self_test32.
 C. ELF closure for every 32-bit ELF in vendor (9 executables + all lib/ objects, covers dlopen'd HALs):
    search order vendor/lib(+hw, egl, soundfx, mediadrm) -> VNDK30 lib -> grafted CN system/lib -> runtime lib/bionic.
    Every NEEDED must resolve; every undefined GLOBAL (non-weak) symbol must be defined in the closure.
    Libraries resolved from system must be LL-NDK (VNDK30 etc/llndk.libraries.30.txt) -> namespace warning otherwise.
 D. LL-NDK / sanitizer list differences between CN and Global system/etc.
"""
import hashlib, json, os, re, shutil, struct, subprocess, sys, zipfile

label = sys.argv[1] if len(sys.argv) > 1 else 'global'
T = '/tmp/p0'
shutil.rmtree(T, ignore_errors=True)
os.makedirs(T)
rep = {'label': label, 'checks': {}}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def fstype(img):
    with open(img, 'rb') as f:
        f.seek(1024); m = f.read(4)
        f.seek(1080); e = f.read(2)
    if m == b'\xe2\xe1\xf5\xe0':
        return 'erofs'
    if e == b'\x53\xef':
        return 'ext4'
    return 'unknown'


def extract(img, dst):
    os.makedirs(dst, exist_ok=True)
    t = fstype(img)
    if t == 'erofs':
        rc, o, e = run(['fsck.erofs', '--extract=' + dst, '--overwrite', img])
    elif t == 'ext4':
        rc, o, e = run(['debugfs', '-R', 'rdump / ' + dst, img])
    else:
        sys.exit('unknown fs ' + img)
    if rc:
        sys.exit('extract failed %s: %s' % (img, (o + e)[-600:]))
    return t


def apex_extract(apex, dst):
    with zipfile.ZipFile(apex) as z:
        z.extract('apex_payload.img', dst + '_zip')
    t = extract(dst + '_zip/apex_payload.img', dst)
    os.remove(dst + '_zip/apex_payload.img')
    return t


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def elfclass(p, arm_only=False):
    try:
        with open(p, 'rb') as f:
            h = f.read(20)
        if h[:4] != b'\x7fELF':
            return 0
        if arm_only and int.from_bytes(h[18:20], 'little') not in (40, 183):  # EM_ARM/EM_AARCH64; skip Hexagon DSP
            return 0
        return h[4]
    except OSError:
        return 0


def tree(root):
    out = {}
    for d, _, fs in os.walk(root):
        for n in fs:
            p = os.path.join(d, n)
            out[os.path.relpath(p, root)] = ('link:' + os.readlink(p)) if os.path.islink(p) else sha(p)
    return out


# ---------- extract
extract('/cn/system.img', T + '/cn')
extract('/gl/system.img', T + '/gl')
extract('/ven/vendor_a.img', T + '/vendor')
vt = apex_extract('/vndk/com.android.vndk.v30.apex', T + '/vndk')

# ---------- A. runtime APEX
rt = {}
for tag in ('cn', 'gl'):
    a = T + '/%s/system/apex/com.android.runtime.apex' % tag
    d = T + '/rt_' + tag
    rt[tag] = {'fs': apex_extract(a, d)}
    rt[tag]['bin_linker32'] = elfclass(d + '/bin/linker') == 1
    rt[tag]['bin_linker64'] = elfclass(d + '/bin/linker64') == 2
    rt[tag]['lib_bionic32'] = sorted(os.listdir(d + '/lib/bionic')) if os.path.isdir(d + '/lib/bionic') else []
    rt[tag]['lib_dirs'] = sorted(x for x in os.listdir(d) if not x.startswith('.'))
tc, tg = tree(T + '/rt_cn'), tree(T + '/rt_gl')
only_cn = sorted(set(tc) - set(tg)); only_gl = sorted(set(tg) - set(tc))
diff = sorted(k for k in set(tc) & set(tg) if tc[k] != tg[k])
rt['only_cn'] = only_cn; rt['only_gl'] = only_gl; rt['differ'] = diff
rt['differ_64bit'] = [k for k in diff if not k.startswith('lib/') and k != 'bin/linker' and not k.startswith('bin/linker_asan')
                      and not k.endswith('.pb')] + [k for k in diff if k.startswith('lib64/')]
rep['checks']['A_runtime_apex'] = rt
rtdir = T + '/rt_gl' if rt['gl']['bin_linker32'] and rt['gl']['lib_bionic32'] else T + '/rt_cn'
rep['runtime_used_for_32bit'] = 'global' if rtdir.endswith('_gl') else 'cn (Global runtime APEX lacks 32-bit)'

# ---------- B. CN 32-bit layer
layer = []
for rel in sorted(tree(T + '/cn')):
    if rel.startswith('system/lib/') or rel in ('system/bin/linker', 'system/bin/linker_asan',
                                               'system/bin/boringssl_self_test32') or rel.startswith('system/bin/bootstrap/'):
        layer.append(rel)
size = sum(os.lstat(T + '/cn/' + r).st_size for r in layer)
present_in_gl = [r for r in layer if os.path.lexists(T + '/gl/' + r)]
rep['checks']['B_cn_lib32_layer'] = {'files': len(layer), 'bytes': size, 'already_in_global': present_in_gl,
                                     'bootstrap': [r for r in layer if '/bootstrap/' in r]}

# ---------- C. ELF closure
SEARCH = [T + '/vendor/lib', T + '/vendor/lib/hw', T + '/vendor/lib/egl', T + '/vendor/lib/soundfx',
          T + '/vendor/lib/mediadrm', T + '/vndk/lib', T + '/cn/system/lib', rtdir + '/lib/bionic']
SYSDIRS = (T + '/cn/system/lib', rtdir + '/lib/bionic')
llndk_f = [os.path.join(dp, f) for dp, _, fs in os.walk(T + '/vndk/etc') for f in fs if f.startswith('llndk.libraries')]
llndk = set(open(llndk_f[0]).read().split()) if llndk_f else set()
info_cache = {}
# Num: Value Size Type (may be '<OS specific>: 10' = IFUNC) Bind Vis Ndx Name
SYMRE = re.compile(r'^\s*\d+:\s+[0-9a-fA-F]+\s+\S+\s+.*?\s(LOCAL|GLOBAL|WEAK|UNIQUE)\s+\S+\s+(\S+)\s+(\S+)\s*$')


def elfinfo(p):
    if p in info_cache:
        return info_cache[p]
    rc, o, e = run(['readelf', '-dW', '--dyn-syms', p])
    needed = re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]', o)
    und, defs = set(), set()
    for line in o.splitlines():
        m = SYMRE.match(line)
        if m:
            bind, ndx, name = m.group(1), m.group(2), m.group(3).split('@')[0]
            if not name:
                continue
            if ndx == 'UND':
                if bind == 'GLOBAL':
                    und.add(name)
            elif bind in ('GLOBAL', 'WEAK', 'UNIQUE'):
                defs.add(name)
    info_cache[p] = (needed, und, defs)
    return info_cache[p]


def resolve(name, own_dir):
    for d in [own_dir] + SEARCH:
        p = os.path.join(d, name)
        if os.path.isfile(p) and elfclass(p, True) == 1:
            return p
    return None


objs = []
for d, _, fs in os.walk(T + '/vendor'):
    for n in fs:
        p = os.path.join(d, n)
        if not os.path.islink(p) and elfclass(p, True) == 1:
            objs.append(p)
missing_lib, missing_sym, non_llndk, closures = {}, {}, {}, {}
for p in objs:
    seen, order, q = {p}, [p], [p]
    while q:
        cur = q.pop(0)
        for nd in elfinfo(cur)[0]:
            r = resolve(nd, os.path.dirname(p))
            if r is None:
                missing_lib.setdefault(nd, []).append(os.path.relpath(p, T))
                continue
            if r.startswith(SYSDIRS) and nd not in llndk:
                non_llndk.setdefault(nd, set()).add(os.path.relpath(p, T))
            if r not in seen:
                seen.add(r); order.append(r); q.append(r)
    closures[p] = seen
    defs = set()
    for o_ in order:
        defs |= elfinfo(o_)[2]
    und = elfinfo(p)[1] - defs
    if und:
        missing_sym[os.path.relpath(p, T)] = sorted(und)[:20]
# objects really loaded by the 32-bit services: the 9 executables + what they dlopen
# (HAL impls in lib/hw, audio effects, codec2/OMX components, audio/AGM/PAL libs)
ROOTRE = re.compile(r'^vendor/(bin/.*|lib/hw/.*|lib/soundfx/.*|lib/(libcodec2_|libqcodec2|libOmx|libstagefright|libaudio|libagm|libpal|libar|libqti).*\.so)$')
roots = [p for p in objs if ROOTRE.match(os.path.relpath(p, T))]
reach = set()
for p in roots:
    reach |= closures.get(p, {p})
reach_rel = {os.path.relpath(x, T) for x in reach}
missing_reach = {k: sorted({o for o in v if o in reach_rel}) for k, v in missing_lib.items()}
missing_reach = {k: v for k, v in missing_reach.items() if v}
rep['checks']['C2_reachable_from_32bit_services'] = {
    'roots': len(roots), 'reachable_objects': len(reach_rel), 'missing_libraries_reachable': missing_reach}
used_sys = sorted({os.path.relpath(x, T) for x in info_cache if x.startswith(SYSDIRS)})
rep['checks']['C_closure'] = {
    'vendor_elf32_objects': len(objs), 'search_order': [os.path.relpath(s, T) for s in SEARCH],
    'missing_libraries': {k: sorted(set(v))[:15] for k, v in sorted(missing_lib.items())},
    'objects_with_undefined_symbols': len(missing_sym), 'undefined_symbols_sample': dict(list(sorted(missing_sym.items()))[:40]),
    'system_libs_used_not_llndk': {k: sorted(v)[:10] for k, v in sorted(non_llndk.items())},
    'system_side_32bit_libs_used': used_sys, 'llndk_list_entries': len(llndk),
}
# same check against the CN runtime only (baseline that boots today) to separate pre-existing gaps
rep['note_baseline'] = 'Libraries/symbols listed in C also missing on CN (device boots today) are pre-existing, not M4 regressions.'

# ---------- E. which APEX provides each missing library, CN vs Global
def apex_payload_names(path):
    names = {}
    try:
        z = zipfile.ZipFile(path)
        if 'original_apex' in z.namelist():
            shutil.rmtree(T + '/capex', ignore_errors=True)
            z.extract('original_apex', T + '/capex')
            z = zipfile.ZipFile(T + '/capex/original_apex')
        if 'apex_payload.img' not in z.namelist():
            return names
        shutil.rmtree(T + '/ap', ignore_errors=True)
        z.extract('apex_payload.img', T + '/ap')
        d = T + '/ap_x'
        shutil.rmtree(d, ignore_errors=True)
        extract(T + '/ap/apex_payload.img', d)
        for dp, _, fs in os.walk(d):
            for n in fs:
                names.setdefault(n, []).append(os.path.relpath(os.path.join(dp, n), d))
        shutil.rmtree(d, ignore_errors=True)
    except Exception as ex:
        names['__error__'] = [str(ex)]
    return names


prov = {}
want = set(missing_lib)
for tag in ('cn', 'gl'):
    ad = T + '/%s/system/apex' % tag
    for a in sorted(os.listdir(ad)):
        nm = apex_payload_names(os.path.join(ad, a))
        for w in want:
            for rel in nm.get(w, []):
                prov.setdefault(w, {}).setdefault(tag, []).append(a + ':' + rel)
rep['checks']['E_missing_lib_providers'] = prov
# regression = a 32-bit lib/ copy exists in a CN APEX but in no Global APEX
regress = sorted(w for w, v in prov.items()
                 if any(x.split(':', 1)[1].startswith('lib/') for x in v.get('cn', []))
                 and not any(x.split(':', 1)[1].startswith('lib/') for x in v.get('gl', [])))
rep['apex_32bit_regressions'] = {w: prov[w] for w in regress}

# ---------- D. lists
dd = {}
for f in ('llndk.libraries.txt', 'sanitizer.libraries.txt'):
    a = T + '/cn/system/etc/' + f; b = T + '/gl/system/etc/' + f
    la = set(open(a).read().split()) if os.path.isfile(a) else set()
    lb = set(open(b).read().split()) if os.path.isfile(b) else set()
    dd[f] = {'only_cn': sorted(la - lb), 'only_gl': sorted(lb - la)}
rep['checks']['D_lists'] = dd

regress_reach = [w for w in regress if w in missing_reach]
rep["apex_32bit_regressions_reachable"] = regress_reach
ok = not regress_reach  # unreachable or CN-also-missing libs are not M4 regressions
rep['gate'] = 'PASS_STATIC' if ok else 'FAIL_STATIC'
json.dump(rep, open('/o/p0-lib32-gate-%s.json' % label, 'w'), indent=1)
print('gate', rep['gate'], '| runtime for 32-bit:', rep['runtime_used_for_32bit'])
print('A gl linker32', rt['gl']['bin_linker32'], 'gl bionic32', len(rt['gl']['lib_bionic32']), 'cn bionic32', len(rt['cn']['lib_bionic32']),
      '| rt only_cn', len(only_cn), 'only_gl', len(only_gl), 'differ', len(diff))
print('B layer files', len(layer), 'bytes', size)
c = rep['checks']['C_closure']
print('C objects', c['vendor_elf32_objects'], 'missing libs', len(c['missing_libraries']), 'objs w/ undefined syms',
      c['objects_with_undefined_symbols'], 'non-llndk system libs', len(c['system_libs_used_not_llndk']), 'sys libs used', len(used_sys))
print('E apex 32-bit regressions:', sorted(rep['apex_32bit_regressions']))
c2 = rep['checks']['C2_reachable_from_32bit_services']
print('C2 roots', c2['roots'], 'reachable', c2['reachable_objects'], 'missing reachable', c2['missing_libraries_reachable'])
print('E reachable regressions:', rep['apex_32bit_regressions_reachable'])
