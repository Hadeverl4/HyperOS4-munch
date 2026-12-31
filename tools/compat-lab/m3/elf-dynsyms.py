#!/usr/bin/env python3
"""Read-only: list NEEDED entries and dynamic symbols (defined/undefined, binding) of an ELF64 little-endian shared object.
usage: elf-dynsyms.py <file.so> [substring ...]   (substring filters symbol names)
"""
import struct, sys

f = sys.argv[1]; flt = sys.argv[2:]
d = open(f, 'rb').read()
if d[:4] != b'\x7fELF' or d[4] != 2: sys.exit('not ELF64')
shoff, = struct.unpack_from('<Q', d, 0x28)
shentsize, shnum, shstrndx = struct.unpack_from('<HHH', d, 0x3a)
secs = [struct.unpack_from('<IIQQQQIIQQ', d, shoff + i * shentsize) for i in range(shnum)]
def sec_bytes(s): return d[s[4]:s[4] + s[5]]
dynsym = next(s for s in secs if s[1] == 11)       # SHT_DYNSYM
dynstr = sec_bytes(secs[dynsym[6]])
def cstr(b, o): return b[o:b.index(b'\0', o)].decode('latin-1')
dyn = next((s for s in secs if s[1] == 6), None)    # SHT_DYNAMIC
if dyn:
    b = sec_bytes(dyn)
    for i in range(0, len(b), 16):
        tag, val = struct.unpack_from('<qQ', b, i)
        if tag == 1: print('NEEDED', cstr(dynstr, val))
        if tag == 0: break
b = sec_bytes(dynsym)
for i in range(0, len(b), 24):
    name, info, other, shndx, value, size = struct.unpack_from('<IBBHQQ', b, i)
    n = cstr(dynstr, name)
    if not n or (flt and not any(x in n for x in flt)): continue
    bind = {0: 'LOCAL', 1: 'GLOBAL', 2: 'WEAK'}.get(info >> 4, str(info >> 4))
    vis = other & 3
    print('%-5s %-6s %s %s' % ('UND' if shndx == 0 else 'DEF', bind, 'hidden' if vis == 2 else '', n))
