#!/usr/bin/env python3
"""Milestone 3 / P1 (read-only): for every camera file that differs between two vendor images, print size, ELF build-id,
and the strings that reveal origin (device codenames, version tags, build dates).
Container hyperos4-apk:local --network none: /a/vendor_a.img (KiProject)  /b/vendor_a.img (stock)  /out
"""
import json, os, re, subprocess, sys

roots = {}
for lab, img in (('ki', '/a/vendor_a.img'), ('stock', '/b/vendor_a.img')):
    d = '/tmp/' + lab; os.makedirs(d, exist_ok=True)
    subprocess.run(['fsck.erofs', '--extract=' + d, img], capture_output=True)
    roots[lab] = d
rep = json.load(open('/out/m3-vendor-compare-kiproject-vs-stock_os1015.json'))
targets = rep['camera']['differ'] + rep['camera']['onlyIn_kiproject']
CODENAMES = ['munch', 'alioth', 'haydn', 'venus', 'star', 'cmi', 'umi', 'thyme', 'apollo', 'lmi', 'odin', 'mona', 'zeus', 'cupid', 'ingres', 'diting',
             'thor', 'loki', 'mayfly', 'unicorn', 'zizhan', 'fuxi', 'nuwa', 'ishtar', 'marble', 'socrates', 'shennong', 'houji', 'aurora', 'manet',
             'vermeer', 'peridot', 'corot', 'duchamp', 'pudding', 'haotian', 'dada', 'goku', 'chenfeng', 'vili', 'renoir', 'agate', 'pissarro',
             'garnet', 'zircon', 'sapphire', 'ruby', 'redwood', 'mondrian', 'rembrandt', 'xaga', 'plato', 'yuechu', 'babylon', 'liuqin', 'pipa']


CODE_RE = re.compile(rb'(?<![a-z])(' + b'|'.join(c.encode() for c in CODENAMES) + rb')(?![a-z])')


def info(p):
    if not os.path.isfile(p): return None
    d = open(p, 'rb').read()
    bid = None
    m = re.search(rb'GNU\x00(.{20})', d, re.S)
    if m: bid = m.group(1).hex()
    strs = re.findall(rb'[\x20-\x7e]{5,}', d)
    low = d.lower(); names = sorted({x.decode() for x in CODE_RE.findall(low)})
    tags = sorted({s.decode() for s in strs if re.search(rb'(?i)(version|ver_|build|v\d+\.\d+\.\d+|20[12]\d[01]\d[0-3]\d)', s) and len(s) < 90})[:12]
    return {'bytes': len(d), 'buildId': bid, 'codenames': names, 'tags': tags}


out = {}
for rel in targets:
    out[rel] = {lab: info(os.path.join(r, rel)) for lab, r in roots.items()}
json.dump(out, open('/out/m3-camera-origin-v1.json', 'w'), indent=1)
for rel, v in out.items():
    k, s = v['ki'], v['stock']
    print('%-70s ki=%s %s | stock=%s %s' % (rel[-70:], k and k['bytes'], k and ','.join(k['codenames']), s and s['bytes'], s and ','.join(s['codenames'])))
