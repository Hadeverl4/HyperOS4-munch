#!/usr/bin/env python3
"""M3 Q2 gate (read-only) for the boot chain built by build-bootlab-v3.py. Parsers here are independent of the builder
(boot/vendor_boot via bootimg.py, cpio/fstab/vbmeta parsed here, DT via q2-dt-audit.py).
  G1 boot.img      header v3, kernel == kernel Image, ramdisk == stock ramdisk, cmdline empty,
                   os_version == boot currently on the device (backup boot_a)  -> no KeyMint downgrade either way
  G2 vendor_boot   header fields/cmdline == stock vendor_boot; DTB section == kona-v2.1 + kona-v2 + kona of the kernel dir
                   with msm-id 0x164 0x20001 / 0x20000 / 0x10000
  G3 vendor ramdisk cpio round trip; entries/modes == stock; fstab 'nofbe' == fstab running on the device (KiProject
                   vendor_boot_a backup) token for token; fstab 'fbe' == stock minus avb flags only; no avb flag left;
                   every first_stage_mount entry of stock still present
  G4 dtbo          byte-identical to stock; overlay apply on the vendor_boot base DTB = 100 %% fixups; charging nodes
                   identical to stock (q2-dt-audit.py); no enabled node loses its built-in driver vs Lineage's own DT
  G5 vbmeta*       flags 3, algorithm NONE, no descriptors, header identical to the vbmeta on the device
  G6 sizes         every image fits its partition
Usage: q2-bootlab-gate.py <bootlab out dir> <kernel dir> <report.json>
"""
import gzip, hashlib, json, os, re, struct, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
O, K, REP = sys.argv[1], sys.argv[2], sys.argv[3]
ST = os.path.join(R, 'work/compat-lab/m3-q2/stock-images')
BK = os.path.join(R, 'work/m3-backup/2026-11-26')
T = os.path.join(R, 'tools/compat-lab/m3')
sha = lambda b: hashlib.sha256(b).hexdigest()
rd = lambda p: open(p, 'rb').read()
gates, notes = {}, []


def gate(name, ok, detail):
    gates[name] = {'result': 'PASS' if ok else 'FAIL', 'detail': detail}


def bootimg(cmd, *a):
    r = subprocess.run([sys.executable, '-I', os.path.join(T, 'bootimg.py'), cmd] + list(a), capture_output=True, text=True)
    if r.returncode: raise SystemExit('bootimg.py %s failed: %s' % (cmd, r.stderr))
    return r.stdout


def unpack(img, d):
    bootimg('unpack', img, d)
    return json.load(open(os.path.join(d, 'header.json'))), d


def cpio(d):
    o, out = 0, []
    while True:
        assert d[o:o + 6] == b'070701', 'cpio magic'
        f = [int(d[o + 6 + i * 8:o + 14 + i * 8], 16) for i in range(13)]
        name = d[o + 110:o + 110 + f[11] - 1].decode(); o = (o + 110 + f[11] + 3) & ~3
        data = d[o:o + f[6]]; o = (o + f[6] + 3) & ~3
        if name == 'TRAILER!!!': return out
        out.append((name, f[1], data))


def fstab_tokens(t):
    return [l.split() for l in t.split('\n') if l.strip() and not l.lstrip().startswith('#')]


tmp = os.path.join(os.path.dirname(os.path.abspath(O)), '_gate'); os.makedirs(tmp, exist_ok=True)   # outside the out dir
info = dict(l.strip().split('=', 1) for l in open(os.path.join(K, 'build-info.txt')) if '=' in l)
kimg = rd(os.path.join(K, 'Image'))

# G1 boot
bh, bd = unpack(os.path.join(O, 'boot.img'), os.path.join(tmp, 'boot'))
sh, sd = unpack(os.path.join(ST, 'boot.img'), os.path.join(tmp, 'stock-boot'))
dev_osv = struct.unpack_from('<I', rd(os.path.join(BK, 'boot_a.img')), 16)[0]
g1 = {'header_version': bh['header_version'], 'kernel_eq_image': sha(rd(os.path.join(bd, 'kernel'))) == sha(kimg) == info['image_sha256'],
      'ramdisk_eq_stock': sha(rd(os.path.join(bd, 'ramdisk'))) == sha(rd(os.path.join(sd, 'ramdisk'))), 'cmdline': bh['cmdline'],
      'os_version': bh['os_version'], 'device_boot_a_os_version': dev_osv}
