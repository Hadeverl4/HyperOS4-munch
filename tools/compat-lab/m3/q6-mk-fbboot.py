#!/usr/bin/env python3
"""M3 Q6 diagnostic: build a RAM-only test boot image (boot header v3) = a given kernel Image + the ramdisk,
cmdline and os_version taken from a reference boot image (the P0 KiProject boot_a, whose ramdisk is TWRP).
Use with 'fastboot boot' only (nothing is written to flash); ABL takes DTB/vendor ramdisk from vendor_boot on flash.
Usage: q6-mk-fbboot.py <kernel Image> <reference boot.img (v3)> <out.img>
"""
import hashlib, os, struct, sys

PAGE = 4096


def rd(p):
    with open(p, 'rb') as f:
        return f.read()


def pad(b):
    return b + b'\0' * ((-len(b)) % PAGE)


def main():
    kern_p, ref_p, out_p = sys.argv[1:4]
    if os.path.exists(out_p):
        sys.exit('refusing to overwrite ' + out_p)
    kern, ref = rd(kern_p), rd(ref_p)
    if kern[56:60] != b'ARMd':
        sys.exit('kernel is not a raw arm64 Image')
    if ref[:8] != b'ANDROID!':
        sys.exit('reference is not a boot image')
    ksz, rsz, osv, hsz = struct.unpack_from('<IIII', ref, 8)
    ver, = struct.unpack_from('<I', ref, 40)
    if ver != 3:
        sys.exit('reference header version %d, expected 3' % ver)
    cmdline = ref[44:44 + 1536]
    roff = PAGE + ((ksz + PAGE - 1) // PAGE) * PAGE
    ramdisk = ref[roff:roff + rsz]
    if len(ramdisk) != rsz:
        sys.exit('reference ramdisk truncated')
    hdr = struct.pack('<8sIIII', b'ANDROID!', len(kern), len(ramdisk), osv, 1580) + b'\0' * 16 + struct.pack('<I', 3) + cmdline
    img = pad(hdr) + pad(kern) + pad(ramdisk)
    with open(out_p, 'wb') as f:
        f.write(img)
    text_off, image_size = struct.unpack_from('<QQ', kern, 8)
    print('out %s %d B sha256 %s' % (out_p, len(img), hashlib.sha256(img).hexdigest()))
    print('kernel %d B sha256 %s text_offset %#x image_size %#x footprint %#x' % (
        len(kern), hashlib.sha256(kern).hexdigest(), text_off, image_size, text_off + image_size))
    print('ramdisk %d B sha256 %s (from %s)' % (len(ramdisk), hashlib.sha256(ramdisk).hexdigest(), ref_p))
    print('os_version %#x cmdline %r' % (osv, cmdline.split(b'\0')[0].decode(errors='replace')))


if __name__ == '__main__':
    main()
