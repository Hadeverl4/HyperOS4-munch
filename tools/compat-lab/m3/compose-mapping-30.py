#!/usr/bin/env python3
"""M3 Q3 (K9 replacement): build the SELinux 30.0 mapping for an Android 17 system from OEM/AOSP-generated files only,
no KiProject input. Chain:  30.0 --(munch stock Android 14 mapping/30.0.cil)--> Android 14 types
                                 --(donor Android 17 mapping/34.0.cil)--> Android 17 types
For every (typeattributeset X_30_0 (T ...)) of the old file, each Android 14 member T is replaced by the members of
T_34_0 in the donor bridge file (the official successors of T in Android 17: same type, renamed or split types). A member
without a T_34_0 entry is kept if the Android 17 policy defines it, otherwise dropped (reported). Type stubs:
  - (type T) of the old file is dropped when the Android 17 policy defines T (avoid re-declaration), kept otherwise;
  - a successor declared only as a stub (type T) inside the donor 34.0.cil is re-declared here, because on a 30.0 vendor
    init loads 30.0.cil and never the 34.0 file.
(typeattribute X) statements are dropped when the Android 17 policy already declares X. Other statements are copied,
with plain identifiers mapped the same way. Deterministic, text-level CIL; compile with secilc-a17/init-compile.sh.
Second source (--also31 <donor 31.0.cil>): AOSP keeps every supported older mapping up to date when a type is split, but
Android 17 no longer ships 30.0. Its 31.0.cil holds the Android 17 successors of every Android 12 public type, including
splits made inside Android 14 that the 34.0 bridge cannot show (e.g. persist_debug_prop -> system_user_mode_emulation_prop).
For each X_30_0 the members of X_31_0 are added (union). Types split between 30.0 and 31.0 come from the old 30.0 file.
Third source, for the .compat.cil only (--compat31 <donor 31.0.compat.cil>): AOSP adds a compat rule to EVERY supported
older N.compat.cil when a new restriction lands (e.g. Android 17 forbids open() on /dev/ashmem and grants it back to old
vendors in 31.0.compat.cil). A 30.0 vendor is older than 31.0, so it needs all of them: statements of the donor
31.0.compat.cil that the old 30.0.compat.cil lacks are appended verbatim (deduplicated). Rules that only 33.0/34.0
compat files carry concern features of those newer vendors and are not taken.
Usage: compose-mapping-30.py [--also31 <donor 31.0.cil>] [--compat31 <donor 31.0.compat.cil>] <old 30.0[.compat].cil>
       <donor 34.0.cil> <out.cil> <report.json> <A17 policy cil> [...]
"""
import hashlib, json, re, sys

args = sys.argv[1:]
also31_p = compat31_p = None
while args and args[0] in ('--also31', '--compat31'):
    if args[0] == '--also31': also31_p = args[1]
    else: compat31_p = args[1]
    args = args[2:]
old_p, bridge_p, out_p, rep_p = args[:4]
pol_ps = args[4:]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def sexprs(txt):
    """top-level s-expressions as (text, parsed tree); comments dropped"""
    txt = re.sub(r';[^\n]*', '', txt)
    out, depth, start = [], 0, None
    for i, c in enumerate(txt):
        if c == '(':
            if depth == 0: start = i
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: out.append(txt[start:i + 1])
    return [(s, parse(s)) for s in out]


def parse(s):
    toks = re.findall(r'\(|\)|[^\s()]+', s)
    stack = [[]]
    for t in toks:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x):
    return '(' + ' '.join(dump(e) if isinstance(e, list) else e for e in x) + ')' if isinstance(x, list) else x


defined = set()
for p in pol_ps:
    for _, t in sexprs(open(p, encoding='utf-8', errors='replace').read()):
        if t and t[0] in ('type', 'typeattribute', 'typealias', 'attribute') and len(t) > 1 and isinstance(t[1], str):
            defined.add(t[1])

bridge, bridge_stubs = {}, set()
for _, t in sexprs(open(bridge_p, encoding='utf-8', errors='replace').read()):
    if t[0] == 'typeattributeset' and t[1].endswith('_34_0') and isinstance(t[2], list):
        bridge.setdefault(t[1][:-5], [])
        for m in t[2]:
            if isinstance(m, str) and m not in bridge[t[1][:-5]]: bridge[t[1][:-5]].append(m)
    elif t[0] == 'type':
        bridge_stubs.add(t[1])

also31, also31_stubs = {}, set()
if also31_p:
    for _, t in sexprs(open(also31_p, encoding='utf-8', errors='replace').read()):
        if t[0] == 'typeattributeset' and t[1].endswith('_31_0') and isinstance(t[2], list) and all(isinstance(m, str) for m in t[2]):
            also31.setdefault(t[1][:-5], [])
            for m in t[2]:
                if m not in also31[t[1][:-5]]: also31[t[1][:-5]].append(m)
        elif t[0] == 'type':
            also31_stubs.add(t[1])

