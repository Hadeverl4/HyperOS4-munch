#!/usr/bin/env python3
"""Minimal read-only parser for Android resources.arsc (ResTable).

Reads string / plurals / array values per configuration, including styled
strings (spans), sparse and 16-bit offset tables and compact entries.
Used by l10n-vi-overlays.py. Never writes or modifies an APK.
"""
import struct

PLURAL = {0x01000004: 'other', 0x01000005: 'zero', 0x01000006: 'one', 0x01000007: 'two', 0x01000008: 'few', 0x01000009: 'many'}


class Pool:
    def __init__(self, b, off):
        self.b = b; self.off = off
        t, h, size, self.n, self.ns, flags, sstart, ststart = struct.unpack_from('<HHIIIIII', b, off)
        if t != 1: raise ValueError('not a string pool')
        self.utf8 = bool(flags & 0x100)
        self.offs = off + h
        self.sbase = off + sstart
        self.stbase = off + ststart if self.ns else 0
        self.end = off + size
        self.cache = {}

    def get(self, i):
        """-> (text, spans) ; spans = [(tag, first, last)] in UTF-16 units"""
        if i in self.cache: return self.cache[i]
        if i >= self.n: raise ValueError('string index out of range')
        b = self.b; p = self.sbase + struct.unpack_from('<I', b, self.offs + 4 * i)[0]
        if self.utf8:
            for _ in range(2):  # utf16 length, then byte length
                n = b[p]; p += 1
                if n & 0x80: n = ((n & 0x7f) << 8) | b[p]; p += 1
            raw = bytes(b[p:p + n])
            s = raw.decode('utf-8', 'surrogatepass')
            s = s.encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'surrogatepass')
        else:
            n = struct.unpack_from('<H', b, p)[0]; p += 2
            if n & 0x8000: n = ((n & 0x7fff) << 16) | struct.unpack_from('<H', b, p)[0]; p += 2
            s = bytes(b[p:p + 2 * n]).decode('utf-16-le', 'surrogatepass')
        spans = []
        if i < self.ns:
            q = self.stbase + struct.unpack_from('<I', b, self.offs + 4 * self.n + 4 * i)[0]
            while True:
                name = struct.unpack_from('<I', b, q)[0]
                if name == 0xFFFFFFFF: break
                first, last = struct.unpack_from('<II', b, q + 4)
                spans.append((self.get(name)[0], first, last)); q += 12
        r = (s, tuple(spans)); self.cache[i] = r
        return r


def config_key(b, c):
    """Classify a ResTable_config at offset c -> '' (default), 'vi', 'vi-rVN', or None (anything else)."""
    size = struct.unpack_from('<I', b, c)[0]
    body = bytearray(b[c + 4:c + size])
    lang = bytes(body[4:6]); country = bytes(body[6:8])
    body[4:8] = b'\0\0\0\0'
    if any(body): return None
    if lang == b'\0\0' and country == b'\0\0': return ''
    if lang == b'vi' and country == b'\0\0': return 'vi'
    if lang == b'vi' and country == b'VN': return 'vi-rVN'
    return None


