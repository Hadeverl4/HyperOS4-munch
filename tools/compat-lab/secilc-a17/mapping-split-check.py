#!/usr/bin/env python3
"""Diagnostic: split/renamed platform types and the 30.0 mapping.

The donor's official mapping/34.0.cil says, for each versioned attribute
B_34_0, which current platform types stand in for the Android 14 type B.
Members other than B itself are types that were split off or renamed after
Android 14. A vendor built against 30.0 that used type B needs those same
members in B_30_0, otherwise its rules silently stop covering them.
For each candidate 30.0.cil this lists (B, member) pairs where B_30_0 exists
in the candidate but does not contain the member. Text-level CIL analysis
only; not AOSP treble_sepolicy_tests, not a runtime result.
Usage: mapping-split-check.py <donor 34.0.cil> <label=30.0.cil>... <out.json>
"""
import json, re, sys

def sets(path, suffix):
    txt = open(path, encoding='utf-8', errors='replace').read()
    d = {}
    for m in re.finditer(r'\(typeattributeset\s+(\S+)\s+\(([^()]*)\)\)', txt):
        a = m.group(1)
        if a.endswith(suffix):
            d.setdefault(a[:-len(suffix)], set()).update(m.group(2).split())
    return d

ref = sets(sys.argv[1], '_34_0')
split = {b: sorted(t for t in ms if t != b) for b, ms in ref.items() if any(t != b for t in ms)}
res = {'officialSplitOrRenamedBases': len(split), 'officialSplitPairs': sum(len(v) for v in split.values()), 'candidates': {}}
for arg in sys.argv[2:-1]:
    label, path = arg.split('=', 1)
    cand = sets(path, '_30_0')
    missing = [(b, t) for b, ts in sorted(split.items()) if b in cand for t in ts if t not in cand[b]]
    absent_base = sorted(b for b in split if b not in cand)
    res['candidates'][label] = {'attributes': len(cand), 'missingPairs': len(missing),
                                'missing': [{'base': b, 'member': t} for b, t in missing],
                                'splitBasesWithout30Attribute': absent_base}
    print(label, 'attrs', len(cand), 'missing split pairs', len(missing), 'split bases without _30_0 attribute', len(absent_base))
print('official 34.0 split/renamed bases', len(split), 'pairs', res['officialSplitPairs'])
json.dump(res, open(sys.argv[-1], 'w', encoding='utf-8'), indent=1)
