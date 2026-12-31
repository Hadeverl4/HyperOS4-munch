#!/usr/bin/env python3
"""Read-only: list the dex strings containing any of the given needles, per jar/apk and dex.
usage: scan-dex-strings.py <needle,needle,...> <dir-or-file> [...]
Parses the dex string table (MUTF-8 treated as latin-1) so whole strings are printed, not raw byte neighbourhoods.
"""
import os, struct, sys, zipfile

def dex_strings(d):
    if d[:3] != b'dex': return
    n, off = struct.unpack_from('<II', d, 0x38)
    for i in range(n):
        p = struct.unpack_from('<I', d, off + 4 * i)[0]
        while d[p] & 0x80: p += 1          # uleb128 utf16 length
        p += 1
        e = d.index(b'\0', p)
        yield d[p:e]

def files(args):
    for a in args:
        if os.path.isfile(a): yield a
        else:
            for dp, _, fns in os.walk(a):
                for f in sorted(fns):
                    if f.endswith(('.jar', '.apk')): yield os.path.join(dp, f)

needles = [x.encode() for x in sys.argv[1].split(',')]
for f in files(sys.argv[2:]):
    try: z = zipfile.ZipFile(f)
    except Exception: continue
    for n in z.namelist():
        if not (n.startswith('classes') and n.endswith('.dex')): continue
        d = z.read(n)
        if not any(x in d for x in needles): continue
        for s in dex_strings(d):
            if any(x in s for x in needles):
                print('%s!%s\t%s' % (f, n, s.decode('latin-1')[:200]))
