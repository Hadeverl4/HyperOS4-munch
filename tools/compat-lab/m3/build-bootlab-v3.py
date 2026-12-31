#!/usr/bin/env python3
"""M3 Q2: assemble the PC-lab boot chain v3 for munch WITHOUT any KiProject component (NOT flashed by this script).
  boot.img          = header v3 of the STOCK OS1.0.15.0 boot + STOCK boot ramdisk (Xiaomi A14 first-stage init, MIUI
                      recovery, fastbootd) + own kernel (default v6) Image; cmdline empty like stock.
                      os_version/patch level = the value of the boot currently on the device (backup boot_a), so a
                      temporary or permanent switch never looks like a KeyMint downgrade (keys stay usable on rollback).
  vendor_boot.img   = header v3 of the STOCK vendor_boot (same vendor cmdline/addresses) + vendor ramdisk rebuilt from
                      the STOCK fstab.qcom with an own transform + DTB section = own kernel kona-v2.1, kona-v2, kona.
                      fstab transform 'nofbe' (default): drop avb / avb= / avb_keys= flags (vbmeta flags 3 below) and
                      drop FBE/metadata encryption (fileencryption=, metadata_encryption=, keydirectory=, wrappedkey,
                      inlinecrypt) = the unencrypted layout the device runs today.
  vendor_boot-fbe.img = same, transform 'fbe': only the avb flags are dropped, stock encryption kept (NOT for use
                      before the owner decides; switching needs a data wipe).
  dtbo.img          = STOCK dtbo.img byte for byte (OEM charging tables; q2-dt-audit.py shows 100 % fixup coverage
                      on the Lineage base DTB and charging nodes identical to stock).
  vbmeta.img / vbmeta_system.img = own, avbtool make_vbmeta_image --flags 3, algorithm NONE, no descriptors.
Inputs : work/compat-lab/m3-q2/stock-images/ (extract-stock-boot.py, SHA256SUMS checked)
         $M3_KERNEL_DIR (default work/compat-lab/kernel-build-v6): Image, dtb/kona*.dtb, build-info.txt
         work/m3-backup/2026-11-26/boot_a.img (header os_version only; SHA256SUMS.pc checked)
Output : $M3_BOOTLAB_OUT (default work/compat-lab/m3-bootlab-v3/out) + report.json + SHA256SUMS
"""
import gzip, hashlib, io, json, os, re, struct, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ST = os.path.join(R, 'work/compat-lab/m3-q2/stock-images')
K = os.path.join(R, os.environ.get('M3_KERNEL_DIR', 'work/compat-lab/kernel-build-v6'))
BK = os.path.join(R, 'work/m3-backup/2026-11-26')
O = os.path.join(R, os.environ.get('M3_BOOTLAB_OUT', 'work/compat-lab/m3-bootlab-v3/out'))
AVB = os.path.join(R, 'tools/compat-lab/aosp-avbtool.py')
PAGE = 4096
sha = lambda b: hashlib.sha256(b).hexdigest()
pad = lambda n, p=PAGE: (n + p - 1) // p * p
fail = lambda m: sys.exit('BOOTLAB_V3_FAIL: ' + m)
os.makedirs(O, exist_ok=True)


def checked(dirpath, sums, names):
    s = dict(l.split()[::-1] for l in open(os.path.join(dirpath, sums)) if l.strip())
    out = {}
    for n in names:
        b = open(os.path.join(dirpath, n), 'rb').read()
        if sha(b) != s.get(n): fail('%s/%s SHA256 mismatch' % (dirpath, n))
        out[n] = b
    return out


stock = checked(ST, 'SHA256SUMS', ['boot.img', 'vendor_boot.img', 'dtbo.img'])
dev = checked(BK, 'SHA256SUMS.pc', ['boot_a.img'])
info = dict(l.strip().split('=', 1) for l in open(os.path.join(K, 'build-info.txt')) if '=' in l)
kimg = open(os.path.join(K, 'Image'), 'rb').read()
if sha(kimg) != info['image_sha256'] or kimg[56:60] != b'ARMd': fail('kernel Image unexpected')

