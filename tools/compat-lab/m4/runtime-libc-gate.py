#!/usr/bin/env python3
"""M4 P1 gate: is the CN com.android.runtime APEX a safe drop-in for the Global one?
P0 found the only 64-bit difference is lib64/bionic/libc.so; this compares its exported dynamic symbols
(name@version, type) and its NEEDED list, plus apex_manifest.pb bytes. Read-only.
Container hyperos4-elf-lab:local --network none: /cn, /gl (partition dirs, ro), /o (out). Usage: runtime-libc-gate.py <label>
"""
import json, os, re, shutil, subprocess, sys, zipfile

label = sys.argv[1]
T = '/tmp/rg'
shutil.rmtree(T, ignore_errors=True); os.makedirs(T)


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode:
        sys.exit('FAILED %s: %s' % (' '.join(a), (r.stdout + r.stderr)[-600:]))
    return r.stdout


def payload(tag):
    run('fsck.erofs', '--extract=%s/%s_sys' % (T, tag), '/%s/system.img' % tag)
    z = zipfile.ZipFile('%s/%s_sys/system/apex/com.android.runtime.apex' % (T, tag))
    z.extract('apex_payload.img', '%s/%s_z' % (T, tag))
    man = z.read('apex_manifest.pb')
    img = '%s/%s_z/apex_payload.img' % (T, tag); d = '%s/%s_rt' % (T, tag)
    with open(img, 'rb') as f:
        f.seek(1024); erofs = f.read(4) == b'\xe2\xe1\xf5\xe0'
    os.makedirs(d)
    if erofs:
        run('fsck.erofs', '--extract=' + d, img)
    else:
        run('debugfs', '-R', 'rdump / ' + d, img)
    shutil.rmtree('%s/%s_sys' % (T, tag))
    return d, man


SYM = re.compile(r'^\s*\d+:\s+[0-9a-fA-F]+\s+\S+\s+(.*?)\s(GLOBAL|WEAK|UNIQUE)\s+\S+\s+(\S+)\s+(\S+)\s*$')


def exports(p):
    out = set()
    for line in run('readelf', '--dyn-syms', '-W', p).splitlines():
        m = SYM.match(line)
        if m and m.group(3) != 'UND':
            out.add((m.group(4), m.group(1).strip()))
    return out


def needed(p):
    return re.findall(r'\(NEEDED\)\s+Shared library: \[([^\]]+)\]', run('readelf', '-dW', p))


dc, mc = payload('cn'); dg, mg = payload('gl')
a, b = exports(dc + '/lib64/bionic/libc.so'), exports(dg + '/lib64/bionic/libc.so')
rep = {'label': label,
       'libc64_exports_cn': len(a), 'libc64_exports_gl': len(b),
       'only_in_cn': sorted('%s %s' % x for x in a - b)[:100], 'only_in_gl': sorted('%s %s' % x for x in b - a)[:100],
       'needed_cn': needed(dc + '/lib64/bionic/libc.so'), 'needed_gl': needed(dg + '/lib64/bionic/libc.so'),
       'apex_manifest_equal': mc == mg, 'apex_manifest_cn_hex': mc.hex(), 'apex_manifest_gl_hex': mg.hex(),
       'build_id_note': [l.strip() for l in run('readelf', '-n', dc + '/lib64/bionic/libc.so').splitlines() if 'Build ID' in l]
       + [l.strip() for l in run('readelf', '-n', dg + '/lib64/bionic/libc.so').splitlines() if 'Build ID' in l]}
# Global exports something CN lacks -> Global system binaries may need it -> CN runtime NOT a safe drop-in
rep['gate'] = 'PASS' if not (b - a) and rep['needed_cn'] == rep['needed_gl'] else 'FAIL'
json.dump(rep, open('/o/runtime-libc-gate-%s.json' % label, 'w'), indent=1)
print(json.dumps({k: rep[k] for k in ('gate', 'libc64_exports_cn', 'libc64_exports_gl', 'only_in_cn', 'only_in_gl',
                                      'apex_manifest_equal', 'build_id_note')}, indent=1))
