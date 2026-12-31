#!/usr/bin/env python3
"""Milestone 3 / P2: minimal Android boot image v3/v4 and vendor_boot v3 inspector/unpacker/packer (no external tools).
  bootimg.py info   <boot|vendor_boot img>
  bootimg.py unpack <img> <outdir>                       -> kernel, ramdisk, (dtb), header.json
  bootimg.py repack-boot <orig boot img> <new kernel> <out>          (same header fields, ramdisk and cmdline as orig)
  bootimg.py repack-vendor-boot <orig vendor_boot img> <new dtb> <out> (same header fields and vendor ramdisk as orig)
Images produced here are PC lab artefacts: no AVB footer is added (the device's vbmeta has flags 3 / no descriptors).
"""
import hashlib, json, os, struct, sys

PAGE_BOOT = 4096


def pad(n, page): return (n + page - 1) // page * page


def parse_boot(d):
    if d[:8] != b'ANDROID!': raise SystemExit('not a boot image')
    hv = struct.unpack_from('<I', d, 40)[0]
    if hv not in (3, 4): raise SystemExit('boot header v%d not supported' % hv)
    ksz, rsz, osv, hsz = struct.unpack_from('<4I', d, 8)
    cmd = d[44:44 + 1536]
    sig = struct.unpack_from('<I', d, 1580)[0] if hv == 4 else 0
    k0 = PAGE_BOOT; r0 = k0 + pad(ksz, PAGE_BOOT)
    return {'type': 'boot', 'header_version': hv, 'kernel_size': ksz, 'ramdisk_size': rsz, 'os_version': osv, 'header_size': hsz,
            'cmdline': cmd.split(b'\0')[0].decode(errors='replace'), 'signature_size': sig,
            'kernel': d[k0:k0 + ksz], 'ramdisk': d[r0:r0 + rsz], 'used_bytes': r0 + pad(rsz, PAGE_BOOT)}


def parse_vendor(d):
    if d[:8] != b'VNDRBOOT': raise SystemExit('not a vendor_boot image')
    hv, page, kaddr, raddr, rsz = struct.unpack_from('<5I', d, 8)
    if hv != 3: raise SystemExit('vendor_boot header v%d not supported (v3 only)' % hv)
    o = 28 + 2048
    tags, = struct.unpack_from('<I', d, o); name = d[o + 4:o + 20]; hsz, dsz = struct.unpack_from('<II', d, o + 20); daddr, = struct.unpack_from('<Q', d, o + 28)
    r0 = pad(hsz, page); d0 = r0 + pad(rsz, page)
    return {'type': 'vendor_boot', 'header_version': hv, 'page_size': page, 'kernel_addr': kaddr, 'ramdisk_addr': raddr, 'ramdisk_size': rsz,
            'cmdline': d[28:28 + 2048].split(b'\0')[0].decode(errors='replace'), 'tags_addr': tags, 'name': name.split(b'\0')[0].decode(),
            'header_size': hsz, 'dtb_size': dsz, 'dtb_addr': daddr, 'ramdisk': d[r0:r0 + rsz], 'dtb': d[d0:d0 + dsz], 'used_bytes': d0 + pad(dsz, page)}


def parse(path):
    d = open(path, 'rb').read()
    return (parse_boot if d[:8] == b'ANDROID!' else parse_vendor)(d), d


def meta(h): return {k: v for k, v in h.items() if not isinstance(v, (bytes, bytearray))}


def sha(b): return hashlib.sha256(b).hexdigest()


cmd = sys.argv[1]
if cmd == 'info':
    h, d = parse(sys.argv[2]); m = meta(h)
    for k in ('kernel', 'ramdisk', 'dtb'):
        if k in h: m[k + '_sha256'] = sha(h[k]); m[k + '_magic'] = h[k][:8].hex()
    m['file_bytes'] = len(d)
    print(json.dumps(m, indent=1))
elif cmd == 'unpack':
    h, d = parse(sys.argv[2]); o = sys.argv[3]; os.makedirs(o, exist_ok=True)
    for k in ('kernel', 'ramdisk', 'dtb'):
        if k in h: open(os.path.join(o, k), 'wb').write(h[k])
    json.dump(meta(h), open(os.path.join(o, 'header.json'), 'w'), indent=1); print('OK', o)
elif cmd == 'repack-boot':
    h, d = parse(sys.argv[2]); k = open(sys.argv[3], 'rb').read()
    if h['type'] != 'boot': raise SystemExit('need a boot image')
    hdr = bytearray(d[:PAGE_BOOT]); struct.pack_into('<I', hdr, 8, len(k))
    if h['header_version'] == 4: struct.pack_into('<I', hdr, 1580, 0)   # no boot signature
    out = bytes(hdr) + k + b'\0' * (pad(len(k), PAGE_BOOT) - len(k)) + h['ramdisk'] + b'\0' * (pad(len(h['ramdisk']), PAGE_BOOT) - len(h['ramdisk']))
    open(sys.argv[4], 'wb').write(out)
    n, _ = parse(sys.argv[4])
    assert n['kernel'] == k and n['ramdisk'] == h['ramdisk'] and n['cmdline'] == h['cmdline'] and n['os_version'] == h['os_version']
    print(json.dumps({'out': sys.argv[4], 'bytes': len(out), 'sha256': sha(out), 'kernel_sha256': sha(k), 'ramdisk_sha256': sha(h['ramdisk']), 'cmdline': n['cmdline']}, indent=1))
elif cmd == 'repack-vendor-boot':
    h, d = parse(sys.argv[2]); dtb = open(sys.argv[3], 'rb').read()
    if h['type'] != 'vendor_boot': raise SystemExit('need a vendor_boot image')
    page = h['page_size']; hdr = bytearray(d[:pad(h['header_size'], page)])
    struct.pack_into('<I', hdr, 28 + 2048 + 24, len(dtb))
    out = bytes(hdr) + h['ramdisk'] + b'\0' * (pad(len(h['ramdisk']), page) - len(h['ramdisk'])) + dtb + b'\0' * (pad(len(dtb), page) - len(dtb))
    open(sys.argv[4], 'wb').write(out)
    n, _ = parse(sys.argv[4])
    assert n['dtb'] == dtb and n['ramdisk'] == h['ramdisk'] and n['cmdline'] == h['cmdline']
    print(json.dumps({'out': sys.argv[4], 'bytes': len(out), 'sha256': sha(out), 'dtb_sha256': sha(dtb), 'ramdisk_sha256': sha(h['ramdisk'])}, indent=1))
else:
    raise SystemExit(__doc__)
