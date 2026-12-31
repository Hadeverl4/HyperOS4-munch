#!/usr/bin/env python3
"""Milestone 3 / P2 (read-only): list kernel modules and module-load files inside a vendor_boot image (header v3/v4).
usage: vendor-boot-modules.py <vendor_boot.img> [<label>]   (needs the 'lz4' and 'gzip' tools for the ramdisk)
"""
import gzip, io, os, struct, subprocess, sys

p = sys.argv[1]; d = open(p, 'rb').read()
if d[:8] != b'VNDRBOOT': sys.exit('not a vendor_boot image')
ver, page, kaddr, raddr, rsize = struct.unpack_from('<5I', d, 8)
cmdline = d[28:28 + 2048].split(b'\0')[0].decode(errors='replace')
off = 28 + 2048
tags, = struct.unpack_from('<I', d, off); name = d[off + 4:off + 20].split(b'\0')[0].decode(); hsize, dtbsize = struct.unpack_from('<II', d, off + 20)
pad = lambda n: (n + page - 1) // page * page
ram = d[pad(hsize):pad(hsize) + rsize]
dtb_off = pad(hsize) + pad(rsize)
if ram[:4] == b'\x02\x21\x4c\x18' or ram[:4] == b'\x04\x22\x4d\x18':
    raw = subprocess.run(['lz4', '-dc'], input=ram, capture_output=True).stdout
elif ram[:2] == b'\x1f\x8b':
    raw = gzip.decompress(ram)
else:
    raw = ram
names = []; i = 0
while i + 110 <= len(raw):
    if raw[i:i + 6] not in (b'070701', b'070702'): break
    f = [int(raw[i + 6 + 8 * k:i + 14 + 8 * k], 16) for k in range(13)]
    fsize, nsize = f[6], f[11]
    nm = raw[i + 110:i + 110 + nsize - 1].decode(errors='replace')
    if nm == 'TRAILER!!!': break
    j = (i + 110 + nsize + 3) & ~3
    content = raw[j:j + fsize]
    names.append((nm, fsize, content))
    i = (j + fsize + 3) & ~3
print('header v%d page %d ramdisk %d bytes (%d after decompress) dtb %d bytes cmdline=%r' % (ver, page, rsize, len(raw), dtbsize, cmdline[:200]))
kos = [n for n in names if n[0].endswith('.ko')]
print('modules in vendor ramdisk:', len(kos))
for n, s, _ in kos: print('  ', n, s)
for n, s, c in names:
    if os.path.basename(n) in ('modules.load', 'modules.dep', 'modules.load.recovery', 'modules.blocklist'):
        print('==', n); print(c.decode(errors='replace')[:2000])
print('other files:', len(names) - len(kos), [n for n, _, _ in names if not n.endswith('.ko')][:40])
