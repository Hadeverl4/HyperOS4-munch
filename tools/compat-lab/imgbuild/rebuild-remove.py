#!/usr/bin/env python3
"""Rebuild an EROFS partition image with whole directories REMOVED (debloat) and an optional file overlay (/overlay; new files need <path>=<sibling> for their SELinux label) — PC TEST IMAGE, NOT FOR FLASHING.

Runs as root inside hyperos4-imgbuild:local (--network none, --cap-add SYS_ADMIN
so security.* xattrs can be restored on the container filesystem):
  /img/<src>.img (ro)   original donor image
  /overlay (ro)         files to add/replace, laid out relative to the image root
  /out (rw)             <name>.img, <name>.manifest-before.json, <name>.manifest-after.json, <name>.report.json
Usage: rebuild-remove.py <name> <src image> <uuid> [<dir or file to remove, relative to image root>]... [<new overlay file>=<existing sibling file>]...

Method: fsck.erofs --extract (owner, perms, xattrs preserved) -> record every
inode -> copy overlay files (root:root 0644, security.selinux copied from the
named existing sibling) -> mkfs.erofs (lz4hc, 4 KiB blocks, fixed timestamp,
original UUID, no features beyond what the stock munch images use) ->
fsck.erofs -> re-extract and record again -> diff. Any difference outside the
overlay paths fails the build.
"""
import hashlib, json, os, shutil, stat, subprocess, sys

name, src, uuid = sys.argv[1:4]
rest = sys.argv[4:]
removes = [x for x in rest if '=' not in x]
refs = dict(x.split('=', 1) for x in rest if '=' in x)  # new overlay file = existing sibling file (label/owner/mode source)
for r in removes:
    if not r or r.startswith('/') or '..' in r.split('/') or r.count('/') < 1:
        sys.exit('unsafe removal path: ' + r)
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

removed = []
for r in removes:
    t = os.path.join(W, 'root', r)
    if os.path.islink(t) or not os.path.lexists(t):
        sys.exit('removal target missing or a symlink: ' + r)
    if os.path.isdir(t):
        n = sum(len(fs) + len(ds) for _, ds, fs in os.walk(t)) + 1
        shutil.rmtree(t)
    else:
        n = 1; os.remove(t)
    removed.append({'path': r, 'inodes': n})

overlay = []; newdirs = []
for dp, _, fns in os.walk('/overlay') if os.path.isdir('/overlay') else []:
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
            # one new directory level, metadata copied from the reference file's own directory
            pd = os.path.dirname(d); rd = os.path.dirname(ref)
            if existed or not os.path.isdir(os.path.dirname(pd)):
                sys.exit('overlay target directory does not exist in the image: ' + rel)
            os.mkdir(pd); dst = os.lstat(rd)
            os.chown(pd, dst.st_uid, dst.st_gid); os.chmod(pd, stat.S_IMODE(dst.st_mode))
            os.setxattr(pd, 'security.selinux', os.getxattr(rd, 'security.selinux')); os.utime(pd, (int(TS), int(TS)))
            newdirs.append(os.path.relpath(pd, W + '/root'))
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
gone = lambda p: any(p == r or p.startswith(r + '/') for r in removes)
diff = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p) and p not in ov and p not in newdirs and not (gone(p) and p not in after))
still = sorted(p for p in after if gone(p))
if still:
    sys.exit('BUILD REJECTED: removed paths still present: %s' % still[:5])
if len(before) - len(after) + sum(1 for o in overlay if not o['replaced']) + len(newdirs) != sum(r['inodes'] for r in removed):
    sys.exit('BUILD REJECTED: inode count does not match the removal list')
missing_ov = sorted(p for p in ov if p not in after or after[p].get('sha256') != next(o['sha256'] for o in overlay if o['path'] == p))
feat = run('dump.erofs', '-s', out_img)
rep = {'name': name, 'status': 'PC_TEST_IMAGE_NOT_FOR_FLASHING', 'source': src,
       'sourceSha256': hashlib.sha256(open(src, 'rb').read()).hexdigest(), 'sourceBytes': os.path.getsize(src),
       'outputBytes': os.path.getsize(out_img), 'outputSha256': hashlib.sha256(open(out_img, 'rb').read()).hexdigest(),
       'inodesBefore': len(before), 'inodesAfter': len(after), 'overlay': overlay, 'newDirectories': newdirs, 'removed': removed,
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
