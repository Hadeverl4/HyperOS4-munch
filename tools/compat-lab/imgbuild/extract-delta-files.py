#!/usr/bin/env python3
"""Copy the files listed as "added" in a delta JSON out of an EROFS image (read-only on the image).
Container hyperos4-imgbuild:local, --network none: /w (work/compat-lab, ro), /o (output overlay dir)
Usage: extract-delta-files.py <image under /w> <delta json under /w>
"""
import json, os, shutil, subprocess, sys
img, delta = sys.argv[1:3]
d = json.load(open('/w/' + delta))
r = subprocess.run(['fsck.erofs', '--extract=/tmp/x', '/w/' + img], capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stdout[-800:] + r.stderr[-800:])
n = 0
for p in d['added']:
    s = '/tmp/x/' + p
    if os.path.isdir(s):
        continue
    t = '/o/' + p
    os.makedirs(os.path.dirname(t), exist_ok=True)
    shutil.copyfile(s, t)
    n += 1
print('copied', n)
