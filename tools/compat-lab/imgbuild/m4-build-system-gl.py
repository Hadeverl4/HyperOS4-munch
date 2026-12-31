#!/usr/bin/env python3
"""M4 P1: build system v1-gl = Global system + CN 32-bit layer (graft) + munch VINTF/SELinux overlay.
PC TEST IMAGE, NOT FOR FLASHING without the owner's explicit consent.

Runs as root inside hyperos4-imgbuild:local (--network none, --cap-add SYS_ADMIN for security.* xattrs):
  /img/system.img (ro)  Global system (OS4.0.4.0.XPCMIXM)
  /cn/system.img  (ro)  CN system (OS4.0.6.0.XPCCNXM), source of the 32-bit layer
  /overlay        (ro)  munch overlay laid out relative to the image root (patchset-v3-vintf + v4-selinux system files)
  /out            (rw)  system.img, system.manifest-{before,after}.json, system.report.json
Usage: m4-build-system-gl.py <overlay-new-file>=<existing-sibling-for-label>...

Graft (copied from the CN image WITH owner/mode/xattrs/symlinks, must not already exist in Global):
  system/lib/** (whole tree), system/bin/linker, system/bin/linker_asan, system/bin/boringssl_self_test32,
  system/bin/bootstrap/linker, system/bin/bootstrap/linker_asan
Replace (Global file removed, CN file grafted with its own metadata):
  system/apex/com.android.runtime.apex  (Global runtime APEX has no 32-bit bionic/linker; P0 CP-0695)
Then mkfs.erofs (lz4hc, 4 KiB, fixed ts, Global UUID) -> fsck -> re-extract -> any difference outside
graft/replace/overlay paths fails the build.
"""
import hashlib, json, os, re, shutil, stat, subprocess, sys

refs = dict(a.split('=', 1) for a in sys.argv[1:])
W = '/b/system-gl'
TS = '1230768000'
GRAFT_TREES = ['system/lib']
GRAFT_FILES = ['system/bin/linker', 'system/bin/linker_asan', 'system/bin/boringssl_self_test32',
               'system/bin/bootstrap/linker', 'system/bin/bootstrap/linker_asan']
