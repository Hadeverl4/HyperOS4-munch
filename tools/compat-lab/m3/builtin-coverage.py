#!/usr/bin/env python3
"""Milestone 3 / P2 (read-only): does kernel v4 (Lineage style) contain the drivers that the 44 vendor modules provide?
For each vendor module, take the function symbols it DEFINES (from its ELF .symtab: global FUNC/OBJECT in .text/.data) and
count how many of them exist in kernel v4 System.map. Container hyperos4-apk:local (needs nothing but python3):
  /a/vendor_a.img (KiProject vendor; its modules are a 4.19.325 rebuild)  /k/System.map  /out
"""
import json, os, re, struct, subprocess, sys

d = '/tmp/ki'; os.makedirs(d, exist_ok=True)
subprocess.run(['fsck.erofs', '--extract=' + d, '/a/vendor_a.img'], capture_output=True)
smap = set()
for l in open('/k/System.map', errors='replace'):
    p = l.split()
    if len(p) >= 3: smap.add(p[2])


def defined_syms(path):
    b = open(path, 'rb').read()
    if b[:4] != b'\x7fELF' or b[4] != 2: return []
    shoff, = struct.unpack_from('<Q', b, 0x28); shentsize, shnum, shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    secs = [struct.unpack_from('<IIQQQQIIQQ', b, shoff + i * shentsize) for i in range(shnum)]
    out = []
    for s in secs:
        if s[1] != 2: continue           # SHT_SYMTAB
        strtab = secs[s[6]]; so = strtab[4]
        for i in range(s[5] // 24):
            name, info, other, shndx, val, size = struct.unpack_from('<IBBHQQ', b, s[4] + i * 24)
            bind, typ = info >> 4, info & 0xf
            if shndx == 0 or typ not in (1, 2) or bind not in (0, 1, 2): continue
            n = b[so + name:b.index(b'\0', so + name)].decode(errors='replace')
            if n and not n.startswith(('__', '.L', '$')) and not re.match(r'^(init_module|cleanup_module)$', n): out.append(n)
    return sorted(set(out))


rows = []
md = os.path.join(d, 'lib/modules')
for f in sorted(os.listdir(md)):
    if not f.endswith('.ko'): continue
    syms = defined_syms(os.path.join(md, f))
    hit = [s for s in syms if s in smap]
    rows.append({'module': f, 'definedSymbols': len(syms), 'inKernelV4': len(hit), 'ratio': round(len(hit) / len(syms), 3) if syms else None,
                 'missingSample': [s for s in syms if s not in smap][:8]})
json.dump(rows, open('/out/m3-builtin-coverage-v1.json', 'w'), indent=1)
for r in rows:
    print('%-28s defined %5d  in-kernel %5d  ratio %s  missing e.g. %s' % (r['module'], r['definedSymbols'], r['inKernelV4'], r['ratio'], ','.join(r['missingSample'][:3])[:70]))
