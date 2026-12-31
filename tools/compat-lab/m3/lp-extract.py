#!/usr/bin/env python3
"""M3 Q5: copy (or only hash) one logical partition out of a RAW super image, read-only on the super image.
Uses the extent list written by lpdump.py (linear extents only: targetType 0, startSector = physical 512-B sector).
Usage: lp-extract.py <super.img> <lpdump.json> <partition> <out.img | ->     ('-' = hash only, nothing written)
Prints: partition, bytes, sha256.
"""
import hashlib, json, os, sys

img, dump, name, out = sys.argv[1:5]
d = json.load(open(dump))
p = [x for x in d['partitions'] if x['name'] == name]
if not p:
    sys.exit('partition %s not in %s' % (name, dump))
p = p[0]
if any(e['type'] != 0 for e in p['extents']):
    sys.exit('non-linear extent in %s' % name)
if out != '-' and os.path.exists(out):
    sys.exit('refusing to overwrite %s' % out)
h = hashlib.sha256()
total = 0
w = open(out, 'wb') if out != '-' else None
with open(img, 'rb') as f:
    for e in p['extents']:
        f.seek(e['startSector'] * 512)
        left = e['sectors'] * 512
        while left:
            b = f.read(min(left, 1 << 22))
            if not b:
                sys.exit('short read in %s' % name)
            h.update(b)
            if w:
                w.write(b)
            left -= len(b); total += len(b)
if w:
    w.close()
if total != p['bytes']:
    sys.exit('size mismatch %d != %d' % (total, p['bytes']))
print('%s %d %s' % (name, total, h.hexdigest()))
