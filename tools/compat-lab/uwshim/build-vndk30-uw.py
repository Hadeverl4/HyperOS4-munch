#!/usr/bin/env python3
"""Build com.android.vndk.v30.apex with the unwinder shim (CP-0686):
  lib64/libc++.so  <- patched copy (same size: 5 renamed imports + NEEDED libdl.so->libuw.so), written in place over its own
                      data blocks (verified not shared with any other inode)
  lib64/libuw.so   <- new file (uid/gid/mode/selinux label copied from lib64/libc++.so)
then a new AVB hashtree footer (same partition size, salt, SHA256_RSA4096, prop apex.key) signed with the project test key,
apex_pubkey replaced (same size), both stored zip entries rewritten in place (CRC updated). AndroidManifest.xml / META-INF
untouched. Container hyperos4-avb-lab:local --network none:
  /t (tools/compat-lab, ro)  /in/com.android.vndk.v30.apex (ro)  /w/{libc++.so,libuw.so} (ro)  /key/test4096.pem (ro)  /out (rw)
"""
import hashlib, json, os, re, shutil, struct, subprocess, sys, zipfile, zlib

SRC_SHA = '11f1adb99e5eb4b5d0f2956bfd7917fb1d82dec695f3c73e794e40db3ed8ae1e'
ORIG_LIBCXX_SHA = 'c11b1dde676a67cfbc27c8f3c47a5132959e477a12b96f23bb1fb09d66f40dd9'
AVB = ['python3', '/t/aosp-avbtool.py']
apex = '/in/com.android.vndk.v30.apex'
if hashlib.sha256(open(apex, 'rb').read()).hexdigest() != SRC_SHA: sys.exit('unexpected source apex')


def run(*a, ok=(0,)):
    r = subprocess.run(list(a), capture_output=True, text=True, errors='replace')
    if r.returncode not in ok: sys.exit('FAILED %s\n%s' % (' '.join(a), (r.stdout + r.stderr)[-2000:]))
    return r.stdout + r.stderr


W = '/tmp/b'; os.makedirs(W, exist_ok=True)
z = zipfile.ZipFile(apex)
pay = W + '/payload.img'; open(pay, 'wb').write(z.read('apex_payload.img'))
info = run(*AVB, 'info_image', '--image', pay)
part_size = os.path.getsize(pay)
orig_size = int(re.search(r'Original image size:\s+(\d+)', info).group(1))
salt = re.search(r'Salt:\s+([0-9a-f]+)', info).group(1)
if 'SHA256_RSA4096' not in info or 'apex.key -> \'com.android.vndk\'' not in info: sys.exit('unexpected vbmeta')
run(*AVB, 'erase_footer', '--image', pay)
with open(pay, 'r+b') as f: f.truncate(orig_size)
img = bytearray(open(pay, 'rb').read())
BS = 4096


def debugfs(cmd, w=False):
    return run('debugfs', *(['-w'] if w else []), '-R', cmd, pay)


