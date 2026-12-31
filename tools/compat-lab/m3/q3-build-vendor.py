#!/usr/bin/env python3
"""M3 Q3: rebuild the STOCK munch vendor EROFS image with a small, listed set of changes — PC TEST IMAGE, NOT FOR FLASHING.
Same method and checks as tools/compat-lab/imgbuild/rebuild-remove.py (fsck.erofs --extract with xattrs -> manifest ->
changes -> mkfs.erofs lz4hc 4 KiB, fixed timestamp, original UUID -> fsck -> re-extract -> manifest diff; any difference
outside the declared changes rejects the build), plus one thing rebuild*.py cannot do: add a SYMLINK.

Runs as root in hyperos4-imgbuild:local (--network none, --cap-add SYS_ADMIN). Mounts:
  /img (ro) source image dir     /overlay (ro) regular files to add/replace, laid out from the image root     /out (rw)
Usage: q3-build-vendor.py <name> <src image> <uuid> [arg]...
  <path>=<sibling>                  new overlay file: owner, mode and SELinux label copied from <sibling> (existing file)
  link:<path>=<target>@<sibling>    new symlink <path> -> <target>; owner and label copied from <sibling> (existing symlink)
  rm:<path>                         remove a file or directory (not a symlink)
An overlay file whose path already exists replaces it and keeps that file's owner, mode and label.
"""
import hashlib, json, os, shutil, stat, subprocess, sys

name, src, uuid = sys.argv[1:4]
refs, links, removes = {}, [], []
for a in sys.argv[4:]:
    if a.startswith('link:'):
        p, rest = a[5:].split('=', 1); tgt, sib = rest.rsplit('@', 1); links.append((p, tgt, sib))
    elif a.startswith('rm:'):
        removes.append(a[3:])
    else:
        p, sib = a.split('=', 1); refs[p] = sib
for r in removes + [l[0] for l in links] + list(refs):
    if not r or r.startswith('/') or '..' in r.split('/'):
        sys.exit('unsafe path: ' + r)
