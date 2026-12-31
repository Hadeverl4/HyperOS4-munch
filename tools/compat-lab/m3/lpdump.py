#!/usr/bin/env python3
"""M3 Q5: read the logical-partition (liblp) metadata of a RAW super image, read-only (no external tools).
Layout per AOSP system/core/fs_mgr/liblp/include/liblp/metadata_format.h:
  4096 B reserved | geometry (4096) | backup geometry (4096) | metadata slot copies (primary x N, backup x N)
Verifies the geometry, header and tables SHA256 checksums. Sector = 512 B.
Usage: lpdump.py <super.img> <out.json> [slot]
"""
import hashlib, json, struct, sys

img, out = sys.argv[1], sys.argv[2]
slot = int(sys.argv[3]) if len(sys.argv) > 3 else 0
f = open(img, 'rb')


def rd(off, n):
    f.seek(off); return f.read(n)


GEO = 4096
g = rd(GEO, 4096)
magic, gsize = struct.unpack_from('<II', g, 0)
if magic != 0x616C4467:
    sys.exit('no LP geometry magic at 4096 (not a raw super image?)')
gsum = g[8:40]
mmax, nslots, lbs = struct.unpack_from('<III', g, 40)
chk = bytearray(g[:gsize]); chk[8:40] = b'\0' * 32
geo_ok = hashlib.sha256(chk).digest() == gsum

base = GEO + 2 * 4096 + slot * mmax
h = rd(base, 256)
hm, major, minor, hsize = struct.unpack_from('<IHHI', h, 0)
if hm != 0x414C5030:
    sys.exit('no LP metadata header magic at slot %d' % slot)
hsum = h[12:44]
tsize, = struct.unpack_from('<I', h, 44)
tsum = h[48:80]
desc = [struct.unpack_from('<III', h, 80 + 12 * i) for i in range(4)]  # partitions, extents, groups, block_devices
flags = struct.unpack_from('<I', h, 128)[0] if hsize >= 132 else 0
hc = bytearray(h[:hsize]); hc[12:44] = b'\0' * 32
hdr_ok = hashlib.sha256(hc).digest() == hsum
tables = rd(base + hsize, tsize)
tab_ok = hashlib.sha256(tables).digest() == tsum


def table(i):
    off, n, esz = desc[i]
    return [tables[off + k * esz: off + (k + 1) * esz] for k in range(n)]


cstr = lambda b: b.split(b'\0')[0].decode()
groups = [{'name': cstr(e[:36]), 'flags': struct.unpack_from('<I', e, 36)[0],
           'maximumSize': struct.unpack_from('<Q', e, 40)[0]} for e in table(2)]
extents = [dict(zip(('numSectors', 'targetType', 'targetData', 'targetSource'), struct.unpack_from('<QIQI', e, 0)))
           for e in table(1)]
parts = []
for e in table(0):
    name = cstr(e[:36]); attr, first, num, gi = struct.unpack_from('<IIII', e, 36)
    ex = extents[first:first + num]
    size = sum(x['numSectors'] for x in ex) * 512
    parts.append({'name': name, 'attributes': attr, 'group': groups[gi]['name'], 'bytes': size,
                  'extents': [{'sectors': x['numSectors'], 'startSector': x['targetData'], 'type': x['targetType']}
                              for x in ex]})
bdevs = []
for e in table(3):
    fls, al, alo, sz = struct.unpack_from('<QIIQ', e, 0)
    bdevs.append({'firstLogicalSector': fls, 'alignment': al, 'alignmentOffset': alo, 'size': sz,
                  'name': cstr(e[24:60]), 'flags': struct.unpack_from('<I', e, 60)[0]})
used = {}
for p in parts:
    used[p['group']] = used.get(p['group'], 0) + p['bytes']
rep = {'image': img, 'slot': slot, 'geometry': {'metadataMaxSize': mmax, 'metadataSlotCount': nslots,
       'logicalBlockSize': lbs, 'checksumOk': geo_ok},
       'header': {'version': '%d.%d' % (major, minor), 'headerSize': hsize, 'flags': flags,
                  'headerChecksumOk': hdr_ok, 'tablesChecksumOk': tab_ok},
       'blockDevices': bdevs, 'groups': [dict(gr, usedBytes=used.get(gr['name'], 0)) for gr in groups],
       'partitions': parts}
json.dump(rep, open(out, 'w'), indent=1)
print('geometry ok=%s header ok=%s tables ok=%s version %d.%d slots %d' % (geo_ok, hdr_ok, tab_ok, major, minor, nslots))
for b in bdevs:
    print('blockdev %s size %d first_logical_sector %d' % (b['name'], b['size'], b['firstLogicalSector']))
for gr in rep['groups']:
    print('group %-28s max %14d used %14d' % (gr['name'], gr['maximumSize'], gr['usedBytes']))
for p in parts:
    print('  %-14s %-28s %14d  extents %d' % (p['name'], p['group'], p['bytes'], len(p['extents'])))
