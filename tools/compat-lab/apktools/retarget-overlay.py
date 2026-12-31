#!/usr/bin/env python3
"""Retarget a resource overlay APK: replace ONE string of the binary AndroidManifest.xml string pool
(e.g. the targetPackage) and re-sign with the PC test key. Everything else in the APK is copied unchanged.
usage: retarget-overlay.py <in.apk> <out.apk> <old string> <new string> <keystore.p12>
Container hyperos4-apk:local (zipalign, apksigner). PC TEST ARTIFACT, test-key signed.
"""
import struct, subprocess, sys, zipfile

src, dst, old, new, ks = sys.argv[1:6]


def patch_axml(d, old, new):
    t, hs, size = struct.unpack_from('<HHI', d, 0)
    if t != 0x0003: sys.exit('not a binary XML')
    p = hs
    t, phs, psize = struct.unpack_from('<HHI', d, p)
    if t != 0x0001: sys.exit('string pool is not the first chunk')
    n, nstyle, flags, sstart, ststart = struct.unpack_from('<IIIII', d, p + 8)
    if nstyle: sys.exit('styled string pool not supported')
    utf8 = bool(flags & 0x100)
    offs = struct.unpack_from('<%dI' % n, d, p + phs)
    strs = []
    for o in offs:
        q = p + sstart + o
        if utf8:
            def ln(q):
                v = d[q]; q += 1
                if v & 0x80: v = ((v & 0x7f) << 8) | d[q]; q += 1
                return v, q
            _, q = ln(q); b, q = ln(q); strs.append(d[q:q + b].decode('utf-8'))
        else:
            v = struct.unpack_from('<H', d, q)[0]; q += 2
            if v & 0x8000: v = ((v & 0x7fff) << 16) | struct.unpack_from('<H', d, q)[0]; q += 2
            strs.append(d[q:q + 2 * v].decode('utf-16le'))
    if strs.count(old) != 1: sys.exit('string %r found %d times in the manifest pool' % (old, strs.count(old)))
    strs[strs.index(old)] = new
    data = b''; noffs = []
    for s in strs:
        noffs.append(len(data))
        if utf8:
            b = s.encode('utf-8'); enc = lambda v: bytes([v]) if v < 0x80 else bytes([0x80 | (v >> 8), v & 0xff])
            data += enc(len(s)) + enc(len(b)) + b + b'\0'
        else:
            if len(s) > 0x7fff: sys.exit('string too long')
            data += struct.pack('<H', len(s)) + s.encode('utf-16le') + b'\0\0'
    data += b'\0' * (-len(data) % 4)
    nsstart = phs + 4 * n
    pool = struct.pack('<HHIIIIII', 0x0001, phs, nsstart + len(data), n, 0, flags, nsstart, 0) + d[p + 28:p + phs] + struct.pack('<%dI' % n, *noffs) + data
    out = d[:p] + pool + d[p + psize:]
    return out[:4] + struct.pack('<I', len(out)) + out[8:]


zi = zipfile.ZipFile(src)
tmp = dst + '.unsigned'
with zipfile.ZipFile(tmp, 'w') as zo:
    for i in zi.infolist():
        if i.filename.startswith('META-INF/'): continue
        b = zi.read(i.filename)
        if i.filename == 'AndroidManifest.xml': b = patch_axml(b, old, new)
        zo.writestr(zipfile.ZipInfo(i.filename, date_time=i.date_time), b, compress_type=i.compress_type)
al = dst + '.aligned'
for cmd in (['zipalign', '-f', '4', tmp, al],
            ['apksigner', 'sign', '--ks', ks, '--ks-pass', 'pass:android', '--ks-key-alias', 'test', '--out', dst, al],
            ['apksigner', 'verify', dst]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit('FAILED %s\n%s' % (' '.join(cmd), r.stdout + r.stderr))
import os
for f in (tmp, al, dst + '.idsig'):
    if os.path.exists(f): os.remove(f)
print('OK', dst)
