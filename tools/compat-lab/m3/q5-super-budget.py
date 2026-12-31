#!/usr/bin/env python3
"""M3 Q5: super budget for every state the flash kit can move between (host-side, read-only).
Group limit and the P0 layout come from the device's own LP metadata (lpdump.py on the P0 backup super).
Image sizes are read from the files themselves. Peak of a transition = sum over partitions of max(from, to):
fastboot resizes one partition at a time, so no order can need more than that.
Usage: q5-super-budget.py <lpdump.json> <out.json>
"""
import json, os, sys

ROOT = 'D:/HyperOS4-munch' if os.path.isdir('D:/HyperOS4-munch') else '.'
CL = ROOT + '/work/compat-lab'
PARTS = ('system', 'system_ext', 'product', 'mi_ext', 'vendor', 'odm')
d = json.load(open(sys.argv[1]))
grp = [g for g in d['groups'] if g['name'] == 'qti_dynamic_partitions_a'][0]
LIMIT = grp['maximumSize']
p0 = {p['name'][:-2]: p['bytes'] for p in d['partitions'] if p['name'].endswith('_a')}
b_used = sum(p['bytes'] for p in d['partitions'] if p['name'].endswith('_b'))
first = d['blockDevices'][0]['firstLogicalSector'] * 512
super_logical = d['blockDevices'][0]['size'] - first


def files(m):
    return {k: os.path.getsize(v) for k, v in m.items()}


M4 = {'system': CL + '/system-v1-gl/out/system.img', 'system_ext': CL + '/system_ext-v1-gl/out/system_ext.img',
      'product': CL + '/product-v1-gl/out/product.img', 'mi_ext': CL + '/mi_ext-v1-gl/out/mi_ext.img',
      'vendor': ROOT + '/work/reference-ki/partitions/vendor_a.img', 'odm': CL + '/m3-q5/rollback/odm_a-p0.img'}
M3 = {'system': CL + '/m3-q4/system-v2-gl/out/system-v2-gl.img',
      'system_ext': CL + '/m3-q4/system_ext-v2-gl/out/system_ext-v2-gl.img',
      'product': CL + '/m3-q4/product-v2-gl/out/product-v2-gl.img', 'mi_ext': CL + '/mi_ext-v1-gl/out/mi_ext.img',
      'vendor': CL + '/m3-q3/vendor-q3/out/vendor-q3-v1.img', 'odm': ROOT + '/work/munch/partitions/odm_a.img'}
states = {'P0 (thiet bi 26/11)': p0, 'M4 (Ki vendor/odm + v1-gl)': files(M4), 'M3 base': files(M3)}
rows = {}
for n, s in states.items():
    tot = sum(s[k] for k in PARTS)
    rows[n] = {'sizes': {k: s[k] for k in PARTS}, 'total': tot, 'free': LIMIT - tot, 'fits': tot <= LIMIT,
               'all4096': all(s[k] % 4096 == 0 for k in PARTS)}
trans = {}
for a, b in (('P0 (thiet bi 26/11)', 'M4 (Ki vendor/odm + v1-gl)'), ('M4 (Ki vendor/odm + v1-gl)', 'M3 base'),
             ('M3 base', 'M4 (Ki vendor/odm + v1-gl)')):
    peak = sum(max(states[a][k], states[b][k]) for k in PARTS)
    trans['%s -> %s' % (a, b)] = {'peak': peak, 'freeAtPeak': LIMIT - peak, 'fits': peak <= LIMIT}
rep = {'tool': 'q5-super-budget.py', 'source': sys.argv[1], 'groupLimit': LIMIT, 'superBytes': d['blockDevices'][0]['size'],
       'superLogicalBytes': super_logical, 'slotBUsed': b_used, 'states': rows, 'transitions': trans,
       'note': 'P0 restore = fastboot flash super (whole image, metadata included): no transition peak'}
json.dump(rep, open(sys.argv[2], 'w'), indent=1)
print('group limit %d  super %d  logical %d  _b used %d' % (LIMIT, rep['superBytes'], super_logical, b_used))
print('| Phan vung | ' + ' | '.join(states) + ' |')
for k in PARTS:
    print('| %s | ' % k + ' | '.join('{:,}'.format(states[n][k]) for n in states) + ' |')
print('| Tong | ' + ' | '.join('{:,}'.format(rows[n]['total']) for n in states) + ' |')
print('| Con trong | ' + ' | '.join('{:,}'.format(rows[n]['free']) for n in states) + ' |')
for t, v in trans.items():
    print('%s: peak %s free %s fits %s' % (t, '{:,}'.format(v['peak']), '{:,}'.format(v['freeAtPeak']), v['fits']))
print('all states fit:', all(r['fits'] for r in rows.values()), ' all multiples of 4096:', all(r['all4096'] for r in rows.values()))
