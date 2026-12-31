#!/usr/bin/env python3
"""Vietnamese localisation layer for the Xiaomi 17 CN base (Xiaomi.eu-like method):
build static runtime resource overlays (RRO) that ADD `vi` strings to CN packages.

The CN ROM (OS4.0.6.0.XPCCNXM) stays the base; no CN APK is modified or replaced.
Translations are read from the official Xiaomi 17 Global ROM (OS4.0.3.0.XPCMIXM) of
the same device and Android version, per package and per resource NAME, and only when
  * the CN package has that resource (same type) in its default configuration,
  * the CN package has no `vi` value for it,
  * the CN default value is a string (arrays: same length, all strings),
  * every format argument of the Vietnamese text exists in the CN default text.
PC TEST ARTIFACTS signed with the project's test key. Nothing is flashed.

Container hyperos4-apk:local, --network none. Mounts (all read-only except /out, /key):
  /tools /inv/globalization-apk-inventory-v1.json /cn/{system,system_ext} /c (content volume: donor-product, donor-mi_ext)
  /g/{system,system_ext,product,mi_ext} /seed (any small apk dir, to install apktool's framework) /key /out
Usage: l10n-vi-overlays.py scan | build
"""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arsc import Table, manifest_package

MODE = sys.argv[1] if len(sys.argv) > 1 else 'scan'
CN = {'donor-system': '/cn/system', 'donor-system_ext': '/cn/system_ext', 'donor-product': '/c/donor-product', 'donor-mi_ext': '/c/donor-mi_ext'}
G = ['/g/system', '/g/system_ext', '/g/product', '/g/mi_ext']
PRIORITY = 2900
# entries whose value did not survive an aapt round trip in an earlier build (text differs after compilation): left untranslated
EXCLUDE = {tuple(x) for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'l10n-vi-exclude.json')))}
FMT = re.compile(r'%(?:(\d+)\$)?[-#+ 0,(<]*\d*(?:\.\d+)?([a-zA-Z%])')


def arsc_of(path, want=('', 'vi', 'vi-rVN')):
    try:
        with zipfile.ZipFile(path) as z:
            data = z.read('resources.arsc')
            man = z.read('AndroidManifest.xml') if 'AndroidManifest.xml' in z.namelist() else b''
    except (KeyError, zipfile.BadZipFile, OSError):
        return None, False
    is_overlay = b't\0a\0r\0g\0e\0t\0P\0a\0c\0k\0a\0g\0e\0' in man or b'targetPackage' in man
    try:
        return Table(data, want), is_overlay
    except Exception as e:
        return 'ERR ' + str(e)[:120], is_overlay


def fmt_args(text):
    out = set(); seq = 0
    for m in FMT.finditer(text):
        c = m.group(2)
        if c in '%n': continue
        if m.group(1): i = int(m.group(1))
        else: seq += 1; i = seq
        out.add((i, 's' if c in 'sS' else 'd' if c in 'di' else c.lower()))
    return out


def fmt_ok(vi, cn):
    a, b = fmt_args(vi), fmt_args(cn)
    for i, c in a:
        if not any(j == i and (d == c or c == 's') for j, d in b): return False
    return True


def esc(units_text, first, last):
    out = []
    for k, ch in enumerate(units_text):
        o = ord(ch)
        if ch == '&': out.append('&amp;')
        elif ch == '<': out.append('&lt;')
        elif ch == '>': out.append('&gt;')
        elif ch == '\\': out.append('\\\\')
        elif ch == "'": out.append("\\'")
        elif ch == '"': out.append('\\"')
        elif ch == '\n': out.append('\\n')
        elif ch == '\t': out.append('\\t')
        elif ch == ' ' and ((first and k == 0) or (last and k == len(units_text) - 1) or (k and units_text[k - 1] == ' ')): out.append('\\u0020')
        elif ch in '@?' and first and k == 0: out.append('\\' + ch)
        elif o < 0x20 or 0xD800 <= o <= 0xDFFF or o in (0xFFFE, 0xFFFF): out.append('\\u%04x' % o)
        else: out.append(ch)
    return ''.join(out)


