#!/usr/bin/env python3
"""Read-only EROFS picker (host side, no container): copy a few UNCOMPRESSED files/dirs out of an EROFS image by path,
reading only the blocks they use. Made for M3 Q3, where copying the 3.9 GB donor product.img into the Docker VM fails
(cp: Cannot allocate memory) while other projects' containers use most of its RAM.
Supports the flat layouts (FLAT_PLAIN, FLAT_INLINE) of files, dirs and symlinks; a compressed or chunk-based inode is
NOT decoded: it is reported in the manifest as skipped (never written half-read). Validate against fsck.erofs output.
Usage: erofs-pick.py <image> <out dir> <manifest.json> <path in image> [...]      (a dir path is copied recursively)
"""
import hashlib, json, os, struct, sys

img_p, out_d, man_p = sys.argv[1:4]
want = sys.argv[4:]
f = open(img_p, 'rb')


def rd(off, n):
    f.seek(off); b = f.read(n)
    if len(b) != n: raise IOError('short read at %d' % off)
    return b


sb = rd(1024, 128)
magic, = struct.unpack_from('<I', sb, 0)
if magic != 0xE0F5E1E2: sys.exit('not an EROFS image: magic %#x' % magic)
bits = sb[12]; BS = 1 << bits
root_nid, = struct.unpack_from('<H', sb, 14)
build_time, = struct.unpack_from('<Q', sb, 24)
meta, = struct.unpack_from('<I', sb, 40)
uuid = sb[48:64].hex()
incompat, = struct.unpack_from('<I', sb, 80)
LAYOUT = {0: 'FLAT_PLAIN', 1: 'COMPRESSED_FULL', 2: 'FLAT_INLINE', 3: 'COMPRESSED_COMPACT', 4: 'CHUNK_BASED'}


class Unsupported(Exception):
    pass


def inode(nid):
    pos = meta * BS + nid * 32
    h = rd(pos, 64)
    fmt, xcnt, mode = struct.unpack_from('<HHH', h, 0)
    ext = fmt & 1; layout = (fmt >> 1) & 7
    if ext:
        size, = struct.unpack_from('<Q', h, 8); isz = 64
    else:
        size, = struct.unpack_from('<I', h, 8); isz = 32
    iu, = struct.unpack_from('<I', h, 16)
    xsz = 0 if xcnt == 0 else 12 + 4 * (xcnt - 1)
    return {'nid': nid, 'mode': mode, 'size': size, 'layout': layout, 'blk': iu, 'tail': pos + isz + xsz}


def data(ino):
    lay, size = ino['layout'], ino['size']
    if lay == 0:
        return rd(ino['blk'] * BS, size) if size else b''
    if lay == 2:
        nblk = -(-size // BS)
        full = (nblk - 1) * BS if nblk else 0
        head = rd(ino['blk'] * BS, full) if full else b''
        return head + rd(ino['tail'], size - full)
    raise Unsupported(LAYOUT.get(lay, str(lay)))


def listdir(ino):
    d = data(ino); out = []
    for o in range(0, len(d), BS):
        blk = d[o:o + BS]
        _, off0 = struct.unpack_from('<QH', blk, 0)
        n = off0 // 12
        ents = [struct.unpack_from('<QHBB', blk, i * 12) for i in range(n)]
        for i, (nid, no, ft, _) in enumerate(ents):
            end = ents[i + 1][1] if i + 1 < n else len(blk)
            name = blk[no:end]
            if i + 1 == n: name = name.split(b'\0')[0]
            name = name.decode('utf-8', 'surrogateescape')
            if name not in ('.', '..'): out.append((name, nid))
    return out


def lookup(path):
    ino = inode(root_nid)
    for part in [p for p in path.split('/') if p]:
        if ino['mode'] & 0o170000 != 0o040000: return None
        hit = [nid for name, nid in listdir(ino) if name == part]
        if not hit: return None
        ino = inode(hit[0])
    return ino


man = {'tool': 'erofs-pick.py', 'image': img_p.replace('\\', '/'), 'imageSize': os.path.getsize(img_p), 'uuid': uuid,
       'buildTime': build_time, 'blockSize': BS, 'featureIncompat': hex(incompat), 'files': [], 'skipped': [], 'missing': []}


def copy(ino, rel):
    t = ino['mode'] & 0o170000
    dst = os.path.join(out_d, rel)
    try:
        if t == 0o040000:
            os.makedirs(dst, exist_ok=True)
            for name, nid in sorted(listdir(ino)): copy(inode(nid), rel + '/' + name)
        elif t == 0o100000:
            b = data(ino)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(b)
            man['files'].append({'path': rel, 'size': len(b), 'mode': oct(ino['mode'] & 0o7777),
                                 'layout': LAYOUT[ino['layout']], 'sha256': hashlib.sha256(b).hexdigest()})
        elif t == 0o120000:
            man['files'].append({'path': rel, 'symlink': data(ino).decode('utf-8', 'surrogateescape')})
    except Unsupported as e:
        man['skipped'].append({'path': rel, 'layout': str(e), 'size': ino['size']})


for w in want:
    ino = lookup(w)
    if ino is None: man['missing'].append(w); continue
    copy(ino, w.strip('/'))
json.dump(man, open(man_p, 'w'), indent=1)
print(json.dumps({'files': len(man['files']), 'skipped': len(man['skipped']), 'missing': man['missing'],
                  'uuid': uuid, 'blockSize': BS}))
