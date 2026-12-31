#!/usr/bin/env python3
"""M4 (Global rebase): same fix as patch-settings-gamma-v1.py (M2.8), generalised for any Settings build.

BrightnessUtils.<clinit> in classes*.dex:
    const v1, 0x10e0162 ; invoke-virtual {v0, v1}, <method> ; move-result v1         (14 bytes)
 -> const/16 v1, 0x3fff ; nop x5                                                    (14 bytes)
The invoke target is resolved through the dex method_ids table and must be
Landroid/content/res/Resources;->getInteger(I)I. Exactly one match across all classes*.dex is required.
Same length, stored entry patched in place: dex SHA-1 + adler32 recomputed, CRC32 in local + central headers updated,
APK Signing Block kept byte-identical (Android reads certificates of system-partition APKs without digest verification;
proven on device with M2.8 Settings, CP-0681..0682).
usage: patch-settings-gamma-v2.py <in Settings.apk> <out Settings.apk> [expected source sha256]
"""
import hashlib, re, struct, sys, zipfile, zlib

src, dst = sys.argv[1:3]
expect = sys.argv[3] if len(sys.argv) > 3 else None
PAT = re.compile(re.escape(bytes.fromhex('140162010e01' '6e20')) + b'(..)' + re.escape(bytes.fromhex('1000' '0a01')), re.S)
NEW = bytes.fromhex('1301ff3f') + b'\0\0' * 5

buf = bytearray(open(src, 'rb').read())
if expect and hashlib.sha256(buf).hexdigest() != expect:
    sys.exit('unexpected source Settings.apk')


def uleb(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 0x7f) << s; s += 7
        if not c & 0x80:
            return v, i


def dex_string(dex, idx):
    sid_off = struct.unpack_from('<I', dex, 0x3c)[0]
    off = struct.unpack_from('<I', dex, sid_off + 4 * idx)[0]
    _, i = uleb(dex, off)
    return dex[i:dex.index(b'\0', i)].decode('utf-8', 'replace')


def dex_method(dex, midx):
    tid_off = struct.unpack_from('<I', dex, 0x44)[0]
    pid_off = struct.unpack_from('<I', dex, 0x4c)[0]
    mid_off = struct.unpack_from('<I', dex, 0x5c)[0]
    cls, proto, name = struct.unpack_from('<HHI', dex, mid_off + 8 * midx)
    cname = dex_string(dex, struct.unpack_from('<I', dex, tid_off + 4 * cls)[0])
    _, ret, params = struct.unpack_from('<III', dex, pid_off + 12 * proto)
    rname = dex_string(dex, struct.unpack_from('<I', dex, tid_off + 4 * ret)[0])
    ps = []
    if params:
        n = struct.unpack_from('<I', dex, params)[0]
        ps = [dex_string(dex, struct.unpack_from('<I', dex, tid_off + 4 * struct.unpack_from('<H', dex, params + 4 + 2 * k)[0])[0])
              for k in range(n)]
    return '%s->%s(%s)%s' % (cname, dex_string(dex, name), ''.join(ps), rname)


z = zipfile.ZipFile(src)
hits = []
for n in z.namelist():
    if re.fullmatch(r'classes\d*\.dex', n):
        d = z.read(n)
        for m in PAT.finditer(d):
            midx = struct.unpack('<H', m.group(1))[0]
            hits.append((n, m.start(), midx, dex_method(d, midx)))
good = [h for h in hits if h[3] == 'Landroid/content/res/Resources;->getInteger(I)I']
if len(good) != 1:
    sys.exit('expected exactly one getInteger match, found %s' % hits)
DEX, pos, midx, mname = good[0]
info = z.getinfo(DEX)
if info.compress_type != zipfile.ZIP_STORED or info.flag_bits & 0x8:
    sys.exit('dex entry not stored / has data descriptor')
h = info.header_offset
nlen, xlen = struct.unpack_from('<HH', buf, h + 26)
data_off = h + 30 + nlen + xlen
dex = bytearray(buf[data_off:data_off + info.file_size])
if dex[:4] != b'dex\n':
    sys.exit('not a dex')
dex[pos:pos + len(NEW)] = NEW
dex[12:32] = hashlib.sha1(bytes(dex[32:])).digest()
struct.pack_into('<I', dex, 8, zlib.adler32(bytes(dex[12:])) & 0xffffffff)
buf[data_off:data_off + len(dex)] = dex
crc = zlib.crc32(bytes(dex)) & 0xffffffff
struct.pack_into('<I', buf, h + 14, crc)
eocd = buf.rfind(b'PK\x05\x06')
cd_size, cd_off = struct.unpack_from('<II', buf, eocd + 12)
p, hit = cd_off, 0
while p < cd_off + cd_size:
    if buf[p:p + 4] != b'PK\x01\x02':
        sys.exit('bad central directory')
    n, x, c = struct.unpack_from('<HHH', buf, p + 28)
    if struct.unpack_from('<I', buf, p + 42)[0] == h:
        struct.pack_into('<I', buf, p + 16, crc); hit += 1
    p += 46 + n + x + c
if hit != 1:
    sys.exit('central entry not found')
if buf[cd_off - 16:cd_off] != b'APK Sig Block 42':
    sys.exit('APK Signing Block not found before central directory')
open(dst, 'wb').write(buf)
if zipfile.ZipFile(dst).testzip() is not None:
    sys.exit('zip CRC check failed')
print('%s offset 0x%x method_idx %d %s patched; src sha256 %s; out %d bytes sha256 %s'
      % (DEX, pos, midx, mname, hashlib.sha256(open(src, 'rb').read()).hexdigest(), len(buf), hashlib.sha256(buf).hexdigest()))
