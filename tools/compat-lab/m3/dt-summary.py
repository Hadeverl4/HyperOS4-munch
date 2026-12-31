#!/usr/bin/env python3
"""Milestone 3 / P2 (read-only): summarise flattened device trees: every FDT blob found in a file (dtb concatenation, dtbo.img
table or a single .dtb/.dtbo) -> root model, compatible, qcom,msm-id, qcom,board-id, qcom,pmic-id, size, node count.
usage: dt-summary.py <file> [...]
"""
import struct, sys


def blobs(d):
    if d[:4] == b'\xd7\xb7\xab\x1e':            # dtbo.img table
        n, off = struct.unpack_from('>II', d, 16)
        esz = struct.unpack_from('>I', d, 12)[0]
        for i in range(n):
            sz, o = struct.unpack_from('>II', d, off + i * esz)
            yield d[o:o + sz]
        return
    i = 0
    while True:
        i = d.find(b'\xd0\x0d\xfe\xed', i)
        if i < 0: return
        tot = struct.unpack_from('>I', d, i + 4)[0]
        if tot < 40 or i + tot > len(d): i += 4; continue
        yield d[i:i + tot]; i += tot


def root_props(b):
    off_struct, off_strings = struct.unpack_from('>II', b, 8)
    p = off_struct; depth = 0; props = {}; nodes = 0
    while p < len(b):
        tok = struct.unpack_from('>I', b, p)[0]; p += 4
        if tok == 1:
            e = b.index(b'\0', p); p = (e + 4) & ~3; depth += 1; nodes += 1
        elif tok == 2: depth -= 1
        elif tok == 3:
            ln, no = struct.unpack_from('>II', b, p); p += 8
            name = b[off_strings + no:b.index(b'\0', off_strings + no)].decode()
            val = b[p:p + ln]; p = (p + ln + 3) & ~3
            if depth == 1: props[name] = val
        elif tok == 9: break
    return props, nodes


def show(v, kind):
    if v is None: return '-'
    if kind == 's': return ' | '.join(x.decode(errors='replace') for x in v.split(b'\0') if x)
    return ' '.join('0x%x' % x for x in struct.unpack('>%dI' % (len(v) // 4), v))


for f in sys.argv[1:]:
    d = open(f, 'rb').read(); print('==', f, len(d), 'bytes')
    for i, b in enumerate(blobs(d)):
        pr, n = root_props(b)
        print('  [%d] %d bytes nodes=%d model=%s | compatible=%s | msm-id=%s | board-id=%s | pmic-id=%s' % (
            i, len(b), n, show(pr.get('model'), 's'), show(pr.get('compatible'), 's')[:80], show(pr.get('qcom,msm-id'), 'i'),
            show(pr.get('qcom,board-id'), 'i'), show(pr.get('qcom,pmic-id'), 'i')[:40]))