class Table:
    """self.pkgs = [{name, id, overlayable, res: {cfg: {(type, name): value}}}]
    value: ('s', (text, spans)) | ('p', {quantity: (text, spans) | None}) | ('a', [(text, spans) | None, ...]) | ('x', dataType)
    Only types string / plurals / array are kept; None marks a non-string item."""

    def __init__(self, data, want_cfgs=('', 'vi', 'vi-rVN'), all_names=False):
        self.all_names = all_names
        b = memoryview(data)
        t, h, total, npk = struct.unpack_from('<HHII', b, 0)
        if t != 2: raise ValueError('not a ResTable')
        self.pkgs = []; self.locale_cfgs = 0
        cur = h; self.pool = None
        while cur + 8 <= total:
            ct, ch, cs = struct.unpack_from('<HHI', b, cur)
            if cs < 8 or cur + cs > total: raise ValueError('bad chunk bounds')
            if ct == 1 and self.pool is None: self.pool = Pool(b, cur)
            elif ct == 0x0200: self._package(b, cur, ch, cs, want_cfgs)
            cur += cs

    def _package(self, b, off, h, size, want):
        pid = struct.unpack_from('<I', b, off + 8)[0]
        name = bytes(b[off + 12:off + 12 + 256]).decode('utf-16-le', 'replace').split('\0')[0]
        tstr, _, kstr = struct.unpack_from('<III', b, off + 268)
        types = Pool(b, off + tstr); keys = Pool(b, off + kstr)
        pkg = {'name': name, 'id': pid, 'overlayable': 0, 'res': {}, 'names': set()}
        self.pkgs.append(pkg)
        cur = off + h; end = off + size
        while cur + 8 <= end:
            ct, ch, cs = struct.unpack_from('<HHI', b, cur)
            if cs < 8 or cur + cs > end: raise ValueError('bad package child bounds')
            if ct == 0x0204: pkg['overlayable'] += 1
            elif ct == 0x0201:
                tid, flags, _, count, estart = struct.unpack_from('<BBHII', b, cur + 8)
                tname = types.get(tid - 1)[0]
                cfg = config_key(b, cur + 20)
                if self.all_names:
                    base0 = cur + estart; tab0 = cur + ch
                    for idx in range(count):
                        if flags & 0x01: o = struct.unpack_from('<HH', b, tab0 + 4 * idx)[1] * 4
                        elif flags & 0x02:
                            o = struct.unpack_from('<H', b, tab0 + 2 * idx)[0]
                            if o == 0xFFFF: continue
                            o *= 4
                        else:
                            o = struct.unpack_from('<I', b, tab0 + 4 * idx)[0]
                            if o == 0xFFFFFFFF: continue
                        e0, f0, k0 = struct.unpack_from('<HHI', b, base0 + o)
                        pkg['names'].add((tname, keys.get(e0 if f0 & 0x0008 else k0)[0]))
                if tname in ('string', 'plurals', 'array') and cfg in want:
                    out = pkg['res'].setdefault(cfg, {})
                    base = cur + estart; tab = cur + ch
                    for idx in range(count):
                        if flags & 0x01:
                            _, o = struct.unpack_from('<HH', b, tab + 4 * idx); o *= 4
                        elif flags & 0x02:
                            o = struct.unpack_from('<H', b, tab + 2 * idx)[0]
                            if o == 0xFFFF: continue
                            o *= 4
                        else:
                            o = struct.unpack_from('<I', b, tab + 4 * idx)[0]
                            if o == 0xFFFFFFFF: continue
                        e = base + o
                        esz, ef, ekey = struct.unpack_from('<HHI', b, e)
                        if ef & 0x0008:  # compact entry: key16, flags16 (type in high byte), data32
                            kname = keys.get(esz)[0]; dt = ef >> 8
                            val = ('s', self.pool.get(ekey)) if dt == 3 else ('x', dt)
                        elif ef & 0x0001:
                            kname = keys.get(ekey)[0]
                            n = struct.unpack_from('<I', b, e + 12)[0]
                            items = []
                            for j in range(n):
                                mk, _, _, dt, dd = struct.unpack_from('<IHBBI', b, e + 16 + 12 * j)
                                items.append((mk, self.pool.get(dd) if dt == 3 else None))
                            if tname == 'plurals':
                                val = ('p', {PLURAL.get(mk, hex(mk)): v for mk, v in items})
                            else:
                                val = ('a', [v for _, v in items])
                        else:
                            kname = keys.get(ekey)[0]
                            _, _, dt, dd = struct.unpack_from('<HBBI', b, e + esz)
                            val = ('s', self.pool.get(dd)) if dt == 3 else ('x', dt)
                        if tname == 'string' and val[0] not in ('s', 'x'): val = ('x', -1)
                        out[(tname, kname)] = val
            cur += cs


def manifest_package(data):
    """Package name from a binary AndroidManifest.xml (first <manifest> element's `package` attribute); None if not found."""
    b = memoryview(data)
    t, h, total = struct.unpack_from('<HHI', b, 0)
    if t != 3: return None
    cur = h; pool = None
    while cur + 8 <= total:
        ct, ch, cs = struct.unpack_from('<HHI', b, cur)
        if cs < 8: return None
        if ct == 1 and pool is None: pool = Pool(b, cur)
        elif ct == 0x0102 and pool is not None:
            ns, name, astart, asize, acount = struct.unpack_from('<IIHHH', b, cur + 16)
            if pool.get(name)[0] != 'manifest': return None
            for i in range(acount):
                a = cur + 16 + astart + i * asize
                ans, aname, raw, _, _, atype, adata = struct.unpack_from('<IIIHBBI', b, a)
                if pool.get(aname)[0] == 'package':
                    idx = raw if raw != 0xFFFFFFFF else (adata if atype == 3 else None)
                    return pool.get(idx)[0] if idx is not None else None
            return None
        cur += cs
    return None
