#!/usr/bin/env python3
"""Replace one entry (data descriptors supported) of an APK and keep the original APK Signing Block bytes (for system-partition APKs, whose certificates
Android reads without digest verification). Entries keep their order, names, compression method and extra/comment fields;
stored entries keep their data alignment (4096 if it was page aligned, else 4) by padding the local extra field.
usage: repack-apk-keep-sigblock.py <in.apk> <entry name> <new entry file> <out.apk>
"""
import hashlib, struct, sys, zipfile, zlib

src, name, newf, dst = sys.argv[1:5]
buf = open(src, 'rb').read(); new = open(newf, 'rb').read()
eocd = buf.rfind(b'PK\x05\x06')
cd_size, cd_off = struct.unpack_from('<II', buf, eocd + 12)
if buf[cd_off - 16:cd_off] != b'APK Sig Block 42': sys.exit('no APK Signing Block')
sb_size = struct.unpack_from('<Q', buf, cd_off - 24)[0]
sb_off = cd_off - (sb_size + 8)
sigblock = buf[sb_off:cd_off]
cds = []; p = cd_off
while p < cd_off + cd_size:
    if buf[p:p + 4] != b'PK\x01\x02': sys.exit('bad CD')
    n, x, c = struct.unpack_from('<HHH', buf, p + 28)
    cds.append(bytearray(buf[p:p + 46 + n + x + c])); p += 46 + n + x + c
out = bytearray(); hit = 0
for cd in cds:
    flags, method = struct.unpack_from('<HH', cd, 8)
    csize, usize = struct.unpack_from('<II', cd, 20)
    n = struct.unpack_from('<H', cd, 28)[0]
    lho = struct.unpack_from('<I', cd, 42)[0]
    fname = bytes(cd[46:46 + n]).decode('utf-8')
    ln, lx = struct.unpack_from('<HH', buf, lho + 26)
    lfh = bytearray(buf[lho:lho + 30 + ln]); lextra = bytes(buf[lho + 30 + ln:lho + 30 + ln + lx])
    data = buf[lho + 30 + ln + lx:lho + 30 + ln + lx + csize]
    old_data_off = lho + 30 + ln + lx
    desc = b''
    if flags & 0x8:   # data descriptor after the data: [PK] crc csize usize
        q = old_data_off + csize
        dl = 16 if buf[q:q + 4] == b'PK' else 12
        desc = buf[q:q + dl]
    if fname == name:
        hit += 1
        crc = zlib.crc32(new) & 0xffffffff
        if method == 8:
            co = zlib.compressobj(9, zlib.DEFLATED, -15); data = co.compress(new) + co.flush()
        elif method == 0: data = new
        else: sys.exit('unsupported method')
        csize, usize = len(data), len(new)
        struct.pack_into('<III', cd, 16, crc, csize, usize)
        if flags & 0x8:
            desc = (b'PK' if len(desc) == 16 else b'') + struct.pack('<III', crc, csize, usize)
            if struct.unpack_from('<I', lfh, 14)[0]: struct.pack_into('<III', lfh, 14, crc, csize, usize)
        else:
            struct.pack_into('<III', lfh, 14, crc, csize, usize)
    if method == 0:   # keep alignment of stored data
        align = 4096 if old_data_off % 4096 == 0 else 4
        base = len(out) + 30 + ln
        ext = lextra
        pad = (-(base + len(ext))) % align
        lextra = ext + b'\0' * pad
    struct.pack_into('<H', lfh, 28, len(lextra))
    struct.pack_into('<I', cd, 42, len(out))
    out += lfh + lextra + data + desc
if hit != 1: sys.exit('entry not found: ' + name)
new_cd_off = len(out) + len(sigblock)
cdb = b''.join(bytes(c) for c in cds)
e = bytearray(buf[eocd:])
struct.pack_into('<II', e, 12, len(cdb), new_cd_off)
out += sigblock + cdb + e
open(dst, 'wb').write(out)
z = zipfile.ZipFile(dst)
bad = z.testzip()
if bad: sys.exit('CRC error in ' + bad)
if z.read(name) != new: sys.exit('entry content mismatch')
for i in z.infolist():
    if i.compress_type == 0 and i.filename.endswith('.so'):
        lho = i.header_offset; ln, lx = struct.unpack_from('<HH', out, lho + 26)
        if (lho + 30 + ln + lx) % 4096: sys.exit('stored .so not page aligned: ' + i.filename)
print('%s: %d bytes sha256 %s' % (dst, len(out), hashlib.sha256(out).hexdigest()))