W = '/b/' + name
TS = '1230768000'  # 2009-01-01, as in the original images
LBL = 'security.selinux'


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
            e = {'mode': oct(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
                 'xattr': {k: os.getxattr(p, k, follow_symlinks=False).hex()
                           for k in sorted(os.listxattr(p, follow_symlinks=False))}}
            if stat.S_ISREG(st.st_mode):
                h = hashlib.sha256()
                with open(p, 'rb') as f:
                    for b in iter(lambda: f.read(1 << 20), b''):
                        h.update(b)
                e['size'] = st.st_size; e['sha256'] = h.hexdigest()
            elif stat.S_ISLNK(st.st_mode):
                e['link'] = os.readlink(p)
            out[os.path.relpath(p, root)] = e
    return out


shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
R = W + '/root'
LOCAL = W + '/src.img'   # sequential copy first: random reads on the Windows bind mount are very slow
run('dd', 'if=' + src, 'of=' + LOCAL, 'bs=4M', 'status=none')
run('fsck.erofs', '--extract=' + R, '--xattrs', '--preserve', LOCAL)
before = manifest(R)
labelled = sum(1 for e in before.values() if LBL in e['xattr'])
if labelled < len(before) * 0.99:
    sys.exit('xattrs were not restored on extraction: %d of %d inodes labelled' % (labelled, len(before)))

removed = []
for r in removes:
    t = os.path.join(R, r)
    if os.path.islink(t) or not os.path.lexists(t):
        sys.exit('removal target missing or a symlink: ' + r)
    if os.path.isdir(t):
        n = sum(len(fs) + len(ds) for _, ds, fs in os.walk(t)) + 1; shutil.rmtree(t)
    else:
        n = 1; os.remove(t)
    removed.append({'path': r, 'inodes': n})

changes = []
for dp, _, fns in os.walk('/overlay') if os.path.isdir('/overlay') else []:
    for n in fns:
        s = os.path.join(dp, n); rel = os.path.relpath(s, '/overlay')
        d = os.path.join(R, rel)
        existed = os.path.lexists(d)
        if existed and os.path.islink(d):
            sys.exit('overlay would replace a symlink: ' + rel)
        if not existed and rel not in refs:
            sys.exit('new overlay file needs <path>=<sibling> for its owner/mode/label: ' + rel)
        ref = d if existed else os.path.join(R, refs[rel])
        if not os.path.isfile(ref) or os.path.islink(ref):
            sys.exit('label source must be an existing regular file: ' + os.path.relpath(ref, R))
        if not os.path.isdir(os.path.dirname(d)):
            sys.exit('overlay target directory does not exist in the image: ' + rel)
        rst = os.lstat(ref); label = os.getxattr(ref, LBL, follow_symlinks=False)
        if existed:
            os.remove(d)
        shutil.copyfile(s, d)
        os.chown(d, rst.st_uid, rst.st_gid); os.chmod(d, stat.S_IMODE(rst.st_mode))
        os.setxattr(d, LBL, label); os.utime(d, (int(TS), int(TS)))
        changes.append({'kind': 'file', 'path': rel, 'replaced': existed, 'labelFrom': os.path.relpath(ref, R),
                        'selinux': label.rstrip(b'\0').decode(), 'sha256': hashlib.sha256(open(s, 'rb').read()).hexdigest()})
for p, tgt, sib in links:
    d = os.path.join(R, p); ref = os.path.join(R, sib)
    if os.path.lexists(d):
        sys.exit('symlink path already exists: ' + p)
    if not os.path.islink(ref):
        sys.exit('label source for a symlink must be an existing symlink: ' + sib)
    if not os.path.isdir(os.path.dirname(d)):
        sys.exit('symlink directory does not exist in the image: ' + p)
    rst = os.lstat(ref); label = os.getxattr(ref, LBL, follow_symlinks=False)
    os.symlink(tgt, d)
    os.chown(d, rst.st_uid, rst.st_gid, follow_symlinks=False)
    os.setxattr(d, LBL, label, follow_symlinks=False)
    os.utime(d, (int(TS), int(TS)), follow_symlinks=False)
    changes.append({'kind': 'symlink', 'path': p, 'target': tgt, 'labelFrom': sib, 'selinux': label.rstrip(b'\0').decode()})

out_img = '/out/%s.img' % name
if os.path.exists(out_img):
    sys.exit('refuse to overwrite ' + out_img)
run('mkfs.erofs', '-zlz4hc', '-b4096', '-T', TS, '-U', uuid, '-E', '^xattr-name-filter', out_img, R)
run('fsck.erofs', out_img)
run('fsck.erofs', '--extract=' + W + '/re', '--xattrs', '--preserve', out_img)
after = manifest(W + '/re')

ch = {c['path'] for c in changes}
gone = lambda p: any(p == r or p.startswith(r + '/') for r in removes)
diff = sorted(p for p in set(before) | set(after)
              if before.get(p) != after.get(p) and p not in ch and not (gone(p) and p not in after))
still = sorted(p for p in after if gone(p))
added = sum(1 for c in changes if not c.get('replaced'))
count_ok = len(before) - sum(r['inodes'] for r in removed) + added == len(after)
bad = []
for c in changes:
    a = after.get(c['path'])
    if a is None: bad.append(c['path']); continue
    if c['kind'] == 'file' and a.get('sha256') != c['sha256']: bad.append(c['path'])
    if c['kind'] == 'symlink' and a.get('link') != c['target']: bad.append(c['path'])
    if a['xattr'].get(LBL) != (c['selinux'].encode() + b'\0').hex() and a['xattr'].get(LBL) != c['selinux'].encode().hex():
        bad.append(c['path'] + ' (label)')
feat = run('dump.erofs', '-s', out_img)
rep = {'name': name, 'status': 'PC_TEST_IMAGE_NOT_FOR_FLASHING', 'tool': 'q3-build-vendor.py', 'source': src,
       'sourceSha256': hashlib.sha256(open(LOCAL, 'rb').read()).hexdigest(), 'sourceBytes': os.path.getsize(LOCAL),
       'outputBytes': os.path.getsize(out_img), 'outputSha256': hashlib.sha256(open(out_img, 'rb').read()).hexdigest(),
       'inodesBefore': len(before), 'inodesAfter': len(after), 'inodeCountOk': count_ok, 'changes': changes,
       'removed': removed, 'unexpectedDifferences': diff[:50], 'unexpectedDifferenceCount': len(diff),
       'removedStillPresent': still[:20], 'changesNotApplied': bad,
       'features': [l.strip() for l in feat.splitlines() if 'features' in l or 'blocksize' in l or 'UUID' in l],
       'mkfs': 'mkfs.erofs -zlz4hc -b4096 -T %s -U %s -E ^xattr-name-filter' % (TS, uuid),
       'mkfsVersion': run('mkfs.erofs', '--version').strip().splitlines()[0]}
json.dump(before, open('/out/%s.manifest-before.json' % name, 'w'), indent=0, sort_keys=True)
json.dump(after, open('/out/%s.manifest-after.json' % name, 'w'), indent=0, sort_keys=True)
json.dump(rep, open('/out/%s.report.json' % name, 'w'), indent=1)
print(json.dumps({k: rep[k] for k in ('name', 'sourceBytes', 'outputBytes', 'inodesBefore', 'inodesAfter', 'inodeCountOk',
                                      'unexpectedDifferenceCount', 'changesNotApplied', 'features')}, indent=1))
if diff or still or bad or not count_ok:
    sys.exit('BUILD REJECTED: differences outside the declared changes, or a change not applied')
print('OK ' + name)
