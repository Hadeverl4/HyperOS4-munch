#!/usr/bin/env python3
"""Patch the VNDK v30 libc++.so (arm64) to use libuw.so for the five unwinder accessors used by __gxx_personality_v0.
 - dynstr: _Unwind_{GetIP,GetLanguageSpecificData,GetRegionStart,SetGR,SetIP} of the UND imports -> _Umunch_* (same length)
 - versym of those imports -> 1 (global, no version requirement; libuw.so has no symbol versions)
 - DT_NEEDED "libdl.so" -> "libuw.so" (same length; libuw.so itself NEEDs libdl.so, so libdl stays in the load group)
Nothing else changes (sizes, offsets, relocations). usage: patch-vndk-libcxx.py <in libc++.so> <out libc++.so>
"""
import hashlib, struct, sys

src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
EXPECT = None   # set below after first audit (printed)
if d[:4] != b'\x7fELF' or d[4] != 2 or struct.unpack_from('<H', d, 18)[0] != 183: sys.exit('not an aarch64 ELF64')
shoff, = struct.unpack_from('<Q', d, 0x28)
shentsize, shnum, shstrndx = struct.unpack_from('<HHH', d, 0x3a)
secs = [struct.unpack_from('<IIQQQQIIQQ', d, shoff + i * shentsize) for i in range(shnum)]
dynsym = next(s for s in secs if s[1] == 11)
dynstr_off = secs[dynsym[6]][4]; dynstr_size = secs[dynsym[6]][5]
versym = next(s for s in secs if s[1] == 0x6fffffff)   # SHT_GNU_versym
dyn = next(s for s in secs if s[1] == 6)
def cstr(o):
    e = d.index(b'\0', dynstr_off + o); return bytes(d[dynstr_off + o:e])

names = [b'_Unwind_GetIP', b'_Unwind_GetLanguageSpecificData', b'_Unwind_GetRegionStart', b'_Unwind_SetGR', b'_Unwind_SetIP']
nsym = dynsym[5] // 24
refs = {}   # dynstr offset -> list of symbol indices referencing a string that overlaps
for i in range(nsym):
    st_name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', d, dynsym[4] + i * 24)
    refs.setdefault(st_name, []).append((i, shndx))
done = []
for n in names:
    hits = [(o, l) for o, l in refs.items() if cstr(o) == n]
    if len(hits) != 1 or len(hits[0][1]) != 1 or hits[0][1][0][1] != 0: sys.exit('unexpected symbol table use of %s: %s' % (n, hits))
    o, [(idx, _)] = hits[0]
    # no other symbol may point inside this string (suffix sharing)
    for o2 in refs:
        if o < o2 < o + len(n): sys.exit('string shared: %s' % n)
    new = b'_Umunch_' + n[len(b'_Unwind_'):]
    assert len(new) == len(n)
    d[dynstr_off + o:dynstr_off + o + len(n)] = new
    struct.pack_into('<H', d, versym[4] + idx * 2, 1)
    done.append((n.decode(), new.decode(), idx))
# DT_NEEDED libdl.so -> libuw.so
needed_hit = 0
for i in range(0, dyn[5], 16):
    tag, val = struct.unpack_from('<qQ', d, dyn[4] + i)
    if tag == 0: break
    if tag == 1 and cstr(val) == b'libdl.so':
        for o2 in refs:
            if val <= o2 < val + 8: sys.exit('libdl.so string shared with a symbol')
        d[dynstr_off + val:dynstr_off + val + 8] = b'libuw.so'; needed_hit += 1
if needed_hit != 1: sys.exit('DT_NEEDED libdl.so not found exactly once')
# verneed must not reference libdl.so
vn = next(s for s in secs if s[1] == 0x6ffffffe)
p = vn[4]
while True:
    ver, cnt, file_, aux, nxt = struct.unpack_from('<HHIII', d, p)
    if cstr(file_) in (b'libuw.so',): sys.exit('verneed references the renamed library')
    if not nxt: break
    p += nxt
open(dst, 'wb').write(d)
for a in done: print('renamed %s -> %s (sym %d, versym 1)' % a)
print('NEEDED libdl.so -> libuw.so')
print('in  sha256', hashlib.sha256(open(src, 'rb').read()).hexdigest())
print('out sha256', hashlib.sha256(d).hexdigest(), len(d), 'bytes')