# ---------- boot.img (header v3) ----------
sb = stock['boot.img']
if sb[:8] != b'ANDROID!' or struct.unpack_from('<I', sb, 40)[0] != 3: fail('stock boot is not header v3')
s_ksz, s_rsz, s_osv, s_hsz = struct.unpack_from('<4I', sb, 8)
ramdisk = sb[PAGE + pad(s_ksz):PAGE + pad(s_ksz) + s_rsz]
if ramdisk[:2] != b'\x1f\x8b': fail('stock boot ramdisk is not gzip')
d_osv = struct.unpack_from('<I', dev['boot_a.img'], 16)[0]
hdr = bytearray(sb[:PAGE])
struct.pack_into('<4I', hdr, 8, len(kimg), len(ramdisk), d_osv, s_hsz)
hdr[44:44 + 1536] = b'\0' * 1536                       # cmdline empty (stock is empty)
boot = bytes(hdr) + kimg + b'\0' * (pad(len(kimg)) - len(kimg)) + ramdisk + b'\0' * (pad(len(ramdisk)) - len(ramdisk))


def osv(v):
    return '%d.%d.%d patch %d-%02d' % (v >> 25, (v >> 18) & 0x7f, (v >> 11) & 0x7f, 2000 + ((v >> 4) & 0x7f), v & 0xf)


# ---------- vendor ramdisk (newc cpio, gzip) ----------
def cpio_read(d):
    o, ents = 0, []
    while True:
        if d[o:o + 6] != b'070701': fail('vendor ramdisk: bad cpio magic')
        f = [int(d[o + 6 + i * 8:o + 14 + i * 8], 16) for i in range(13)]
        nsz, fsz = f[11], f[6]
        name = d[o + 110:o + 110 + nsz - 1].decode()
        o = (o + 110 + nsz + 3) & ~3
        data = d[o:o + fsz]; o = (o + fsz + 3) & ~3
        if name == 'TRAILER!!!': return ents
        ents.append([name, f, data])


def cpio_write(ents):
    out = b''
    for name, f, data in ents + [['TRAILER!!!', [0] * 13, b'']]:
        f = list(f); f[6] = len(data); f[11] = len(name) + 1
        if name == 'TRAILER!!!': f[4] = 1  # nlink 1 like GNU cpio
        h = b'070701' + b''.join(b'%08X' % x for x in f) + name.encode() + b'\0'
        out += h + b'\0' * ((4 - len(h) % 4) % 4) + data + b'\0' * ((4 - len(data) % 4) % 4)
    return out


def gz(b):
    bio = io.BytesIO()
    with gzip.GzipFile(fileobj=bio, mode='wb', compresslevel=9, mtime=0) as g: g.write(b)
    return bio.getvalue()


DROP_FLAGS = {'nofbe': (r'avb(=.*)?|avb_keys=.*|fileencryption=.*|metadata_encryption=.*|keydirectory=.*|wrappedkey', r'inlinecrypt'),
              'fbe': (r'avb(=.*)?|avb_keys=.*', None)}


def transform_fstab(text, mode):
    flag_re, opt_re = (re.compile('^(%s)$' % x) if x else None for x in DROP_FLAGS[mode])
    out, changed = [], 0
    for line in text.split('\n'):
        if not line.strip() or line.lstrip().startswith('#'):
            out.append(line); continue
        parts = re.split(r'(\s+)', line)              # keep the original spacing
        cols = [i for i, p in enumerate(parts) if p and not p.isspace()]
        if len(cols) < 5: out.append(line); continue
        oi, fi = cols[3], cols[4]
        new_f = ','.join(x for x in parts[fi].split(',') if not flag_re.match(x))
        new_o = ','.join(x for x in parts[oi].split(',') if not (opt_re and opt_re.match(x))) if opt_re else parts[oi]
        if new_f != parts[fi] or new_o != parts[oi]:
            changed += 1; parts[fi] = new_f or 'defaults'; parts[oi] = new_o or 'defaults'
        out.append(''.join(parts))
    return '\n'.join(out), changed