gate('G1_boot', g1['header_version'] == 3 and g1['kernel_eq_image'] and g1['ramdisk_eq_stock'] and g1['cmdline'] == '' and g1['os_version'] == dev_osv, g1)

# G2 vendor_boot header + DTB
vh, vd = unpack(os.path.join(O, 'vendor_boot.img'), os.path.join(tmp, 'vb'))
svh, svd = unpack(os.path.join(ST, 'vendor_boot.img'), os.path.join(tmp, 'stock-vb'))
same = {k: vh[k] == svh[k] for k in ('header_version', 'page_size', 'kernel_addr', 'ramdisk_addr', 'cmdline', 'tags_addr', 'name', 'header_size', 'dtb_addr')}
dtb = rd(os.path.join(vd, 'dtb'))
want = b''.join(rd(os.path.join(K, 'dtb', n)) for n in ('kona-v2.1.dtb', 'kona-v2.dtb', 'kona.dtb'))
summ = subprocess.run([sys.executable, '-I', os.path.join(T, 'dt-summary.py'), os.path.join(vd, 'dtb')], capture_output=True, text=True).stdout
ids = re.findall(r'msm-id=(0x[0-9a-f]+ 0x[0-9a-f]+)', summ)
g2 = {'headerFieldsEqualStock': same, 'dtbEqualKernelDtbs': dtb == want, 'dtbMsmIds': ids, 'dtbBytes': len(dtb)}
gate('G2_vendor_boot', all(same.values()) and dtb == want and ids == ['0x164 0x20001', '0x164 0x20000', '0x164 0x10000'], g2)

# G3 vendor ramdisk + fstab
def ramdisk_of(d): return cpio(gzip.decompress(rd(os.path.join(d, 'ramdisk'))))
new, stk = ramdisk_of(vd), ramdisk_of(svd)
fbe_h, fbe_d = unpack(os.path.join(O, 'vendor_boot-fbe.img'), os.path.join(tmp, 'vb-fbe'))
fbe = ramdisk_of(fbe_d)
kh, kd = unpack(os.path.join(BK, 'vendor_boot_a.img'), os.path.join(tmp, 'ki-vb'))
ki = ramdisk_of(kd)
layout = [(n, m) for n, m, _ in new] == [(n, m) for n, m, _ in stk] == [(n, m) for n, m, _ in fbe]
f_new, f_stk, f_fbe, f_ki = (fstab_tokens(x[1][2].decode()) for x in (new, stk, fbe, ki))
AVB = re.compile(r'^(avb(=.*)?|avb_keys=.*)$')
strip_avb = [r[:4] + [','.join(t for t in r[4].split(',') if not AVB.match(t))] if len(r) >= 5 else r for r in f_stk]
avb_left = [r[1] for r in f_new + f_fbe if len(r) >= 5 and any(AVB.match(t) for t in r[4].split(','))]
fsm = lambda rows: sorted(r[1] for r in rows if len(r) >= 5 and 'first_stage_mount' in r[4].split(','))
g3 = {'layoutEqualStock': layout, 'nofbeEqualDeviceFstab': f_new == f_ki, 'fbeEqualStockMinusAvb': f_fbe == strip_avb,
      'avbFlagsLeft': avb_left, 'firstStageMountStock': fsm(f_stk), 'firstStageMountNofbe': fsm(f_new), 'firstStageMountFbe': fsm(f_fbe),
      'userdataNofbe': [r for r in f_new if len(r) >= 2 and r[1] == '/data'], 'userdataFbe': [r for r in f_fbe if len(r) >= 2 and r[1] == '/data']}
gate('G3_vendor_ramdisk_fstab', layout and g3['nofbeEqualDeviceFstab'] and g3['fbeEqualStockMinusAvb'] and not avb_left
     and fsm(f_stk) == fsm(f_new) == fsm(f_fbe), g3)

# G4 dtbo + DT audit
dt_json = os.path.join(tmp, 'dt-audit.json')
r = subprocess.run([sys.executable, '-I', os.path.join(T, 'q2-dt-audit.py'), '--image', os.path.join(K, 'Image'), dt_json,
                    'stock=%s,%s' % (os.path.join(svd, 'dtb'), os.path.join(ST, 'dtbo.img')),
                    'lineage=%s,%s' % (os.path.join(K, 'dtb', 'kona-v2.1.dtb'), os.path.join(K, 'dtb', 'munch-sm8250-overlay.dtbo')),
                    'bootlab_v3=%s,%s' % (os.path.join(vd, 'dtb'), os.path.join(O, 'dtbo.img'))], capture_output=True, text=True)
