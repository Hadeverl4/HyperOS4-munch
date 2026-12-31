#!/usr/bin/env python3
"""SELinux 30.0 mapping overlay V4 — NOT FLASHABLE, PC-side files only.

system/etc/selinux/mapping/30.0.cil = patchset-v2 (KiProject) mapping + one
appended (typeattributeset B_30_0 (members)) statement per platform type that
the donor's OFFICIAL mapping/34.0.cil lists as split off / renamed from B but
the KiProject 30.0 mapping does not put into B_30_0. The other four mapping
files are unmodified copies from patchset-v2. Deterministic; --verify
re-derives and compares SHA256. Compilation is tested separately with
tools/compat-lab/secilc-a17/init-compile.sh.
"""
import hashlib, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DEST = os.path.join(ROOT, 'work', 'compat-lab', 'patchset-v4-selinux')
V2 = 'work/compat-lab/patchset-v2'
DONOR34 = 'work/compat-lab/donor-system-full/system/etc/selinux/mapping/34.0.cil'
COPIES = ['system/etc/selinux/mapping/30.0.compat.cil', 'system_ext/etc/selinux/mapping/30.0.cil',
          'system_ext/etc/selinux/mapping/30.0.compat.cil', 'product/etc/selinux/mapping/30.0.cil']
TARGET = 'system/etc/selinux/mapping/30.0.cil'
sha = lambda b: hashlib.sha256(b).hexdigest()
rd = lambda p: open(os.path.join(ROOT, p), 'rb').read()


def need(c, m):
    if not c:
        sys.exit('PATCHSET V4 SELINUX: ' + m)


def sets(txt, suffix):
    d = {}
    for m in re.finditer(r'\(typeattributeset\s+(\S+)\s+\(([^()]*)\)\)', txt):
        if m.group(1).endswith(suffix):
            d.setdefault(m.group(1)[:-len(suffix)], set()).update(m.group(2).split())
    return d


def plan():
    v2 = json.load(open(os.path.join(ROOT, V2, 'manifest.json'), encoding='utf-8'))
    pinned = {f['path']: f['sha256'] for f in v2['files']}
    base = rd(V2 + '/' + TARGET)
    need(sha(base) == pinned[TARGET], 'patchset-v2 system mapping changed')
    ref = sets(rd(DONOR34).decode('utf-8'), '_34_0')
    cand = sets(base.decode('utf-8'), '_30_0')
    add = {}
    for b in sorted(ref):
        if b in cand:
            miss = sorted(t for t in ref[b] if t != b and t not in cand[b])
            if miss:
                add[b] = miss
    need(add, 'nothing to add; unexpected')
    need(b'\r' not in base and base.endswith(b'\n'), 'unexpected line endings in base mapping')
    extra = ';; munch port: types the donor official 34.0 mapping lists as split from these Android 14 types\n' + \
        ''.join('(typeattributeset %s_30_0 (%s))\n' % (b, ' '.join(ts)) for b, ts in add.items())
    files = [(TARGET, base + extra.encode('utf-8'), 'DERIVED: patchset-v2 mapping + %d typeattributeset statements' % len(add))]
    for c in COPIES:
        data = rd(V2 + '/' + c)
        need(sha(data) == pinned[c], 'patchset-v2 file changed: ' + c)
        files.append((c, data, 'UNMODIFIED_COPY of patchset-v2'))
    return files, add, sha(rd(DONOR34))


def main():
    files, add, h34 = plan()
    if '--verify' in sys.argv:
        mf = json.load(open(os.path.join(DEST, 'manifest.json'), encoding='utf-8'))
        need(mf['status'] == 'BLOCKED_DO_NOT_INTEGRATE_OR_FLASH' and len(mf['files']) == len(files), 'manifest status/count')
        for p, data, _ in files:
            row = next(x for x in mf['files'] if x['path'] == p)
            need(row['sha256'] == sha(data) == sha(open(os.path.join(DEST, p), 'rb').read()), 'mismatch: ' + p)
        print('PASS: patchset-v4-selinux %d files re-derived and SHA256 matched; NOT FLASHABLE' % len(files))
        return
    need(not os.path.exists(DEST), 'refuse to overwrite ' + DEST)
    rows = []
    for p, data, kind in files:
        o = os.path.join(DEST, p)
        os.makedirs(os.path.dirname(o), exist_ok=True)
        open(o, 'xb').write(data)
        rows.append({'path': p, 'kind': kind, 'bytes': len(data), 'sha256': sha(data)})
    json.dump({'name': 'HyperOS4 munch SELinux 30.0 mapping overlay V4 — NOT FLASHABLE',
               'status': 'BLOCKED_DO_NOT_INTEGRATE_OR_FLASH', 'doNotDeploy': True,
               'basedOn': V2 + ' (KiProject-modified mappings)',
               'donorOfficial34MappingSha256': h34,
               'addedSplitTypes': add, 'files': rows,
               'notVerified': ['runtime denials on device', 'AOSP treble_sepolicy_tests / CTS neverallow', 'system_ext/product mapping completeness for donor types']},
              open(os.path.join(DEST, 'manifest.json'), 'x', encoding='utf-8'), indent=1)
    print('CREATED NOT_FLASHABLE patchset-v4-selinux; added:', add)


main()