def xml_text(val):
    """(text, spans) -> XML inner text for an aapt <string>/<item>; None if it cannot be written safely."""
    text, spans = val
    u = text.encode('utf-16-le', 'surrogatepass'); units = [u[i:i + 2].decode('utf-16-le', 'surrogatepass') for i in range(0, len(u), 2)]
    n = len(units)
    if not spans:
        return fix_pairs(esc(units, True, True))
    opens = {}; closes = {}
    for si, (tag, first, last) in enumerate(spans):
        if first > last or last >= n: return None
        parts = tag.split(';'); name = parts[0]
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_:.-]*', name): return None
        attrs = ''
        for a in parts[1:]:
            if '=' not in a: return None
            k, v = a.split('=', 1)
            if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_:.-]*', k): return None
            attrs += ' %s="%s"' % (k, v.replace('&', '&amp;').replace('<', '&lt;').replace('"', '&quot;'))
        opens.setdefault(first, []).append((last, si, '<%s%s>' % (name, attrs)))
        closes.setdefault(last + 1, []).append((first, si, '</%s>' % name))
    out = []; seg = []; pos0 = 0
    def flush(endpos):
        nonlocal seg, pos0
        if seg: out.append(esc(seg, pos0 == 0, endpos == n)); seg = []
    for p in range(n + 1):
        if p in closes or p in opens:
            flush(p); pos0 = p
            for _, _, t in sorted(closes.get(p, []), key=lambda x: (-x[0], x[1])): out.append(t)
            for _, _, t in sorted(opens.get(p, []), key=lambda x: (-x[0], -x[1])): out.append(t)  # same range: later span is the outer tag (aapt order)
        if p < n:
            if not seg: pos0 = p
            seg.append(units[p])
    flush(n)
    return fix_pairs(''.join(out))


def fix_pairs(s):
    try: return s.encode('utf-16-le', 'surrogatepass').decode('utf-16-le')
    except UnicodeDecodeError: return None


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)


# ---- index -----------------------------------------------------------------
inv = json.load(open('/inv/globalization-apk-inventory-v1.json', encoding='utf-8'))
cn_apks = {}
dups = set(); name_from_arsc = set()
for r in inv['apkFiles']:
    if r['partition'] in CN:
        p = os.path.join(CN[r['partition']], r['relativePath'])
        nm = r.get('packageName')
        try:  # the overlay target must be the MANIFEST package (framework-ext-res: manifest com.miui.rom, resource table android.miui)
            mp = manifest_package(zipfile.ZipFile(p).read('AndroidManifest.xml'))
        except Exception:
            mp = None
        if mp: nm = mp
        if not nm:
            t0, ov0 = arsc_of(p, ())
            if t0 is None or isinstance(t0, str) or ov0 or not t0.pkgs: continue
            nm = t0.pkgs[0]['name']; name_from_arsc.add(nm)
        if nm in cn_apks: dups.add(nm)
        cn_apks[nm] = (r['partition'], r['relativePath'], p, r['sha256'])
print('CN packages with manifest name: %d (duplicate names skipped: %d)' % (len(cn_apks), len(dups)), flush=True)

g_index = {}; g_overlays_vi = []; g_err = 0; g_count = 0
for root in G:
    for d, _, fs in os.walk(root):
        for f in fs:
            if not f.endswith('.apk'): continue
            p = os.path.join(d, f); g_count += 1
            t, is_ovl = arsc_of(p, ('vi', 'vi-rVN'))
            if t is None: continue
            if isinstance(t, str): g_err += 1; continue
            for pk in t.pkgs:
                nvi = sum(len(v) for v in pk['res'].values())
                if is_ovl:
                    if nvi: g_overlays_vi.append({'apk': p, 'package': pk['name'], 'vi': nvi})
                    continue
                if nvi: g_index.setdefault(pk['name'], []).append((nvi, p))
print('Global APKs: %d, parse errors %d, packages with vi strings: %d, overlay APKs with vi: %d' % (g_count, g_err, len(g_index), len(g_overlays_vi)), flush=True)

if MODE == 'build':
    W = '/tmp/l10n'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
    seed = sorted(x for x in os.listdir('/seed') if x.endswith('.apk'))[0]
    rc, o = run('apktool', 'd', '-s', '-f', '-o', W + '/seed', '/seed/' + seed)
    FW = os.path.expanduser('~/.local/share/apktool/framework/1.apk')
    if not os.path.exists(FW): sys.exit('apktool framework not installed: ' + o[-400:])
    for f in os.listdir('/out'):
        if f.startswith('L10nVi_') and f.endswith('.apk'): os.remove('/out/' + f)

