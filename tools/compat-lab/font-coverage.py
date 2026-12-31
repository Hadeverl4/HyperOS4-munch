#!/usr/bin/env python3
"""Read-only: which Vietnamese code points does a TrueType/OpenType font map (cmap formats 4 and 12)?
Usage: font-coverage.py <font>...
"""
import struct, sys

VI = ('àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ'
      'ÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ₫')
COMB = [0x300, 0x301, 0x303, 0x309, 0x323]


def cmap(path):
    d = open(path, 'rb').read()
    n = struct.unpack('>H', d[4:6])[0]
    tabs = {d[12 + 16 * i:16 + 16 * i].decode('latin1'): struct.unpack('>II', d[20 + 16 * i:28 + 16 * i]) for i in range(n)}
    off = tabs['cmap'][0]
    cps = set()
    for i in range(struct.unpack('>H', d[off + 2:off + 4])[0]):
        so = off + struct.unpack('>I', d[off + 8 + 8 * i:off + 12 + 8 * i])[0]
        fmt = struct.unpack('>H', d[so:so + 2])[0]
        if fmt == 4:
            segx2 = struct.unpack('>H', d[so + 6:so + 8])[0]; sc = segx2 // 2
            ends = struct.unpack('>%dH' % sc, d[so + 14:so + 14 + segx2])
            st = so + 16 + segx2
            starts = struct.unpack('>%dH' % sc, d[st:st + segx2])
            deltas = struct.unpack('>%dh' % sc, d[st + segx2:st + 2 * segx2])
            ro = st + 2 * segx2
            ranges = struct.unpack('>%dH' % sc, d[ro:ro + segx2])
            for k in range(sc):
                for c in range(starts[k], ends[k] + 1):
                    if c == 0xFFFF: continue
                    if ranges[k] == 0:
                        g = (c + deltas[k]) & 0xFFFF
                    else:
                        p = ro + 2 * k + ranges[k] + 2 * (c - starts[k])
                        g = struct.unpack('>H', d[p:p + 2])[0]
                        if g: g = (g + deltas[k]) & 0xFFFF
                    if g: cps.add(c)
        elif fmt == 12:
            ng = struct.unpack('>I', d[so + 12:so + 16])[0]
            for k in range(ng):
                a, b, g = struct.unpack('>III', d[so + 16 + 12 * k:so + 28 + 12 * k])
                cps.update(range(a, b + 1))
    return cps, sorted(tabs)


for f in sys.argv[1:]:
    cps, tabs = cmap(f)
    miss = [c for c in VI if ord(c) not in cps]
    print('%s: %d code points mapped; Vietnamese letters %d/%d present; missing: %s; combining marks present: %s; variable (fvar): %s' % (
        f.replace('\\', '/').split('/')[-1], len(cps), len(VI) - len(miss), len(VI), ' '.join('U+%04X' % ord(c) for c in miss) or 'none',
        [hex(c) for c in COMB if c in cps], 'fvar' in tabs))