st = debugfs('stat /lib64/libc++.so')
m = re.search(r'EXTENTS:\s*\n\s*\(0-(\d+)\):(\d+)-(\d+)', st)
if not m: sys.exit('libc++.so is not one contiguous extent:\n' + st)
nblk, b0, b1 = int(m.group(1)) + 1, int(m.group(2)), int(m.group(3))
size = int(re.search(r'Size: (\d+)', st).group(1))
cur = bytes(img[b0 * BS:b0 * BS + size])
if hashlib.sha256(cur).hexdigest() != ORIG_LIBCXX_SHA: sys.exit('libc++.so in payload differs from the pulled device copy')
new = open('/w/libc++.so', 'rb').read()
if len(new) != size: sys.exit('size mismatch')
changed_blocks = sorted({b0 + i // BS for i in range(size) if cur[i] != new[i]})
# every inode's blocks: the changed blocks must belong to libc++.so only
ino_libcxx = int(re.search(r'Inode: (\d+)', st).group(1))
sb = run('dumpe2fs', '-h', pay)
ninodes = int(re.search(r'Inode count:\s+(\d+)', sb).group(1))
cmds = '\n'.join('blocks <%d>' % i for i in range(1, ninodes + 1))
open(W + '/cmds', 'w').write(cmds + '\n')
out = run('debugfs', '-f', W + '/cmds', pay).split('debugfs:')
owners = {}
for i, chunk in enumerate(out[1:], start=1):
    for b in re.findall(r'\b(\d+)\b', chunk.split('\n', 1)[1] if '\n' in chunk else ''):
        b = int(b)
        if b in changed_blocks: owners.setdefault(b, set()).add(i)
for b in changed_blocks:
    if owners.get(b) != {ino_libcxx}: sys.exit('block %d owners %s (shared or unexpected)' % (b, owners.get(b)))
for b in changed_blocks:
    off = b * BS; rel = off - b0 * BS; end = min(rel + BS, size)
    img[off:off + (end - rel)] = new[rel:end]
open(pay, 'wb').write(img)
# add libuw.so: clear RO_COMPAT shared_blocks (0x4000) for debugfs, restore afterwards
SB = 1024; roc_off = SB + 0x64
roc = struct.unpack_from('<I', img, roc_off)[0]
if not roc & 0x4000: sys.exit('shared_blocks flag expected')
with open(pay, 'r+b') as f:
    f.seek(roc_off); f.write(struct.pack('<I', roc & ~0x4000))
lbl = re.search(r'security\.selinux \(\d+\) = "([^"\\]+)', st).group(1)
debugfs('write /w/libuw.so /lib64/libuw.so', w=True)
for c in ('sif /lib64/libuw.so uid 1000', 'sif /lib64/libuw.so gid 1000', 'sif /lib64/libuw.so mode 0100644',
          'sif /lib64/libuw.so mtime 0', 'sif /lib64/libuw.so ctime 0', 'sif /lib64/libuw.so atime 0'):
    debugfs(c, w=True)
run('debugfs', '-w', '-R', 'ea_set /lib64/libuw.so security.selinux %s\\000' % lbl, pay)
with open(pay, 'r+b') as f:
    f.seek(roc_off); f.write(struct.pack('<I', roc))
# verify by dumping both files back
debugfs('dump /lib64/libuw.so %s/chk_uw' % W); debugfs('dump /lib64/libc++.so %s/chk_cxx' % W)
if open(W + '/chk_uw', 'rb').read() != open('/w/libuw.so', 'rb').read(): sys.exit('libuw.so read-back mismatch')
if open(W + '/chk_cxx', 'rb').read() != new: sys.exit('libc++.so read-back mismatch')
st_uw = debugfs('stat /lib64/libuw.so')
if 'u:object_r:system_lib_file:s0' not in st_uw or 'Mode:  0644' not in st_uw: sys.exit('libuw.so metadata:\n' + st_uw)
fsck = run('e2fsck', '-fn', pay, ok=(0, 1, 4, 8))
# new hashtree footer, same partition size and salt
run(*AVB, 'add_hashtree_footer', '--image', pay, '--partition_name', '',
    '--hash_algorithm', 'sha256', '--salt', salt, '--algorithm', 'SHA256_RSA4096', '--key', '/key/test4096.pem',
    '--prop', 'apex.key:com.android.vndk', '--do_not_generate_fec')
run(*AVB, 'extract_public_key', '--key', '/key/test4096.pem', '--output', W + '/apex_pubkey')
info2 = run(*AVB, 'info_image', '--image', pay)
run(*AVB, 'verify_image', '--image', pay, '--key', '/key/test4096.pem')
newpay = open(pay, 'rb').read(); newkey = open(W + '/apex_pubkey', 'rb').read()
if len(newpay) > part_size: sys.exit('payload grew: %d > %d' % (len(newpay), part_size))
if len(newpay) < part_size:   # keep the stored entry size: move the 64-byte AVB footer to the end, zero padding before it
    newpay = newpay[:-64] + bytes(part_size - len(newpay)) + newpay[-64:]
    open(pay, 'wb').write(newpay)
    info2 = run(*AVB, 'info_image', '--image', pay)
    run(*AVB, 'verify_image', '--image', pay, '--key', '/key/test4096.pem')
if len(newkey) != len(z.read('apex_pubkey')): sys.exit('key size change')
# rewrite the two stored entries in place
buf = bytearray(open(apex, 'rb').read())
for name, data in (('apex_payload.img', newpay), ('apex_pubkey', newkey)):
    i = z.getinfo(name)
    if i.compress_type != 0 or i.flag_bits & 8: sys.exit('unexpected entry ' + name)
    h = i.header_offset; nl, xl = struct.unpack_from('<HH', buf, h + 26)
    off = h + 30 + nl + xl; buf[off:off + len(data)] = data
    crc = zlib.crc32(data) & 0xffffffff; struct.pack_into('<I', buf, h + 14, crc)
    eocd = buf.rfind(b'PK\x05\x06'); cs, co = struct.unpack_from('<II', buf, eocd + 12); p = co
    while p < co + cs:
        n, x, c = struct.unpack_from('<HHH', buf, p + 28)
        if struct.unpack_from('<I', buf, p + 42)[0] == h: struct.pack_into('<I', buf, p + 16, crc)
        p += 46 + n + x + c
outp = '/out/com.android.vndk.v30.apex'; open(outp, 'wb').write(buf)
z2 = zipfile.ZipFile(outp)
if z2.testzip(): sys.exit('zip crc')
rep = {'status': 'PC_BUILT_NOT_ON_DEVICE', 'changed_libcxx_blocks': changed_blocks, 'libcxx_extent': [b0, b1],
       'e2fsck_n': fsck.strip().splitlines()[-3:], 'avb': [l for l in info2.splitlines() if re.search(r'Root Digest|Public key|Image size|Salt', l)],
       'apex_sha256': hashlib.sha256(buf).hexdigest(), 'apex_bytes': len(buf),
       'libuw_sha256': hashlib.sha256(open('/w/libuw.so', 'rb').read()).hexdigest(), 'libcxx_sha256': hashlib.sha256(new).hexdigest()}
json.dump(rep, open('/out/report.json', 'w'), indent=1)
print(json.dumps(rep, indent=1))