rep = {'inputs': {'old': [old_p, sha(old_p)], 'bridge': [bridge_p, sha(bridge_p)], 'policy': [[p, sha(p)] for p in pol_ps],
                  'also31': [also31_p, sha(also31_p)] if also31_p else None}, 'addedFrom31': {},
       'definedTypesInA17Policy': len(defined), 'bridgeEntries': len(bridge), 'bridgeStubs': len(bridge_stubs),
       'membersMappedThroughBridge': 0, 'membersRenamedOrSplit': {}, 'membersKeptDefined': 0, 'membersDropped': {},
       'oldStubsDropped': [], 'oldStubsKept': [], 'stubsAddedFromBridge': [], 'typeattributeDropped': [], 'setsEmptied': [],
       'otherStatements': 0}
need_stub = set()


def succ(t, ctx):
    if t in bridge:
        rep['membersMappedThroughBridge'] += 1
        ms = bridge[t]
        if ms != [t]: rep['membersRenamedOrSplit'][t] = ms
        for m in ms:
            if m not in defined: need_stub.add(m)
        return ms
    if t in defined or t in old_stubs:
        rep['membersKeptDefined'] += 1
        return [t]
    rep['membersDropped'].setdefault(t, []).append(ctx)
    return []


stmts = sexprs(open(old_p, encoding='utf-8', errors='replace').read())
old_stubs = {t[1] for _, t in stmts if t[0] in ('type', 'typeattribute')}   # names this file declares itself
out = []
for s, t in stmts:
    k = t[0]
    if k == 'type':
        if t[1] in defined: rep['oldStubsDropped'].append(t[1])
        else: rep['oldStubsKept'].append(t[1]); out.append(dump(t))
    elif k == 'typeattribute':
        if t[1] in defined: rep['typeattributeDropped'].append(t[1])
        else: out.append(dump(t))
    elif (k == 'typeattributeset' and isinstance(t[2], list) and all(isinstance(m, str) for m in t[2])
          and t[2][:1] not in (['and'], ['or'], ['not'], ['xor'], ['all'])):      # plain member list, not a CIL expression
        ms = []
        for m in t[2]:
            for x in succ(m, t[1]):
                if x not in ms: ms.append(x)
        base = t[1][:-5] if t[1].endswith('_30_0') else None
        for x in also31.get(base, []) if base else []:
            if x in ms: continue
            if x in defined or x in old_stubs or x in also31_stubs or x in bridge_stubs:
                ms.append(x); rep['addedFrom31'].setdefault(t[1], []).append(x)
                if x not in defined and x not in old_stubs: need_stub.add(x)
        if ms: out.append(dump(['typeattributeset', t[1], ms]))
        else: rep['setsEmptied'].append(t[1])
    elif k == 'expandtypeattribute':
        out.append(dump(t))
    else:
        rep['otherStatements'] += 1

        def walk(x):
            if isinstance(x, list): return [walk(e) for e in x]
            if x in bridge and x not in defined and bridge[x] and len(bridge[x]) == 1: return bridge[x][0]
            return x
        out.append(dump(walk(t)))

if compat31_p:
    norm = lambda x: ' '.join(x.split())
    have = {norm(o) for o in out}
    rep['inputs']['compat31'] = [compat31_p, sha(compat31_p)]; rep['addedFromCompat31'] = []
    for _, t in sexprs(open(compat31_p, encoding='utf-8', errors='replace').read()):
        d = dump(t)
        if norm(d) not in have:
            have.add(norm(d)); out.append(d); rep['addedFromCompat31'].append(d)
stubs = sorted(s for s in need_stub if (s in bridge_stubs or s in also31_stubs) and s not in old_stubs and s not in defined)
rep['stubsAddedFromBridge'] = stubs
unresolved = sorted(s for s in need_stub if s not in bridge_stubs and s not in also31_stubs and s not in old_stubs and s not in defined)
rep['bridgeMembersUndefined'] = unresolved
hdr = [';; HyperOS4-munch M3 Q3: 30.0 mapping composed from munch stock Android 14 %s' % old_p.replace('\\', '/').split('/')[-1],
       ';; and donor Android 17 %s (compose-mapping-30.py; no KiProject input).' % bridge_p.replace('\\', '/').split('/')[-1]]
text = '\n'.join(hdr + ['(type %s)' % s for s in stubs] + out) + '\n'
open(out_p, 'w', newline='\n').write(text)
rep['output'] = [out_p, hashlib.sha256(text.encode()).hexdigest(), len(out) + len(stubs)]
rep['membersDroppedCount'] = len(rep['membersDropped'])
json.dump(rep, open(rep_p, 'w'), indent=1)
print(json.dumps({k: (v if not isinstance(v, (dict, list)) else len(v)) for k, v in rep.items() if k != 'inputs'}))
