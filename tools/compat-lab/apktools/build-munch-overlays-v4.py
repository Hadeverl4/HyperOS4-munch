#!/usr/bin/env python3
"""Fourth set of munch overlays (PC TEST ARTIFACTS, test-key signed), milestone 2.2:

1. MunchDevicePluginOverlay4 -> miui.systemui.plugin: cutout_width / cutout_height 15dp.
   The collapsed island shrinks to the "cutout" size; the stock 20dp (55 px at 440 dpi) is larger than the
   munch punch hole (about 41-43 px), so the collapsed island stayed visible around the camera (owner, CP-0607).
   15dp = 41 px. First estimate, to be confirmed by eye.
2. MunchSettingsLogoOverlay4 -> com.android.settings: the OS wordmark vector drawables, changed from
   "Xiaomi HyperOS" to "Xiaomi HyperixOS" (owner request 2026-11-25). The added "i" is a translated copy of the
   wordmark's own "i" (stem + dot), the added "x" is the wordmark's capital "X" scaled to x-height; "OS" is
   shifted right and the viewport / width are widened by the same amount. Raster logos (miui_version_logo.webp)
   are NOT changed (no image tooling in the containers).
Container hyperos4-apk:local, --network none: /c (content) /cn/system /cn/system_ext /tools /key (ro) /out
"""
import hashlib, json, os, re, shutil, struct, subprocess, sys, zipfile
sys.path.insert(0, '/tools')
from arsc import Table, manifest_package

W = '/tmp/ovl4'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
SETTINGS = '/cn/system_ext/priv-app/Settings/Settings.apk'
PLUGIN_PKG = 'miui.systemui.plugin'
LOGOS = ['xiaomi_os_logo', 'xiaomi_os_logo_new', 'xiaomi_os_logo_new_lite', 'provision_os_logo_big', 'provision_os_logo_lite', 'provision_os_logo_small']
report = {'status': 'PC_TEST_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE', 'overlays': [], 'logos': []}


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True, errors='replace')
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1500:]))
    return r.stdout + r.stderr


def find_pkg(pkgname, roots):
    for root in roots:
        for dp, _, fs in os.walk(root):
            if '/overlay' in dp: continue
            for f in fs:
                if f.endswith('.apk'):
                    try:
                        if manifest_package(zipfile.ZipFile(os.path.join(dp, f)).read('AndroidManifest.xml')) == pkgname:
                            return os.path.join(dp, f)
                    except Exception:
                        continue


# ---------- vector path helpers ----------
NUM = re.compile(r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?')
ARGS = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'Z': 0}


def parse(d):
    """-> list of subpaths, each a list of (cmd, [numbers]); absolute M L H V C Z only."""
    subs = []; i = 0; cmd = None
    toks = re.findall(r'[A-Za-z]|' + NUM.pattern, d)
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            if t not in ARGS: raise ValueError('unsupported path command ' + t)
            cmd = t; i += 1
            if cmd == 'Z':
                subs[-1].append(('Z', [])); continue
        n = ARGS[cmd]
        vals = [float(x) for x in toks[i:i + n]]; i += n
        if len(vals) != n: raise ValueError('short arguments')
        if cmd == 'M':
            subs.append([('M', vals)]); cmd = 'L'
        else:
            subs[-1].append((cmd, vals))
    return subs


def bbox(sub):
    xs = []; ys = []
    for c, v in sub:
        if c in 'MLC': xs += v[0::2]; ys += v[1::2]
        elif c == 'H': xs += v
        elif c == 'V': ys += v
    return min(xs), min(ys), max(xs), max(ys)


def tr(sub, fx, fy):
    out = []
    for c, v in sub:
        if c in 'MLC': out.append((c, [fx(a) if k % 2 == 0 else fy(a) for k, a in enumerate(v)]))
        elif c == 'H': out.append((c, [fx(v[0])]))
        elif c == 'V': out.append((c, [fy(v[0])]))
        else: out.append((c, []))
    return out


def fmt(subs):
    f = lambda a: ('%.2f' % a).rstrip('0').rstrip('.')
    return ''.join(c + ' '.join(','.join(f(a) for a in v[k:k + 2]) for k in range(0, len(v), 2)) if c in 'MLC' else c + ''.join(f(a) for a in v) for s in subs for c, v in s)


def dim(v):
    m = (v >> 8) & 0xffffff
    if m & 0x800000: m -= 0x1000000
    val = m * [1.0, 1 / 128.0, 1 / 32768.0, 1 / 8388608.0][(v >> 4) & 3]
    unit = {0: 'px', 1: 'dp', 2: 'sp'}.get(v & 0xf)
    if unit is None: raise ValueError('dimension unit')
    return val, unit


