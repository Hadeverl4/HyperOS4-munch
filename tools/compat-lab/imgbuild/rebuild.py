#!/usr/bin/env python3
"""Rebuild a donor EROFS partition image with a small file overlay — PC TEST IMAGE, NOT FOR FLASHING.

Runs as root inside hyperos4-imgbuild:local (--network none, --cap-add SYS_ADMIN
so security.* xattrs can be restored on the container filesystem):
  /img/<src>.img (ro)   original donor image
  /overlay (ro)         files to add/replace, laid out relative to the image root
  /out (rw)             <name>.img, <name>.manifest-before.json, <name>.manifest-after.json, <name>.report.json
Usage: rebuild.py <name> <src image> <uuid> [--ref <overlay path>=<existing sibling path>]...

Method: fsck.erofs --extract (owner, perms, xattrs preserved) -> record every
inode -> copy overlay files (root:root 0644, security.selinux copied from the
named existing sibling) -> mkfs.erofs (lz4hc, 4 KiB blocks, fixed timestamp,
original UUID, no features beyond what the stock munch images use) ->
fsck.erofs -> re-extract and record again -> diff. Any difference outside the
overlay paths fails the build.
"""
import hashlib, json, os, shutil, stat, subprocess, sys

name, src, uuid = sys.argv[1:4]
refs = dict(a.split('=', 1) for a in sys.argv[5::2]) if len(sys.argv) > 4 else {}
W = '/b/' + name
TS = '1230768000'  # 2009-01-01, as in the original images


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1500:]))
    return r.stdout + r.stderr


def manifest(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        for n in dns + fns + ['.']:
            p = os.path.normpath(os.path.join(dp, n))
            if n == '.' and p != os.path.normpath(root):
                continue
            st = os.lstat(p)
            rel = os.path.relpath(p, root)
            e = {'mode': oct(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid}
            xa = {}
            for k in sorted(os.listxattr(p, follow_symlinks=False)):
                xa[k] = os.getxattr(p, k, follow_symlinks=False).hex()
            e['xattr'] = xa
            if stat.S_ISREG(st.st_mode):
                h = hashlib.sha256()
                with open(p, 'rb') as f:
                    for b in iter(lambda: f.read(1 << 20), b''):
                        h.update(b)
                e['size'] = st.st_size; e['sha256'] = h.hexdigest()
            elif stat.S_ISLNK(st.st_mode):
                e['link'] = os.readlink(p)
            out[rel] = e
    return out


shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
run('fsck.erofs', '--extract=' + W + '/root', '--xattrs', '--preserve', src)
before = manifest(W + '/root')
labelled = sum(1 for e in before.values() if 'security.selinux' in e['xattr'])
if labelled < len(before) * 0.99:
    sys.exit('xattrs were not restored on extraction: %d of %d inodes labelled' % (labelled, len(before)))

overlay = []
for dp, _, fns in os.walk('/overlay'):
    for n in fns:
        s = os.path.join(dp, n); rel = os.path.relpath(s, '/overlay')
        d = os.path.join(W, 'root', rel)
        existed = os.path.lexists(d)
        ref = d if existed else os.path.join(W, 'root', refs.get(rel, ''))
        if not existed and rel not in refs:
            sys.exit('new overlay file needs --ref for its SELinux label: ' + rel)
        rst = os.lstat(ref)
        label = os.getxattr(ref, 'security.selinux')
        if not os.path.isdir(os.path.dirname(d)):
            sys.exit('overlay target directory does not exist in the image: ' + rel)
        if existed:
            os.remove(d)
        shutil.copyfile(s, d)
        os.chown(d, rst.st_uid, rst.st_gid); os.chmod(d, stat.S_IMODE(rst.st_mode))
        os.setxattr(d, 'security.selinux', label)
        os.utime(d, (int(TS), int(TS)))
        overlay.append({'path': rel, 'replaced': existed, 'labelFrom': os.path.relpath(ref, W + '/root'),
                        'selinux': label.rstrip(b'\0').decode(), 'sha256': hashlib.sha256(open(s, 'rb').read()).hexdigest()})

out_img = '/out/%s.img' % name
if os.path.exists(out_img):
    sys.exit('refuse to overwrite ' + out_img)
log = run('mkfs.erofs', '-zlz4hc', '-b4096', '-T', TS, '-U', uuid, '-E', '^xattr-name-filter', out_img, W + '/root')
run('fsck.erofs', out_img)
run('fsck.erofs', '--extract=' + W + '/re', '--xattrs', '--preserve', out_img)
after = manifest(W + '/re')

ov = {o['path'] for o in overlay}
# parent directories of overlay files may legitimately change mtime only (not recorded) - nothing else
diff = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p) and p not in ov)
missing_ov = sorted(p for p in ov if p not in after or after[p].get('sha256') != next(o['sha256'] for o in overlay if o['path'] == p))
feat = run('dump.erofs', '-s', out_img)
rep = {'name': name, 'status': 'PC_TEST_IMAGE_NOT_FOR_FLASHING', 'source': src,
       'sourceSha256': hashlib.sha256(open(src, 'rb').read()).hexdigest(), 'sourceBytes': os.path.getsize(src),
       'outputBytes': os.path.getsize(out_img), 'outputSha256': hashlib.sha256(open(out_img, 'rb').read()).hexdigest(),
       'inodesBefore': len(before), 'inodesAfter': len(after), 'overlay': overlay,
       'unexpectedDifferences': diff[:50], 'unexpectedDifferenceCount': len(diff), 'overlayNotApplied': missing_ov,
       'features': [l.strip() for l in feat.splitlines() if 'features' in l or 'blocksize' in l or 'UUID' in l],
       'mkfs': 'mkfs.erofs -zlz4hc -b4096 -T %s -U %s -E ^xattr-name-filter' % (TS, uuid),
       'mkfsVersion': run('mkfs.erofs', '--version').strip().splitlines()[0]}
json.dump(before, open('/out/%s.manifest-before.json' % name, 'w'), indent=0, sort_keys=True)
json.dump(after, open('/out/%s.manifest-after.json' % name, 'w'), indent=0, sort_keys=True)
json.dump(rep, open('/out/%s.report.json' % name, 'w'), indent=1)
print(json.dumps({k: rep[k] for k in ('name', 'sourceBytes', 'outputBytes', 'inodesBefore', 'inodesAfter', 'unexpectedDifferenceCount', 'overlayNotApplied', 'features')}, indent=1))
if diff or missing_ov:
    sys.exit('BUILD REJECTED: differences outside the overlay or overlay not applied')
print('OK ' + name)
