#!/usr/bin/env python3
"""Milestone 3 / P2: assemble a PC-lab boot set for munch from a kernel build dir (default kernel v4; env M3_KERNEL_DIR / M3_BOOTLAB_OUT override) (NOT flashed by this script).
  boot.img        = header/ramdisk/cmdline of the device's current boot_a (KiProject boot with TWRP ramdisk) + kernel v4 Image
  vendor_boot.img = header/vendor ramdisk of the device's vendor_boot_a + kona.dtb + kona-v2.dtb + kona-v2.1.dtb of kernel v4
  dtbo.img        = DT table (0xd7b7ab1e, v0, page 4096) with one entry: munch-sm8250-overlay.dtbo of kernel v4 (board-id 0x32)
Inputs: work/m3-backup/2026-11-26/{boot_a,vendor_boot_a}.img, work/compat-lab/kernel-build-v4/{Image,dtb/*}
Output: work/compat-lab/m3-bootlab-v1/out/ + report.json
"""
import hashlib, json, os, struct, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
B = os.path.join(R, 'work/m3-backup/2026-11-26'); K = os.path.join(R, os.environ.get('M3_KERNEL_DIR', 'work/compat-lab/kernel-build-v4'))
O = os.path.join(R, os.environ.get('M3_BOOTLAB_OUT', 'work/compat-lab/m3-bootlab-v1/out')); os.makedirs(O, exist_ok=True)
T = os.path.join(R, 'tools/compat-lab/m3/bootimg.py')
sha = lambda b: hashlib.sha256(b).hexdigest()
fsha = lambda p: sha(open(p, 'rb').read())

sums = dict(l.split()[::-1] for l in open(os.path.join(B, 'SHA256SUMS.pc')) if l.strip())
for f in ('boot_a.img', 'vendor_boot_a.img'):
    if fsha(os.path.join(B, f)) != sums[f]: sys.exit('backup changed: ' + f)
info = dict(l.strip().split('=', 1) for l in open(os.path.join(K, 'build-info.txt')) if '=' in l)
img = open(os.path.join(K, 'Image'), 'rb').read()
if sha(img) != info['image_sha256'] or img[56:60] != b'ARMd': sys.exit('kernel Image unexpected')


def run(*a):
    r = subprocess.run([sys.executable, '-I', T] + list(a), capture_output=True, text=True)
    if r.returncode: sys.exit('FAILED %s\n%s' % (a, r.stdout + r.stderr))
    return json.loads(r.stdout)


rep = {'status': 'PC_LAB_BOOT_SET_NOT_FLASHED', 'kernel': {'sha256': info['image_sha256'], 'release': info['kernelrelease']}}
rep['boot'] = run('repack-boot', os.path.join(B, 'boot_a.img'), os.path.join(K, 'Image'), os.path.join(O, 'boot.img'))
dtbs = b''.join(open(os.path.join(K, 'dtb', n), 'rb').read() for n in ('kona.dtb', 'kona-v2.dtb', 'kona-v2.1.dtb'))
open(os.path.join(O, 'kona-all.dtb'), 'wb').write(dtbs)
rep['vendor_boot'] = run('repack-vendor-boot', os.path.join(B, 'vendor_boot_a.img'), os.path.join(O, 'kona-all.dtb'), os.path.join(O, 'vendor_boot.img'))
ov = open(os.path.join(K, 'dtb', 'munch-sm8250-overlay.dtbo'), 'rb').read()
if ov[:4] != b'\xd0\x0d\xfe\xed': sys.exit('overlay is not an FDT')
PAGE = 4096; hdr_sz, ent_sz = 32, 32; off = hdr_sz + ent_sz
total = off + len(ov)
table = struct.pack('>8I', 0xd7b7ab1e, total, hdr_sz, ent_sz, 1, hdr_sz, PAGE, 0)
entry = struct.pack('>8I', len(ov), off, 0, 0, 0, 0, 0, 0)
dtbo = table + entry + ov
open(os.path.join(O, 'dtbo.img'), 'wb').write(dtbo)
rep['dtbo'] = {'out': os.path.join(O, 'dtbo.img'), 'bytes': len(dtbo), 'sha256': sha(dtbo), 'entries': 1, 'overlay_sha256': sha(ov)}
rep['sizes_vs_partitions'] = {'boot': [rep['boot']['bytes'], 201326592], 'vendor_boot': [rep['vendor_boot']['bytes'], 100663296], 'dtbo': [len(dtbo), 33554432]}
for k, (a, b) in rep['sizes_vs_partitions'].items():
    if a > b: sys.exit('%s too big for its partition' % k)
json.dump(rep, open(os.path.join(O, 'report.json'), 'w'), indent=1)
print(json.dumps(rep, indent=1))
