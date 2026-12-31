#!/usr/bin/env python3
"""Tiny dependency-free PNG reader / writer (8-bit RGB or RGBA, non-interlaced) for the boot-animation work."""
import struct, zlib


def read(path):
    """-> (width, height, channels, rows) with rows = list of bytearray (channels bytes per pixel)."""
    b = open(path, 'rb').read()
    if b[:8] != b'\x89PNG\r\n\x1a\n': raise ValueError('not a PNG')
    pos = 8; idat = b''; w = h = ch = None
    while pos < len(b):
        n, t = struct.unpack('>I4s', b[pos:pos + 8]); d = b[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR':
            w, h, bd, ct, _, _, il = struct.unpack('>IIBBBBB', d)
            if bd != 8 or ct not in (2, 6) or il: raise ValueError('unsupported PNG format %s' % ((bd, ct, il),))
            ch = 3 if ct == 2 else 4
        elif t == b'IDAT': idat += d
    raw = zlib.decompress(idat); stride = w * ch; rows = []; prev = bytearray(stride); p = 0
    for _ in range(h):
        f = raw[p]; cur = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        if f == 1:
            for i in range(ch, stride): cur[i] = (cur[i] + cur[i - ch]) & 255
        elif f == 2:
            for i in range(stride): cur[i] = (cur[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride): cur[i] = (cur[i] + (((cur[i - ch] if i >= ch else 0) + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = cur[i - ch] if i >= ch else 0; bb = prev[i]; c = prev[i - ch] if i >= ch else 0
                pa = abs(bb - c); pb = abs(a - c); pc = abs(a + bb - 2 * c)
                cur[i] = (cur[i] + (a if pa <= pb and pa <= pc else bb if pb <= pc else c)) & 255
        elif f != 0: raise ValueError('bad filter')
        rows.append(cur); prev = cur
    return w, h, ch, rows


def write(path, w, h, ch, rows):
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2 if ch == 3 else 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