REPLACE = ['system/apex/com.android.runtime.apex']


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('FAILED: %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-1500:]))
    return r.stdout + r.stderr


def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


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
                e['size'] = st.st_size; e['sha256'] = sha_file(p)
            elif stat.S_ISLNK(st.st_mode):
                e['link'] = os.readlink(p)
            out[os.path.relpath(p, root)] = e
    return out


def copy_meta(s, d):
    """copy one inode (dir/file/symlink) from s to d keeping owner, mode and all xattrs"""
    st = os.lstat(s)
    if stat.S_ISLNK(st.st_mode):
        os.symlink(os.readlink(s), d)
    elif stat.S_ISDIR(st.st_mode):
        os.mkdir(d)
    else:
        shutil.copyfile(s, d)
    os.lchown(d, st.st_uid, st.st_gid)
    if not stat.S_ISLNK(st.st_mode):
        os.chmod(d, stat.S_IMODE(st.st_mode))
    for k in os.listxattr(s, follow_symlinks=False):
        os.setxattr(d, k, os.getxattr(s, k, follow_symlinks=False), follow_symlinks=False)
    if not stat.S_ISLNK(st.st_mode):
        os.utime(d, (int(TS), int(TS)))


shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
run('fsck.erofs', '--extract=' + W + '/root', '--xattrs', '--preserve', '/img/system.img')
run('fsck.erofs', '--extract=' + W + '/cn', '--xattrs', '--preserve', '/cn/system.img')
R, C = W + '/root', W + '/cn'
before = manifest(R)
cn = manifest(C)
if sum(1 for e in before.values() if 'security.selinux' in e['xattr']) < len(before) * 0.99:
    sys.exit('xattrs were not restored on extraction')
uuid = re.search(r'Filesystem UUID:\s+(\S+)', run('dump.erofs', '-s', '/img/system.img')).group(1)

# --- graft
grafted = []
kept_identical = []
for t in GRAFT_TREES:
    for rel in sorted(p for p in cn if p == t or p.startswith(t + '/')):
        if rel in before:
            # Global already has it (system/lib dir + modules symlink): must be identical, keep Global's inode
            both_dirs = before[rel]['mode'].startswith('0o40') and cn[rel]['mode'].startswith('0o40')
            if before[rel] != cn[rel] and not both_dirs:
                sys.exit('graft collision with different Global inode: %s\n G=%s\n C=%s' % (rel, before[rel], cn[rel]))
            kept_identical.append(rel)
            continue
        copy_meta(os.path.join(C, rel), os.path.join(R, rel)); grafted.append(rel)
for rel in GRAFT_FILES:
    if rel not in cn:
        sys.exit('missing in CN: ' + rel)
    if os.path.lexists(os.path.join(R, rel)):
        sys.exit('graft target already exists in Global: ' + rel)
    if not os.path.isdir(os.path.dirname(os.path.join(R, rel))):
        sys.exit('parent dir missing in Global: ' + rel)
    copy_meta(os.path.join(C, rel), os.path.join(R, rel)); grafted.append(rel)
replaced = []
for rel in REPLACE:
    if rel not in cn or rel not in before:
        sys.exit('replace path missing: ' + rel)
    os.remove(os.path.join(R, rel))
    copy_meta(os.path.join(C, rel), os.path.join(R, rel))
    replaced.append({'path': rel, 'globalSha256': before[rel]['sha256'], 'cnSha256': cn[rel]['sha256']})

# --- munch overlay (owner/mode/label from the existing file or the named sibling)
overlay = []
for dp, _, fns in os.walk('/overlay'):
    for n in fns:
        s = os.path.join(dp, n); rel = os.path.relpath(s, '/overlay'); d = os.path.join(R, rel)
        existed = os.path.lexists(d)
        if not existed and rel not in refs:
            sys.exit('new overlay file needs <path>=<sibling> for its label: ' + rel)
        ref = d if existed else os.path.join(R, refs[rel])
        rst = os.lstat(ref); label = os.getxattr(ref, 'security.selinux')
        if existed:
            os.remove(d)
        shutil.copyfile(s, d)
        os.chown(d, rst.st_uid, rst.st_gid); os.chmod(d, stat.S_IMODE(rst.st_mode))
        os.setxattr(d, 'security.selinux', label); os.utime(d, (int(TS), int(TS)))
        overlay.append({'path': rel, 'replaced': existed, 'labelFrom': os.path.relpath(ref, R),
                        'selinux': label.rstrip(b'\0').decode(), 'sha256': sha_file(s)})

out_img = '/out/system.img'
if os.path.exists(out_img):
    sys.exit('refuse to overwrite ' + out_img)
run('mkfs.erofs', '-zlz4hc', '-b4096', '-T', TS, '-U', uuid, '-E', '^xattr-name-filter', out_img, R)
run('fsck.erofs', out_img)
run('fsck.erofs', '--extract=' + W + '/re', '--xattrs', '--preserve', out_img)
after = manifest(W + '/re')

allowed = set(grafted) | {r['path'] for r in replaced} | {o['path'] for o in overlay}
diff = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p) and p not in allowed)
# grafted inodes must equal the CN inodes exactly, overlay files must carry the overlay bytes
graft_bad = sorted(p for p in grafted + [r['path'] for r in replaced] if after.get(p) != cn.get(p))
ov_bad = sorted(o['path'] for o in overlay if after.get(o['path'], {}).get('sha256') != o['sha256'])
rep = {'name': 'system-v1-gl', 'status': 'PC_TEST_IMAGE_NOT_FOR_FLASHING',
       'globalSourceSha256': sha_file('/img/system.img'), 'cnSourceSha256': sha_file('/cn/system.img'),
       'outputBytes': os.path.getsize(out_img), 'outputSha256': sha_file(out_img), 'uuid': uuid,
       'inodesBefore': len(before), 'inodesAfter': len(after),
       'graftedCount': len(grafted), 'graftedBytes': sum(cn[p].get('size', 0) for p in grafted),
       'graftedTopLevel': GRAFT_TREES + GRAFT_FILES, 'keptIdenticalGlobal': kept_identical,
       'replaced': replaced, 'overlay': overlay,
       'unexpectedDifferences': diff[:50], 'unexpectedDifferenceCount': len(diff),
       'graftMismatch': graft_bad[:50], 'overlayNotApplied': ov_bad,
       'mkfs': 'mkfs.erofs -zlz4hc -b4096 -T %s -U %s -E ^xattr-name-filter' % (TS, uuid),
       'mkfsVersion': run('mkfs.erofs', '--version').strip().splitlines()[0]}
json.dump(before, open('/out/system.manifest-before.json', 'w'), indent=0, sort_keys=True)
json.dump(after, open('/out/system.manifest-after.json', 'w'), indent=0, sort_keys=True)
json.dump(rep, open('/out/system.report.json', 'w'), indent=1)
print(json.dumps({k: rep[k] for k in ('outputBytes', 'inodesBefore', 'inodesAfter', 'graftedCount', 'graftedBytes',
                                      'unexpectedDifferenceCount', 'graftMismatch', 'overlayNotApplied')}, indent=1))
if diff or graft_bad or ov_bad:
    sys.exit('BUILD REJECTED')
print('OK system-v1-gl ' + rep['outputSha256'])
