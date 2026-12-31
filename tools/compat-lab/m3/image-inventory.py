#!/usr/bin/env python3
"""M3 Q4: per-file SHA256 inventory of partition images (read-only), for the Q-K gate.

Runs in hyperos4-elf-lab:local (fsck.erofs, debugfs, python3), --network none. Mounts:
  /img (ro) directory holding the images     /o (rw) output directory
Usage: image-inventory.py <image file>=<label> [...]
Images are handled one at a time: sequential dd copy into the container (random reads on the Windows bind mount
are slow), extract (EROFS: fsck.erofs --extract; ext4: debugfs rdump), hash every regular file, delete the copy.
Output /o/<label>.json: {"image", "imageSha256", "imageBytes", "fs", "files": {path: [sha256, size]},
                         "links": {path: target}, "dirs": n}
"""
import hashlib, json, os, shutil, stat, subprocess, sys

W = '/w'


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1500:]))
    return r.stdout + r.stderr


def fstype(img):
    with open(img, 'rb') as f:
        f.seek(1024); m = f.read(4)
        f.seek(1080); e = f.read(2)
    if m == b'\xe2\xe1\xf5\xe0':
        return 'erofs'
    if e == b'\x53\xef':
        return 'ext4'
    return 'unknown'


def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


for arg in sys.argv[1:]:
    name, label = arg.split('=', 1)
    if '/' in name or '..' in name or '/' in label:
        sys.exit('unsafe argument: ' + arg)
    shutil.rmtree(W, ignore_errors=True)
    os.makedirs(W)
    local = W + '/src.img'
    run('dd', 'if=/img/' + name, 'of=' + local, 'bs=4M', 'status=none')
    fs = fstype(local)
    root = W + '/root'
    if fs == 'erofs':
        run('fsck.erofs', '--extract=' + root, local)
    elif fs == 'ext4':
        os.makedirs(root)
        run('debugfs', '-R', 'rdump / ' + root, local)
    else:
        sys.exit('unknown filesystem: ' + name)
    files, links, dirs = {}, {}, 0
    for dp, dns, fns in os.walk(root):
        for n in dns + fns:
            p = os.path.join(dp, n); rel = os.path.relpath(p, root)
            st = os.lstat(p)
            if stat.S_ISLNK(st.st_mode):
                links[rel] = os.readlink(p)
            elif stat.S_ISDIR(st.st_mode):
                dirs += 1
            elif stat.S_ISREG(st.st_mode):
                files[rel] = [sha_file(p), st.st_size]
    out = {'image': name, 'imageSha256': sha_file(local), 'imageBytes': os.path.getsize(local), 'fs': fs,
           'files': files, 'links': links, 'dirs': dirs}
    json.dump(out, open('/o/%s.json' % label, 'w'), indent=0, sort_keys=True)
    print(json.dumps({'label': label, 'fs': fs, 'files': len(files), 'links': len(links), 'dirs': dirs,
                      'imageSha256': out['imageSha256']}))
    shutil.rmtree(W, ignore_errors=True)
print('INVENTORY_DONE')
