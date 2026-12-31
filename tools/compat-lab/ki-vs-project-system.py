#!/usr/bin/env python3
"""Read-only comparison: KiProject system-side images (boot on the owner's munch) versus
the project's Xiaomi 17 CN donor trees, to find what KiProject added or took from stock munch.

For every regular file in KiProject system / system_ext / product:
  same      same relative path in the CN donor, same content
  changed   same path, different content
  ki_only   path absent from the CN donor
and for changed / ki_only files: does the content equal ANY file of the stock munch ROM
(system, system_ext, product, vendor)?  -> "fromStockMunch".
Container (any image with python3), --network none, all mounts read-only except /out:
  /k/{system,system_ext,product}  /cn/system (= donor image's system/ dir) /cn/system_ext /c/donor-product
  /st/system /st/system_ext /c/stock-product /m/vendor
"""
import hashlib, json, os, sys
from collections import Counter, defaultdict

PAIRS = [('system', '/k/system/system', '/cn/system'), ('system_ext', '/k/system_ext', '/cn/system_ext'), ('product', '/k/product', '/c/donor-product')]
STOCK = ['/st/system', '/st/system_ext', '/c/stock-product', '/m/vendor']


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def files(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            out[os.path.relpath(p, root)] = os.path.getsize(p)
    return out


stock_by_size = defaultdict(list)
for r in STOCK:
    for rel, sz in files(r).items(): stock_by_size[sz].append((r, rel))
stock_hash = {}
def stock_match(path, size):
    if size == 0: return None
    h = None
    for r, rel in stock_by_size.get(size, []):
        k = (r, rel)
        if k not in stock_hash: stock_hash[k] = sha(os.path.join(r, rel))
        if h is None: h = sha(path)
        if stock_hash[k] == h: return r.replace('/st/', 'stock-').replace('/c/stock-product', 'stock-product').replace('/m/vendor', 'stock-vendor') + ':' + rel
    return None


rows = []; summary = {}
for part, kroot, croot in PAIRS:
    kf = files(kroot); cf = files(croot); c = Counter()
    for rel, sz in sorted(kf.items()):
        kp = os.path.join(kroot, rel)
        if rel in cf:
            if cf[rel] == sz and sha(kp) == sha(os.path.join(croot, rel)): c['same'] += 1; continue
            st = 'changed'
        else:
            st = 'ki_only'
        m = stock_match(kp, sz)
        c[st] += 1
        if m: c[st + '_fromStockMunch'] += 1
        rows.append({'partition': part, 'path': rel, 'status': st, 'bytes': sz, 'fromStockMunch': m})
    c['cn_only'] = sum(1 for r in cf if r not in kf)
    summary[part] = dict(c)
    print(part, dict(c), flush=True)
    rows += [{'partition': part, 'path': r, 'status': 'cn_only', 'bytes': cf[r], 'fromStockMunch': None} for r in sorted(cf) if r not in kf]
json.dump({'status': 'READ_ONLY_COMPARISON', 'note': 'KiProject donor is a different HyperOS 4 build (OS4.0.2.0.XFRIDXM) than the project CN donor (OS4.0.6.0.XPCCNXM): most changed/ki_only files are donor differences; fromStockMunch marks the munch adaptation set',
           'summary': summary, 'files': rows}, open('/out/ki-vs-project-system-v1.json', 'w'), indent=0)
print('DONE')