def read_vector(apk, member):
    """aapt xmltree -> {'attrs': {...}, 'paths': [{'attrs': {...}}]}; refuses anything but vector/path."""
    vec = None; cur = None
    for line in run('aapt', 'dump', 'xmltree', apk, member).splitlines():
        m = re.match(r'\s*E: (\S+)', line)
        if m:
            if m.group(1) == 'vector': vec = {'attrs': {}, 'paths': []}; cur = vec
            elif m.group(1) == 'path': cur = {'attrs': {}}; vec['paths'].append(cur)
            else: raise ValueError('unsupported element ' + m.group(1))
            continue
        m = re.match(r'\s*A: android:(\w+)\(0x[0-9a-f]+\)=(.*)$', line)
        if not m: continue
        name, rest = m.groups()
        r = re.search(r'\(Raw: "(.*)"\)\s*$', rest)
        if r: cur['attrs'][name] = r.group(1); continue
        t = re.match(r'\(type 0x([0-9a-f]+)\)0x([0-9a-f]+)', rest)
        if not t: raise ValueError('attribute ' + line.strip()[:80])
        ty, v = int(t.group(1), 16), int(t.group(2), 16)
        if ty == 5: cur['attrs'][name] = dim(v)
        elif ty == 4: cur['attrs'][name] = struct.unpack('<f', struct.pack('<I', v))[0]
        elif ty in (0x1c, 0x1d, 0x1e, 0x1f): cur['attrs'][name] = '#%08x' % v
        elif ty == 0x10: cur['attrs'][name] = str(v)
        else: raise ValueError('attribute type 0x%x for %s' % (ty, name))
    return vec


def hyperix(vec):
    """Insert "ix" after "Hyper" and shift "OS". Returns the horizontal growth in viewport units."""
    allsubs = []
    for pi, p in enumerate(vec['paths']):
        p['subs'] = parse(p['attrs']['pathData'])
        allsubs += [(pi, si) for si in range(len(p['subs']))]
    if len(allsubs) != 20:
        raise ValueError('expected 20 sub-paths (X i a o m i H y p e r O S), found %d' % len(allsubs))
    S = lambda k: vec['paths'][k[0]]['subs'][k[1]]
    B = {k: bbox(S(k)) for k in allsubs}
    os_keys = sorted(allsubs, key=lambda k: B[k][0])[-3:]          # O outer, O counter, S
    rest = [k for k in allsubs if k not in os_keys]
    hyper_right = max(B[k][2] for k in rest)
    o_left = min(B[k][0] for k in os_keys)
    rects = [k for k in rest if [c for c, _ in S(k)] == ['M', 'H', 'V', 'H', 'V', 'Z']]
    if len(rects) != 2: raise ValueError('expected two i stems, found %d' % len(rects))
    stem = max(rects, key=lambda k: B[k][0]); sb = B[stem]
    dots = [k for k in rest if k != stem and B[k][3] < sb[1] and B[k][0] < sb[2] and B[k][2] > sb[0]]
    if len(dots) != 1: raise ValueError('i dot not found')
    xcap = min(rest, key=lambda k: B[k][0]); xb = B[xcap]
    if any(c == 'C' for c, _ in S(xcap)): raise ValueError('leftmost sub-path is not a straight-line X')
    sw = sb[2] - sb[0]                      # stem width, the unit for spacing
    i_dx = hyper_right + 0.42 * sw - sb[0]
    new_i = [tr(S(stem), lambda x: x + i_dx, lambda y: y), tr(S(dots[0]), lambda x: x + i_dx, lambda y: y)]
    i_right = sb[2] + i_dx
    base = xb[3]; sy = (base - sb[1]) / (base - xb[1]); sx = 0.80
    x_left = i_right + 0.30 * sw
    new_x = tr(S(xcap), lambda x: x_left + (x - xb[0]) * sx, lambda y: base - (base - y) * sy)
    x_right = x_left + (xb[2] - xb[0]) * sx
    grow = (x_right + 0.25 * sw) - hyper_right          # "OS" keeps most of its original distance to the previous letter
    grow -= 0.0
    shift = x_right + (o_left - hyper_right) * 0.75 - o_left
    for k in os_keys:
        vec['paths'][k[0]]['subs'][k[1]] = tr(S(k), lambda x: x + shift, lambda y: y)
    host = vec['paths'][stem[0]]
    host['subs'] += new_i + [new_x]
    for p in vec['paths']:
        p['attrs']['pathData'] = fmt(p['subs'])
    vw = vec['attrs']['viewportWidth']; vh = vec['attrs']['viewportHeight']
    vec['attrs']['viewportWidth'] = vw + shift
    w, wu = vec['attrs']['width']; vec['attrs']['width'] = (w * (vw + shift) / vw, wu)
    return {'shift': round(shift, 2), 'viewportWidth': [vw, round(vw + shift, 2)], 'widthDp': [round(w, 2), round(vec['attrs']['width'][0], 2)],
            'stemWidth': round(sw, 2), 'xScale': [sx, round(sy, 3)]}


