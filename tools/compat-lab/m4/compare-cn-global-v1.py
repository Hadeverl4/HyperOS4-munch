#!/usr/bin/env python3
"""M4 (Global rebase) read-only comparison of the CN donor and the Global donor upper partitions.

Container hyperos4-imgbuild:local, --network none:
  /cn  = work/pudding/partitions         (ro, CN OS4.0.6.0.XPCCNXM)
  /gl  = work/pudding-global/partitions  (ro, Global OS4.0.3.0.XPCMIXM)
  /o   = output dir (logs/compat-lab/m4)
Usage: compare-cn-global-v1.py [label] [global_build]  (default label v1 / OS4.0.3.0.XPCMIXM)
Images are only read (fsck.erofs --extract into container /tmp, one partition at a time).
"""
import hashlib, json, os, re, shutil, subprocess, sys

PARTS = ['system', 'system_ext', 'product', 'mi_ext']
PROPS = {'system': 'system/build.prop', 'system_ext': 'etc/build.prop',
         'product': 'etc/build.prop', 'mi_ext': 'etc/build.prop'}
# files the munch layer touches or depends on (path inside the partition image)
KEY = {
    'system': ['system/etc/vintf/compatibility_matrix.device.xml', 'system/etc/vintf/manifest.xml',
               'system/etc/selinux/plat_sepolicy.cil', 'system/etc/selinux/plat_sepolicy_vers.txt',
               'system/etc/selinux/plat_file_contexts', 'system/etc/selinux/plat_property_contexts',
               'system/framework/framework.jar', 'system/framework/services.jar',
               'system/framework/miui-framework.jar', 'system/framework/framework-res.apk',
               'system/bin/init', 'system/lib64/libc++.so'],
    'system_ext': ['etc/vintf/manifest.xml', 'etc/selinux/system_ext_sepolicy.cil',
                   'priv-app/Settings/Settings.apk', 'priv-app/MiuiSystemUI/MiuiSystemUI.apk',
                   'priv-app/Provision/Provision.apk', 'framework/framework-ext-res/framework-ext-res.apk',
                   'lib64/libmiui_runtime.so'],
    'product': ['overlay/MiuiFrameworkResOverlay.apk', 'priv-app/MiuiCamera/MiuiCamera.apk',
                'etc/selinux/product_sepolicy.cil', 'etc/device_features/pudding.xml'],
    'mi_ext': [],
}
SETTINGS_PAT = bytes.fromhex('14016201 0e01'.replace(' ', ''))  # const v1, 0x010e0162 (GAMMA_SPACE_MAX source)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def extract(img, dst):
    shutil.rmtree(dst, ignore_errors=True)
    r = subprocess.run(['fsck.erofs', '--extract=' + dst, img], capture_output=True, text=True)
    if r.returncode:
        sys.exit('extract failed %s: %s' % (img, (r.stdout + r.stderr)[-800:]))


def walk(root):
    out = {}
    for d, dirs, files in os.walk(root):
        for n in files:
            p = os.path.join(d, n)
            rel = os.path.relpath(p, root)
            if os.path.islink(p):
                out[rel] = 'link:' + os.readlink(p)
            else:
                out[rel] = sha(p)
    return out


def props(path):
    r = {}
    if os.path.isfile(path):
        for line in open(path, errors='replace'):
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                r[k] = v
    return r


def apkdirs(files):
    s = set()
    for rel in files:
        parts = rel.split('/')
        for i, c in enumerate(parts[:-1]):
            if c in ('app', 'priv-app', 'data-app') and i + 1 < len(parts) - 1:
                s.add('/'.join(parts[:i + 2]))
                break
    return s


def settings_scan(root):
    import zipfile
    p = os.path.join(root, 'priv-app/Settings/Settings.apk')
    res = {}
    if os.path.isfile(p):
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if re.fullmatch(r'classes\d*\.dex', n):
                    c = z.read(n).count(SETTINGS_PAT)
                    if c:
                        res[n] = c
    return res


LABEL = sys.argv[1] if len(sys.argv) > 1 else 'v1'
GLB = sys.argv[2] if len(sys.argv) > 2 else 'OS4.0.3.0.XPCMIXM'
report = {'cn': 'OS4.0.6.0.XPCCNXM', 'global': GLB, 'partitions': {}}
for part in PARTS:
    cn_root, gl_root = '/tmp/cn_' + part, '/tmp/gl_' + part
    extract('/cn/%s.img' % part, cn_root)
    extract('/gl/%s.img' % part, gl_root)
    a, b = walk(cn_root), walk(gl_root)
    only_cn = sorted(set(a) - set(b))
    only_gl = sorted(set(b) - set(a))
    differ = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    pa, pb = props(os.path.join(cn_root, PROPS[part])), props(os.path.join(gl_root, PROPS[part]))
    pdiff = {k: [pa.get(k), pb.get(k)] for k in sorted(set(pa) | set(pb)) if pa.get(k) != pb.get(k)}
    keyst = {}
    for k in KEY[part]:
        keyst[k] = ('missing_cn' if k not in a else 'missing_gl' if k not in b
                    else 'same' if a[k] == b[k] else 'differ')
    da, db = apkdirs(a), apkdirs(b)
    entry = {
        'files_cn': len(a), 'files_gl': len(b), 'same': len(set(a) & set(b)) - len(differ),
        'differ': len(differ), 'only_cn': len(only_cn), 'only_gl': len(only_gl),
        'apk_dirs_only_cn': sorted(da - db), 'apk_dirs_only_gl': sorted(db - da),
        'key_files': keyst, 'prop_diff': pdiff,
        'differ_list': differ, 'only_cn_list': only_cn, 'only_gl_list': only_gl,
    }
    if part == 'system':
        sel = 'system/etc/selinux/mapping'
        entry['mapping_cn'] = sorted(os.listdir(os.path.join(cn_root, sel))) if os.path.isdir(os.path.join(cn_root, sel)) else []
        entry['mapping_gl'] = sorted(os.listdir(os.path.join(gl_root, sel))) if os.path.isdir(os.path.join(gl_root, sel)) else []
        entry['apex_cn'] = sorted(os.listdir(os.path.join(cn_root, 'system/apex')))
        entry['apex_gl'] = sorted(os.listdir(os.path.join(gl_root, 'system/apex')))
        for tag, root in (('cn', cn_root), ('gl', gl_root)):
            f = os.path.join(root, 'system/etc/selinux/plat_sepolicy_vers.txt')
            entry['sepolicy_vers_' + tag] = open(f).read().strip() if os.path.isfile(f) else None
    if part == 'system_ext':
        entry['apex_cn'] = sorted(os.listdir(os.path.join(cn_root, 'apex'))) if os.path.isdir(os.path.join(cn_root, 'apex')) else []
        entry['apex_gl'] = sorted(os.listdir(os.path.join(gl_root, 'apex'))) if os.path.isdir(os.path.join(gl_root, 'apex')) else []
        entry['settings_gamma_pattern_cn'] = settings_scan(cn_root)
        entry['settings_gamma_pattern_gl'] = settings_scan(gl_root)
    report['partitions'][part] = entry
    shutil.rmtree(cn_root, ignore_errors=True)
    shutil.rmtree(gl_root, ignore_errors=True)
    print(part, {k: entry[k] for k in ('files_cn', 'files_gl', 'same', 'differ', 'only_cn', 'only_gl')}, flush=True)

OUT = '/o/cn-vs-global-v1.json' if LABEL == 'v1' else '/o/cn-vs-global-%s.json' % LABEL
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1, ensure_ascii=False)
print('written', OUT)
