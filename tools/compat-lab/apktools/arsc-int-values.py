#!/usr/bin/env python3
"""Read-only: print simple (non-bag) values of the given type/name resources in every configuration of an APK's resources.arsc.
usage: arsc-int-values.py <apk> <type/name> [...]     e.g. integer/config_backlightBit bool/config_frontcamera_circle_black
Prints: package  type/name  config  dataType  data(hex)  entryFileOffset(for patching)
"""
import os, struct, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arsc import Pool, config_key

apk = sys.argv[1]; want = set(sys.argv[2:])
z = zipfile.ZipFile(apk); d = z.read('resources.arsc'); b = memoryview(d)
t, h, total, npk = struct.unpack_from('<HHII', b, 0)
cur = h
while cur + 8 <= total:
    ct, ch, cs = struct.unpack_from('<HHI', b, cur)
    if ct == 0x0200:
        off = cur
        name = bytes(b[off + 12:off + 268]).decode('utf-16-le', 'replace').split('\0')[0]
        tstr, _, kstr = struct.unpack_from('<III', b, off + 268)
        types = Pool(b, off + tstr); keys = Pool(b, off + kstr)
        p = off + ch; end = off + cs
        while p + 8 <= end:
            pt, ph, ps = struct.unpack_from('<HHI', b, p)
            if pt == 0x0201:
                tid, flags, _, count, estart = struct.unpack_from('<BBHII', b, p + 8)
                tname = types.get(tid - 1)[0]; cfg = config_key(b, p + 20)
                for idx in range(count):
                    if flags & 0x01: o = struct.unpack_from('<HH', b, p + ph + 4 * idx)[1] * 4
                    elif flags & 0x02:
                        o = struct.unpack_from('<H', b, p + ph + 2 * idx)[0]
                        if o == 0xFFFF: continue
                        o *= 4
                    else:
                        o = struct.unpack_from('<I', b, p + ph + 4 * idx)[0]
                        if o == 0xFFFFFFFF: continue
                    e = p + estart + o
                    esz, ef, ek = struct.unpack_from('<HHI', b, e)
                    if ef & 0x0008:
                        kn = keys.get(esz)[0]; dt = ef >> 8; dd = ek; doff = e + 4
                    elif ef & 0x0001:
                        continue
                    else:
                        kn = keys.get(ek)[0]; _, _, dt, dd = struct.unpack_from('<HBBI', b, e + esz); doff = e + esz + 4
                    key = '%s/%s' % (tname, kn)
                    if key in want:
                        print('%s\t%s\t%s\t0x%02x\t0x%08x\toffset=%d' % (name, key, cfg or '(default)', dt, dd, doff))
            p += ps
    cur += cs