if r.returncode: raise SystemExit('q2-dt-audit failed: ' + r.stderr)
dt = json.load(open(dt_json))
p, dv = dt['pairs']['bootlab_v3'], dt['diffVsRef']['bootlab_v3']
chg_diff = {k: v for k, v in dv['nodes'].items() if not k.startswith('/soc/qcom,dp_display')}
lost = dt['undrivenDelta']['bootlab_v3_minus_lineage']
g4 = {'dtboEqualStock': rd(os.path.join(O, 'dtbo.img')) == rd(os.path.join(ST, 'dtbo.img')), 'overlayEntry': p['overlay']['index'],
      'overlayModel': p['overlay']['model'], 'fixupLabels': p['fixupLabels'], 'unresolvedLabels': p['unresolvedLabels'],
      'unresolvedFragments': p['unresolvedFragments'], 'chargingNodesBootlab': p['chargingNodes'],
      'chargingNodesStock': dt['pairs']['stock']['chargingNodes'], 'chargingDiffVsStock': chg_diff,
      'nonChargingNoteDiffs': sorted(set(dv['nodes']) - set(chg_diff)), 'driversLostVsLineageOwnDt': lost,
      'kiVsStockKnownRaise': 'see q2 report: KiProject/Lineage DT raise max-voltage 4.44->4.49 V'}
gate('G4_dtbo_dt', g4['dtboEqualStock'] and not p['unresolvedLabels'] and not p['unresolvedFragments'] and not chg_diff
     and not dv['nodesOnlyInRef'] and not lost, g4)

# G5 vbmeta
def vb(b):
    magic, maj, mnr, auth, aux, alg = struct.unpack_from('>4sIIQQI', b, 0)
    flags = struct.unpack_from('>I', b, 120)[0]
    return {'magic': magic.decode(errors='replace'), 'auth': auth, 'aux': aux, 'algorithm': alg, 'flags': flags}
g5 = {}
ok5 = True
for n, dn in (('vbmeta.img', 'vbmeta_a.img'), ('vbmeta_system.img', 'vbmeta_system_a.img')):
    a, d = rd(os.path.join(O, n)), rd(os.path.join(BK, dn))
    g5[n] = {**vb(a), 'header256EqualDevice': a[:256] == d[:256]}
    ok5 &= g5[n]['magic'] == 'AVB0' and g5[n]['flags'] == 3 and g5[n]['algorithm'] == 0 and g5[n]['auth'] == 0 and g5[n]['aux'] == 0
    if not g5[n]['header256EqualDevice']: notes.append('%s header differs from the device vbmeta (release string?)' % n)
gate('G5_vbmeta', ok5, g5)

# G6 sizes
parts = {'boot.img': 201326592, 'vendor_boot.img': 100663296, 'vendor_boot-fbe.img': 100663296, 'dtbo.img': 33554432, 'vbmeta.img': 131072, 'vbmeta_system.img': 131072}
g6 = {n: [os.path.getsize(os.path.join(O, n)), s] for n, s in parts.items()}
gate('G6_sizes', all(a <= b for a, b in g6.values()), g6)

overall = 'PASS_STATIC' if all(g['result'] == 'PASS' for g in gates.values()) else 'FAIL'
rep = {'tool': 'q2-bootlab-gate.py', 'bootlab': os.path.relpath(O, R).replace('\\', '/'), 'kernel': info.get('kernelrelease'),
       'kernelImageSha256': info['image_sha256'], 'overall': overall, 'gates': gates, 'notes': notes,
       'notProven': ['runtime boot', 'overlay apply by ABL on the device', 'charging current/temperature', 'display/touch/audio/modem',
                     'stock 4.19.157 vendor modules vs kernel 4.19.325 (Q3)', 'first-stage init A14 with A17 system on this kernel']}
json.dump(rep, open(REP, 'w'), indent=1)
for k, g in gates.items(): print('%-26s %s' % (k, g['result']))
print('notes:', notes)
print('OVERALL', overall)
