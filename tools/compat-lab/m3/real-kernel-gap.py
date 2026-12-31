#!/usr/bin/env python3
"""M3 Q1: narrow the vendor->kernel interface gap to what the STOCK munch kernel really provides.
A name used by the stock vendor but absent from LineageOS is a REAL gap only if it appears in the stock kernel
Image (OS1.0.15.0, built in) or in a stock vendor / vendor_boot kernel module. Names in neither are generic MIUI
vendor code paths for other devices (munch never had them). Real gaps are then located in the Xiaomi munch-s-oss
source. Read-only.
Container hyperos4-elf-lab:local --network none:
  /d  downloads (ro: stock fastboot tgz)   /v  work/munch/partitions (ro: vendor_a.img)   /k  hyperos4-ksrc (ro)
  /vbm vendor_boot ramdisk .ko files (ro, extracted by hyperos4-kbuild:local: lz4 + cpio)
  /o  logs/compat-lab/m3 (rw: reads vendor-kernel-iface-<label>.json and xiaomi-driver-gap-<label>.json)
Usage: real-kernel-gap.py <label>
"""
import gzip, json, os, re, struct, subprocess, sys, tarfile

label = sys.argv[1]
TGZ = '/d/munch_images_OS1.0.15.0.ULMCNXM_20260306.0000.00_14.0_cn_2f6342532f.tgz'
PFX = 'munch_images_OS1.0.15.0.ULMCNXM_14.0/images/'
os.makedirs('/tmp/r', exist_ok=True)
with tarfile.open(TGZ) as t:
    for n in ('boot.img',):
        t.extract(PFX + n, '/tmp/r')
boot = open('/tmp/r/' + PFX + 'boot.img', 'rb').read()
ks = struct.unpack_from('<I', boot, 8)[0]
img = boot[4096:4096 + ks]
if img[:2] == b'\x1f\x8b':
    img = gzip.decompress(img)
blobs = {'stock-kernel-Image': img}
# vendor modules
subprocess.run(['fsck.erofs', '--extract=/tmp/r/v', '/v/vendor_a.img'], capture_output=True)
md = '/tmp/r/v/lib/modules'
for f in sorted(os.listdir(md)) if os.path.isdir(md) else []:
    if f.endswith('.ko'):
        blobs['vendor:' + f] = open(os.path.join(md, f), 'rb').read()
# vendor_boot ramdisk modules: pre-extracted (lz4/cpio are not in this image) into /vbm by the kbuild container
for dp, _, fns in os.walk('/vbm'):
    for f in fns:
        if f.endswith('.ko'):
            blobs['vendor_boot:' + f] = open(os.path.join(dp, f), 'rb').read()
miss = json.load(open('/o/vendor-kernel-iface-%s.json' % label))['missing']
gap = json.load(open('/o/xiaomi-driver-gap-%s.json' % label))
xprov = {}
for e in gap['files']:
    for t in e['provides']:
        xprov.setdefault(t, []).append({'file': e['file'], 'inLineage': e['inLineage'], 'kconfig': e['kconfig']})
leaves = {}
for m in miss:
    leaves.setdefault(m['leaf'], {'paths': set(), 'usedBy': set()})
    leaves[m['leaf']]['paths'].add(m['path']); leaves[m['leaf']]['usedBy'].update(m['usedBy'])
real, generic = [], []
for leaf, info in sorted(leaves.items()):
    where = [k for k, b in blobs.items() if leaf.encode() in b]
    row = {'leaf': leaf, 'paths': sorted(info['paths'])[:4], 'usedBy': sorted(info['usedBy'])[:4], 'stockProviders': where[:6],
           'xiaomiSource': xprov.get(leaf.lower(), [])}
    (real if where else generic).append(row)
rep = {'label': label, 'stockBlobs': {'kernelImageBytes': len(img), 'vendorModules': sum(k.startswith('vendor:') for k in blobs),
                                      'vendorBootModules': sum(k.startswith('vendor_boot:') for k in blobs)},
       'missingInLineage': len(leaves), 'realGap': len(real), 'genericNotOnMunch': len(generic),
       'realGapInKernelImage': [r['leaf'] for r in real if 'stock-kernel-Image' in r['stockProviders']],
       'realGapInModulesOnly': [r['leaf'] for r in real if 'stock-kernel-Image' not in r['stockProviders']],
       'realGapWithXiaomiSource': [r['leaf'] for r in real if r['xiaomiSource']],
       'realGapWithoutXiaomiSource': [r['leaf'] for r in real if not r['xiaomiSource']],
       'real': real, 'generic': [g['leaf'] for g in generic]}
json.dump(rep, open('/o/real-kernel-gap-%s.json' % label, 'w'), indent=1)
print(json.dumps({k: rep[k] for k in ('stockBlobs', 'missingInLineage', 'realGap', 'genericNotOnMunch')}))
print('IN KERNEL IMAGE (%d):' % len(rep['realGapInKernelImage']), rep['realGapInKernelImage'])
print('MODULES ONLY (%d):' % len(rep['realGapInModulesOnly']), rep['realGapInModulesOnly'])
print('WITH XIAOMI SOURCE:', rep['realGapWithXiaomiSource'])
