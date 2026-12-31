#!/usr/bin/env python3
"""M2.8: make the Settings brightness seek bar use the HyperOS 4 slider scale 16383 on munch.

Root cause (CP for M2.8): config_refactor_brightness_policy = true (donor AospFrameworkResOverlay). In that mode the display
service works with a slider value 0..1 and both SystemUI and Settings convert it with a hard-coded 16383 (SystemUI also sets its
slider max to 0x3fff), but Settings sets its seek bar max to settingslib BrightnessUtils.GAMMA_SPACE_MAX, which <clinit> reads from
android:integer/config_screenBrightnessSettingMaximum_hyper (0x10e0162). Munch overlay v7 sets that resource to 4095 (needed by
BrightnessSynchronizer for the 12-bit backlight), so the Settings bar covers only the lowest quarter of the slider range.

Patch: in classes4.dex, BrightnessUtils.<clinit>
    const v1, 0x10e0162 ; invoke-virtual {v0, v1}, Resources->getInteger(I)I ; move-result v1      (14 bytes)
 -> const/16 v1, 0x3fff ; nop x5                                                                    (14 bytes)
Same length, the stored (uncompressed) entry is patched in place: dex checksum + signature recomputed, CRC32 in the local and
central headers updated. Nothing moves, so the APK Signing Block is kept byte-identical (its content digests no longer match;
Android reads certificates of APKs on system partitions without digest verification, see the CP for the risk note).
usage: patch-settings-gamma-v1.py <in Settings.apk> <out Settings.apk>
"""
import hashlib, struct, sys, zipfile, zlib

src, dst = sys.argv[1:3]
DEX = 'classes4.dex'
OLD = bytes.fromhex('140162010e01' '6e2090051000' '0a01')
NEW = bytes.fromhex('1301ff3f') + b'\0\0' * 5
EXPECT_SRC_SHA = '58c98b529ec396fff1ae52853cc809c2d0e3924a78e088e7ddc89bef49fb9f4e'

buf = bytearray(open(src, 'rb').read())
if hashlib.sha256(buf).hexdigest() != EXPECT_SRC_SHA: sys.exit('unexpected source Settings.apk')
z = zipfile.ZipFile(src)
info = z.getinfo(DEX)
if info.compress_type != zipfile.ZIP_STORED or info.flag_bits & 0x8: sys.exit('dex entry not stored / has data descriptor')
h = info.header_offset
if buf[h:h + 4] != b'PK\x03\x04': sys.exit('bad local header')
nlen, xlen = struct.unpack_from('<HH', buf, h + 26)
data_off = h + 30 + nlen + xlen
dex = bytearray(buf[data_off:data_off + info.file_size])
if dex[:4] != b'dex\n' or dex.count(OLD) != 1: sys.exit('pattern count %d (expected 1)' % dex.count(OLD))
i = dex.find(OLD); dex[i:i + len(OLD)] = NEW
dex[12:32] = hashlib.sha1(bytes(dex[32:])).digest()
struct.pack_into('<I', dex, 8, zlib.adler32(bytes(dex[12:])) & 0xffffffff)
buf[data_off:data_off + len(dex)] = dex
crc = zlib.crc32(bytes(dex)) & 0xffffffff
struct.pack_into('<I', buf, h + 14, crc)
# central directory entry of the dex
eocd = buf.rfind(b'PK\x05\x06')
cd_size, cd_off = struct.unpack_from('<II', buf, eocd + 12)
p, hit = cd_off, 0
while p < cd_off + cd_size:
    if buf[p:p + 4] != b'PK\x01\x02': sys.exit('bad central directory')
    n, x, c = struct.unpack_from('<HHH', buf, p + 28)
    lho = struct.unpack_from('<I', buf, p + 42)[0]
    if lho == h:
        struct.pack_into('<I', buf, p + 16, crc); hit += 1
    p += 46 + n + x + c
if hit != 1: sys.exit('central entry not found')
if buf[cd_off - 16:cd_off] != b'APK Sig Block 42': sys.exit('APK Signing Block not found before central directory')
open(dst, 'wb').write(buf)
z2 = zipfile.ZipFile(dst)
if z2.testzip() is not None: sys.exit('zip CRC check failed')
print('dex offset 0x%x patched; apk %d bytes sha256 %s' % (i, len(buf), hashlib.sha256(buf).hexdigest()))
