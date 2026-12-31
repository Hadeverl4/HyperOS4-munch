#!/usr/bin/env python3
"""Lay out the vendor overlay for the munch AIDL boot HAL (for tools/compat-lab/m3/q3-build-vendor.py).

Usage: mk-overlay.py <hal binary> <base vendor_file_contexts> <expected sha256 of the base> <out overlay dir>

Writes, laid out from the vendor image root:
  bin/hw/android.hardware.boot-service.munch                  (the HAL binary)
  etc/init/android.hardware.boot-service.munch.rc             (from tools/compat-lab/bootctl/vendor)
  etc/vintf/manifest/android.hardware.boot-service.munch.xml  (from tools/compat-lab/bootctl/vendor)
  etc/selinux/vendor_file_contexts                            (base + one line for the HAL binary)

Refuses to overwrite an existing out dir, and stops if the base file does not match the expected sha256 (the
builder replaces the whole file, so the base must be exactly the file inside the source image).
Prints the q3-build-vendor.py <path>=<sibling> arguments for the three new files.
"""
import hashlib, os, shutil, sys

LINE = (b'/(vendor|system/vendor)/bin/hw/android\\.hardware\\.boot-service\\.munch'
        b'      u:object_r:hal_bootctl_default_exec:s0\n')
NEW = {
    'bin/hw/android.hardware.boot-service.munch': 'bin/hw/android.hardware.boot@1.1-service',
    'etc/init/android.hardware.boot-service.munch.rc': 'etc/init/android.hardware.boot@1.1-service.rc',
    'etc/vintf/manifest/android.hardware.boot-service.munch.xml': 'etc/vintf/manifest/android.hardware.boot@1.1.xml',
}


def main():
    hal, base, want, out = sys.argv[1:5]
    if os.path.exists(out):
        sys.exit('refusing to overwrite ' + out)
    here = os.path.dirname(os.path.abspath(__file__))
    b = open(base, 'rb').read()
    got = hashlib.sha256(b).hexdigest()
    if got != want:
        sys.exit('base vendor_file_contexts sha256 %s != expected %s' % (got, want))
    if b'\r' in b or not b.endswith(b'\n'):
        sys.exit('base vendor_file_contexts is not LF-terminated text')
    if b'boot-service\\.munch' in b:
        sys.exit('base already has a munch boot HAL line')
    hb = open(hal, 'rb').read()
    if hb[:4] != b'\x7fELF' or hb[18] != 183:  # e_machine EM_AARCH64 = 183
        sys.exit('HAL binary is not an AArch64 ELF')
    files = {
        'bin/hw/android.hardware.boot-service.munch': hb,
        'etc/init/android.hardware.boot-service.munch.rc':
            open(os.path.join(here, 'vendor/etc/init/android.hardware.boot-service.munch.rc'), 'rb').read(),
        'etc/vintf/manifest/android.hardware.boot-service.munch.xml':
            open(os.path.join(here, 'vendor/etc/vintf/manifest/android.hardware.boot-service.munch.xml'), 'rb').read(),
        'etc/selinux/vendor_file_contexts': b + LINE,
    }
    for rel, data in files.items():
        if rel != 'bin/hw/android.hardware.boot-service.munch' and b'\r' in data:
            sys.exit('CR in ' + rel)
        p = os.path.join(out, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
        print('%s %d %s' % (rel, len(data), hashlib.sha256(data).hexdigest()))
    print('ARGS ' + ' '.join('%s=%s' % kv for kv in NEW.items()))


if __name__ == '__main__':
    main()