report = {'status': 'PC_TEST_L10N_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE' if MODE == 'build' else 'SCAN_ONLY',
          'base': 'OS4.0.6.0.XPCCNXM (unchanged)', 'translationSource': 'OS4.0.3.0.XPCMIXM (official Xiaomi 17 Global, strings only)',
          'globalOverlayApksWithVi': g_overlays_vi, 'duplicateCnPackageNamesSkipped': sorted(dups), 'packages': []}
tot = 0
for pkg in sorted(cn_apks):
    if pkg in dups: continue
    part, relp, path, sha = cn_apks[pkg]
    if '/overlay/' in '/' + relp: continue
    ct, c_ovl = arsc_of(path)
    if ct is None or isinstance(ct, str) or c_ovl: continue
    cpk = [x for x in ct.pkgs if x['name'] == pkg] or ct.pkgs[:1]
    if not cpk: continue
    cpk = cpk[0]
    cand = g_index.get(cpk['name']) or g_index.get(pkg)
    cdef = cpk['res'].get('', {})
    cvi = set(cpk['res'].get('vi', {})) | set(cpk['res'].get('vi-rVN', {}))
    row = {'package': pkg, 'nameFromResourceTable': pkg in name_from_arsc, 'cnApk': part + ':' + relp, 'cnDefault': len(cdef), 'cnVi': len(cvi), 'cnOverlayableChunks': cpk['overlayable'],
           'globalApk': None, 'globalVi': 0, 'added': 0}
    if not cand:
        if not cvi and len(cdef) >= 50: report['packages'].append(row)
        continue
    cand.sort(reverse=True); gpath = cand[0][1]
    gt, _ = arsc_of(gpath, ('vi', 'vi-rVN'))
    gpk = [x for x in gt.pkgs if x['name'] in (cpk['name'], pkg)][0]
    row['globalApk'] = gpath[3:]; row['globalVi'] = sum(len(v) for v in gpk['res'].values())
    skip = {'excludedRoundTrip': 0, 'notInCn': 0, 'cnAlreadyVi': 0, 'typeOrNonString': 0, 'format': 0, 'unwritable': 0}
    emit = {}  # cfg -> [(type, name, value, xml)]
    for cfg in ('vi', 'vi-rVN'):
        for (typ, name), val in sorted(gpk['res'].get(cfg, {}).items()):
            cv = cdef.get((typ, name))
            if cv is None: skip['notInCn'] += 1; continue
            if (typ, name) in cvi: skip['cnAlreadyVi'] += 1; continue
            if (pkg, cfg, typ, name) in EXCLUDE: skip['excludedRoundTrip'] += 1; continue
            if val[0] != cv[0] or val[0] == 'x': skip['typeOrNonString'] += 1; continue
            if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.]*', name): skip['unwritable'] += 1; continue
            if val[0] == 's':
                if not fmt_ok(val[1][0], cv[1][0]): skip['format'] += 1; continue
                x = xml_text(val[1])
                if x is None: skip['unwritable'] += 1; continue
                xml = '<string name="%s" formatted="false">%s</string>' % (name, x)
            elif val[0] == 'p':
                if any(v is None for v in val[1].values()) or any(v is None for v in cv[1].values()) or any(k.startswith('0x') for k in val[1]):
                    skip['typeOrNonString'] += 1; continue
                cn_all = ' '.join(v[0] for v in cv[1].values())
                if not all(fmt_ok(v[0], cn_all) for v in val[1].values()): skip['format'] += 1; continue
                xs = {q: xml_text(v) for q, v in val[1].items()}
                if any(v is None for v in xs.values()): skip['unwritable'] += 1; continue
                xml = '<plurals name="%s">%s</plurals>' % (name, ''.join('<item quantity="%s">%s</item>' % (q, xs[q]) for q in xs))
            else:
                if len(val[1]) != len(cv[1]) or any(v is None for v in val[1]) or any(v is None for v in cv[1]):
                    skip['typeOrNonString'] += 1; continue
                if not all(fmt_ok(v[0], c[0]) for v, c in zip(val[1], cv[1])): skip['format'] += 1; continue
                xs = [xml_text(v) for v in val[1]]
                if any(v is None for v in xs): skip['unwritable'] += 1; continue
                xml = '<string-array name="%s" formatted="false">%s</string-array>' % (name, ''.join('<item>%s</item>' % v for v in xs))
            emit.setdefault(cfg, []).append((typ, name, val, xml))
    row['skipped'] = skip; row['added'] = sum(len(v) for v in emit.values())
    if row['added'] == 0:
        if row['globalVi'] or not cvi: report['packages'].append(row)
        continue
    if MODE == 'build':
        name = 'L10nVi_' + re.sub(r'[^A-Za-z0-9]', '_', pkg)
        d = os.path.join(W, name); os.makedirs(d)
        for cfg, items in emit.items():
            vd = os.path.join(d, 'res', 'values-' + cfg); os.makedirs(vd)
            with open(os.path.join(vd, 'strings.xml'), 'w', encoding='utf-8') as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + '\n'.join(x[3] for x in items) + '\n</resources>\n')
        man = os.path.join(d, 'AndroidManifest.xml')
        open(man, 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.hyperos4munch.l10n.vi.%s" android:versionCode="1" android:versionName="1">
    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>
    <overlay android:targetPackage="%s" android:priority="%d" android:isStatic="true"/>
    <application android:hasCode="false"/>
</manifest>
''' % (re.sub(r'[^A-Za-z0-9.]', '_', pkg), pkg, PRIORITY))
        un = d + '.unsigned.apk'; al = d + '.aligned.apk'; out = '/out/%s.apk' % name
        rc, o = run('aapt', 'package', '-f', '-M', man, '-S', os.path.join(d, 'res'), '-I', FW, '-F', un)
        if rc == 0: rc, o = run('zipalign', '-f', '4', un, al)
        if rc == 0: rc, o = run('apksigner', 'sign', '--ks', '/key/testkey.p12', '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, al)
        if rc == 0: rc, o = run('apksigner', 'verify', out)
        if rc != 0:
            row['buildError'] = o[-600:]; row['added'] = 0
            if os.path.exists(out): os.remove(out)
            print('BUILD FAILED %s: %s' % (pkg, o.strip().splitlines()[-1][:200] if o.strip() else ''), flush=True)
            report['packages'].append(row); continue
        if os.path.exists(out + '.idsig'): os.remove(out + '.idsig')
        bt, _ = arsc_of(out, ('vi', 'vi-rVN'))
        bres = bt.pkgs[0]['res']; bad = []
        for cfg, items in emit.items():
            for typ, nm, val, _ in items:
                got = bres.get(cfg, {}).get((typ, nm))
                if got != val: bad.append([cfg, typ, nm, repr(val)[:300], repr(got)[:300]])
        row['roundTripMismatches'] = len(bad); row['roundTripMismatchSample'] = bad[:8]
        row['overlay'] = name + '.apk'; row['overlayPackage'] = 'com.hyperos4munch.l10n.vi.' + re.sub(r'[^A-Za-z0-9.]', '_', pkg)
        row['bytes'] = os.path.getsize(out); row['sha256'] = hashlib.sha256(open(out, 'rb').read()).hexdigest()
        shutil.rmtree(d); os.remove(un); os.remove(al)
    tot += row['added']
    report['packages'].append(row)
    print('%-52s cnVi=%-5d glVi=%-5d added=%-5d skip=%s%s' % (pkg, row['cnVi'], row['globalVi'], row['added'], skip,
          ' RT_MISMATCH=%d' % row['roundTripMismatches'] if row.get('roundTripMismatches') else ''), flush=True)
built = [r for r in report['packages'] if r.get('overlay')]
report['totals'] = {'cnPackages': len(cn_apks), 'packagesWithAddedVi': sum(1 for r in report['packages'] if r['added']), 'addedEntries': tot,
                    'overlaysBuilt': len(built), 'roundTripMismatches': sum(r.get('roundTripMismatches', 0) for r in built),
                    'buildErrors': sum(1 for r in report['packages'] if r.get('buildError')),
                    'cnPackagesWithoutViAndNoGlobalSource': sorted(r['package'] for r in report['packages'] if not r['globalApk'])}
report['priority'] = PRIORITY
json.dump(report, open('/out/report-%s.json' % MODE, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('DONE mode=%s %s' % (MODE, json.dumps({k: v for k, v in report['totals'].items() if not isinstance(v, list)})), flush=True)