sv = stock['vendor_boot.img']
if sv[:8] != b'VNDRBOOT' or struct.unpack_from('<I', sv, 8)[0] != 3: fail('stock vendor_boot is not v3')
v_page, v_rsz = struct.unpack_from('<I', sv, 12)[0], struct.unpack_from('<I', sv, 24)[0]
v_hsz = struct.unpack_from('<I', sv, 2096)[0]
if v_page != PAGE: fail('vendor_boot page size')
s_vrd = sv[pad(v_hsz):pad(v_hsz) + v_rsz]
ents = cpio_read(gzip.decompress(s_vrd))
names = [e[0] for e in ents]
if names != ['first_stage_ramdisk', 'first_stage_ramdisk/fstab.qcom']: fail('stock vendor ramdisk layout changed: %s' % names)
stock_fstab = ents[1][2].decode()

dtb_names = ('kona-v2.1.dtb', 'kona-v2.dtb', 'kona.dtb')      # stock order: v2.1, v2, v1
dtb = b''.join(open(os.path.join(K, 'dtb', n), 'rb').read() for n in dtb_names)


def vendor_boot(mode):
    fst, nchg = transform_fstab(stock_fstab, mode)
    e2 = [list(e) for e in ents]; e2[1][2] = fst.encode()
    vrd = gz(cpio_write(e2))
    h = bytearray(sv[:pad(v_hsz)])
    struct.pack_into('<I', h, 24, len(vrd)); struct.pack_into('<I', h, 2100, len(dtb))
    img = bytes(h) + vrd + b'\0' * (pad(len(vrd)) - len(vrd)) + dtb + b'\0' * (pad(len(dtb)) - len(dtb))
    return img, fst, nchg, vrd


def vbmeta(name):
    p = os.path.join(O, name)
    r = subprocess.run([sys.executable, '-I', AVB, 'make_vbmeta_image', '--flags', '3', '--padding_size', str(PAGE), '--output', p],
                       capture_output=True, text=True)
    if r.returncode: fail('avbtool: ' + r.stderr)
    return open(p, 'rb').read()


rep = {'status': 'PC_LAB_BOOT_SET_V3_NOT_FLASHED', 'kiProjectComponents': 0,
       'kernel': {'dir': os.path.relpath(K, R).replace('\\', '/'), 'release': info.get('kernelrelease'), 'image_sha256': info['image_sha256']},
       'files': {}}


def put(name, b, **meta):
    open(os.path.join(O, name), 'wb').write(b)
    rep['files'][name] = {'bytes': len(b), 'sha256': sha(b), **meta}


put('boot.img', boot, source='stock header v3 + stock ramdisk + own kernel', ramdisk_sha256=sha(ramdisk), kernel_sha256=sha(kimg),
    os_version=d_osv, os_version_decoded=osv(d_osv), stock_os_version=osv(s_osv), cmdline='', partition_bytes=201326592)
for mode, name in (('nofbe', 'vendor_boot.img'), ('fbe', 'vendor_boot-fbe.img')):
    img, fst, nchg, vrd = vendor_boot(mode)
    open(os.path.join(O, 'fstab.qcom.' + mode), 'w', newline='\n').write(fst)
    put(name, img, source='stock header v3 + own fstab transform %s + own kernel DTBs' % mode, fstab_lines_changed=nchg,
        fstab_sha256=sha(fst.encode()), vendor_ramdisk_sha256=sha(vrd), dtb_sha256=sha(dtb), dtb_files=list(dtb_names), partition_bytes=100663296)
put('dtbo.img', stock['dtbo.img'], source='stock OS1.0.15.0 dtbo.img byte for byte', partition_bytes=33554432)
for n in ('vbmeta.img', 'vbmeta_system.img'):
    rep['files'][n] = {'bytes': 0}; b = vbmeta(n); rep['files'][n] = {'bytes': len(b), 'sha256': sha(b), 'source': 'avbtool make_vbmeta_image --flags 3 (NONE)'}
for n, f in rep['files'].items():
    if f.get('partition_bytes') and f['bytes'] > f['partition_bytes']: fail('%s larger than its partition' % n)
with open(os.path.join(O, 'SHA256SUMS'), 'w', newline='\n') as s:
    for n, f in sorted(rep['files'].items()): s.write('%s  %s\n' % (f['sha256'], n))
json.dump(rep, open(os.path.join(O, 'report.json'), 'w'), indent=1)
print(json.dumps(rep, indent=1))
print('BOOTLAB_V3_BUILT')