def write_vector(vec, path):
    a = vec['attrs']; f = lambda x: ('%.3f' % x).rstrip('0').rstrip('.')
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="%s%s" android:height="%s%s" android:viewportWidth="%s" android:viewportHeight="%s">' % (
               f(a['width'][0]), a['width'][1], f(a['height'][0]), a['height'][1], f(a['viewportWidth']), f(a['viewportHeight']))]
    extra = set(a) - {'width', 'height', 'viewportWidth', 'viewportHeight'}
    if extra: raise ValueError('unhandled vector attributes %s' % sorted(extra))
    for p in vec['paths']:
        at = []
        for k, v in p['attrs'].items():
            if k not in ('fillColor', 'pathData', 'fillAlpha', 'fillType', 'strokeColor', 'strokeWidth'): raise ValueError('unhandled path attribute ' + k)
            at.append('android:%s="%s"' % (k, f(v) if isinstance(v, float) else v))
        out.append('    <path %s/>' % ' '.join(at))
    out.append('</vector>')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write('\n'.join(out) + '\n')


def build(name, suffix, target, prio, resdir, want_names):
    pkg = 'com.hyperos4munch.overlay.' + suffix
    man = os.path.join(W, name, 'AndroidManifest.xml')
    open(man, 'w').write('<?xml version="1.0" encoding="utf-8"?>\n'
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="%s" android:versionCode="1" android:versionName="1">\n'
        '    <uses-sdk android:minSdkVersion="30" android:targetSdkVersion="34"/>\n'
        '    <overlay android:targetPackage="%s" android:priority="%d" android:isStatic="true"/>\n'
        '    <application android:hasCode="false"/>\n</manifest>\n' % (pkg, target, prio))
    fw = os.path.expanduser('~/.local/share/apktool/framework/1.apk')
    if not os.path.exists(fw):
        run('apktool', 'd', '-s', '-f', '-o', os.path.join(W, 'fwinit'), '/c/stock-product/overlay/AospFrameworkResOverlay.apk')
    unsigned = os.path.join(W, name + '.unsigned.apk'); aligned = os.path.join(W, name + '.aligned.apk')
    run('aapt', 'package', '-f', '-M', man, '-S', resdir, '-I', fw, '-F', unsigned)
    run('zipalign', '-f', '4', unsigned, aligned)
    out = '/out/%s.apk' % name
    run('apksigner', 'sign', '--ks', '/key/testkey.p12', '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', out, aligned)
    if os.path.exists(out + '.idsig'): os.remove(out + '.idsig')
    run('apksigner', 'verify', out)
    got = sorted(set(re.findall(r'spec resource 0x[0-9a-f]+ [^:]+:([a-z]+/[A-Za-z0-9_]+):', run('aapt', 'dump', 'resources', out))))
    if got != sorted(want_names): sys.exit('%s: built names %s != wanted %s' % (name, got, sorted(want_names)))
    report['overlays'].append({'file': name + '.apk', 'package': pkg, 'target': target, 'priority': prio, 'isStatic': True, 'names': got,
                               'sha256': hashlib.sha256(open(out, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(out)})
    print('%s -> %s: %d resources' % (name, target, len(got)))


# ---------- 1. plugin cut-out ----------
papk = find_pkg(PLUGIN_PKG, ['/c/donor-product/app', '/c/donor-product/priv-app'])
if not papk: sys.exit('plugin package not found')
names = Table(zipfile.ZipFile(papk).read('resources.arsc'), (), all_names=True).pkgs[0]['names']
vals = [('dimen', 'cutout_width', '15dp'), ('dimen', 'cutout_height', '15dp')]
for t, n, _ in vals:
    if (t, n) not in names: sys.exit('not in plugin: %s/%s' % (t, n))
for vd in ('values', 'values-440dpi'):
    d = os.path.join(W, 'MunchDevicePluginOverlay4', 'res', vd); os.makedirs(d)
    open(os.path.join(d, 'munch.xml'), 'w').write('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n' + ''.join('    <%s name="%s">%s</%s>\n' % (t, n, v, t) for t, n, v in vals) + '</resources>\n')
build('MunchDevicePluginOverlay4', 'plugin4', PLUGIN_PKG, 3003, os.path.join(W, 'MunchDevicePluginOverlay4', 'res'), ['dimen/cutout_width', 'dimen/cutout_height'])

# ---------- 2. Settings wordmark ----------
members = [m for m in zipfile.ZipFile(SETTINGS).namelist() if re.fullmatch(r'res/drawable[^/]*/(%s)\.xml' % '|'.join(LOGOS), m)]
res = os.path.join(W, 'MunchSettingsLogoOverlay4', 'res'); done = set()
for m in sorted(members):
    folder, fn = m.split('/')[1:]
    folder = re.sub(r'-v\d+$', '', folder)           # aapt re-adds the version qualifier
    e = {'member': m}
    try:
        vec = read_vector(SETTINGS, m)
        e.update(hyperix(vec))
        write_vector(vec, os.path.join(res, folder, fn))
        done.add('drawable/' + fn[:-4]); e['result'] = 'CHANGED'
    except ValueError as ex:
        e['result'] = 'SKIPPED: %s' % ex
    report['logos'].append(e); print(m, '->', e['result'], e.get('viewportWidth', ''))
if not done: sys.exit('no wordmark could be changed')
build('MunchSettingsLogoOverlay4', 'settingslogo4', 'com.android.settings', 3003, res, sorted(done))
shutil.copytree(res, '/out/settings-logo-res', dirs_exist_ok=True)
json.dump(report, open('/out/report.json', 'w'), indent=1)
print('OK overlays v4')
