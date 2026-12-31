#!/usr/bin/env python3
"""M3 Q3 (read-only): kernel-module loading in the STOCK munch vendor vs the built-in kernel v6.
  1. every module load command in vendor/odm init files and shell scripts (insmod, modprobe, exec ... insmod/modprobe,
     modules.load lists) with file:line, plus the properties those steps set or wait for (so removing a load step
     cannot leave a trigger that never fires);
  2. for every vendor .ko: modinfo (name, vermagic, depends) and how many of the symbols it DEFINES exist in the kernel
     System.map (built-in coverage, same method as builtin-coverage.py, minus compiler-made names with a '.' or _note_N);
Usage: q3-vendor-modules.py <stock vendor dir> <stock odm dir> <kernel System.map> <out.json>
"""
import json, os, re, struct, sys

V, O, SMAP, OUT = sys.argv[1:5]
smap = set()
for l in open(SMAP, errors='replace'):
    p = l.split()
    if len(p) >= 3: smap.add(p[2].split('.')[0] if '.cfi' in p[2] else p[2])


def modinfo(b):
    if b[:4] != b'\x7fELF': return {}
    shoff, = struct.unpack_from('<Q', b, 0x28); shentsize, shnum, shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    secs = [struct.unpack_from('<IIQQQQIIQQ', b, shoff + i * shentsize) for i in range(shnum)]
    so = secs[shstrndx][4]
    for s in secs:
        name = b[so + s[0]:b.index(b'\0', so + s[0])]
        if name == b'.modinfo':
            info = {}
            for kv in b[s[4]:s[4] + s[5]].split(b'\0'):
                if b'=' in kv:
                    k, v = kv.decode(errors='replace').split('=', 1); info.setdefault(k, v)
            return info
    return {}


def defined_syms(b):
    if b[:4] != b'\x7fELF' or b[4] != 2: return []
    shoff, = struct.unpack_from('<Q', b, 0x28); shentsize, shnum, _ = struct.unpack_from('<HHH', b, 0x3a)
    secs = [struct.unpack_from('<IIQQQQIIQQ', b, shoff + i * shentsize) for i in range(shnum)]
    out = []
    for s in secs:
        if s[1] != 2: continue
        so = secs[s[6]][4]
        for i in range(s[5] // 24):
            name, info, other, shndx, val, size = struct.unpack_from('<IBBHQQ', b, s[4] + i * 24)
            if shndx == 0 or (info & 0xf) not in (1, 2) or (info >> 4) not in (0, 1, 2): continue
            n = b[so + name:b.index(b'\0', so + name)].decode(errors='replace')
            # compiler-made names (foo.descriptor.51, .compoundliteral.N, _note_6) never match System.map 1:1: skip them
            if (n and '.' not in n and not re.match(r'_note_\d+$', n) and not n.startswith(('__', '$'))
                    and n not in ('init_module', 'cleanup_module')): out.append(n)
    return sorted(set(out))


LOAD = re.compile(r'\b(insmod|modprobe|rmmod)\b')
PROP = re.compile(r'\b(setprop|property:)\s*([\w.\-]+)')
loads, props = [], {}
for root_dir, part in ((V, 'vendor'), (O, 'odm')):
    for dp, _, fns in os.walk(root_dir):
        for f in fns:
            if not (f.endswith(('.rc', '.sh')) or f in ('modules.load', 'modules.blocklist')): continue
            p = os.path.join(dp, f); rel = part + '/' + os.path.relpath(p, root_dir).replace('\\', '/')
            lines = open(p, encoding='utf-8', errors='replace').read().split('\n')
            for i, l in enumerate(lines, 1):
                s = l.strip()
                if s.startswith('#'): continue
                if LOAD.search(s) or f in ('modules.load',):
                    if s: loads.append({'file': rel, 'line': i, 'text': s[:220]})
                for m in PROP.finditer(s):
                    if re.search(r'module|ko\b|insmod|modprobe|load', m.group(2), re.I):
                        props.setdefault(m.group(2), []).append({'file': rel, 'line': i, 'text': s[:200]})
mods = []
md = os.path.join(V, 'lib/modules')
for f in sorted(os.listdir(md)) if os.path.isdir(md) else []:
    if not f.endswith('.ko'): continue
    b = open(os.path.join(md, f), 'rb').read()
    mi, syms = modinfo(b), defined_syms(b)
    hit = [s for s in syms if s in smap]
    mods.append({'module': f, 'name': mi.get('name'), 'vermagic': mi.get('vermagic'), 'depends': mi.get('depends'),
                 'description': mi.get('description'), 'definedSymbols': len(syms), 'inKernel': len(hit),
                 'ratio': round(len(hit) / len(syms), 3) if syms else None, 'missingSample': [s for s in syms if s not in smap][:6]})
rep = {'tool': 'q3-vendor-modules.py', 'systemMap': SMAP, 'loadCommands': loads, 'moduleProps': props, 'modules': mods,
       'summary': {'loadCommands': len(loads), 'files': sorted({l['file'] for l in loads}), 'modules': len(mods),
                   'covered>=0.9': [m['module'] for m in mods if m['ratio'] is not None and m['ratio'] >= 0.9],
                   'partial': [m['module'] for m in mods if m['ratio'] is not None and 0.2 <= m['ratio'] < 0.9],
                   'notCovered<0.2': [m['module'] for m in mods if m['ratio'] is None or m['ratio'] < 0.2]}}
json.dump(rep, open(OUT, 'w'), indent=1)
print(json.dumps(rep['summary'], indent=1))
for k, v in props.items(): print('PROP', k, [x['file'] + ':' + str(x['line']) for x in v][:6])
