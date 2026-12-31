#!/usr/bin/env python3
"""M3 Q4: rebuild the product build.prop without KiProject values (K10).

Input : the M4 product build.prop (work/compat-lab/product-v1-gl/overlay/etc/build.prop)
        and the donor product build.prop (work/compat-lab/product-v1-gl/ref/build.prop.gl)
Output: <out build.prop> + <report.json>

Every key whose value differs from the donor is listed in the report with its source:
  stock-munch  = the value stock munch OS1.0.15.0 uses (product/system/vendor build.prop)
  project      = a value the project chose on its own evidence (reason given)
  owner        = an owner decision (identity, locale)
"""
import hashlib, json, sys

src, donor, out, rep_path = sys.argv[1:5]
END = '# end of file'

def props(lines):
    d = {}
    for l in lines:
        s = l.strip()
        if s and not s.startswith('#') and '=' in s:
            k, v = s.split('=', 1)
            d[k] = v
    return d

lines = open(src, encoding='ascii').read().split('\n')
end = lines.index(END)
body = lines[:end + 1]          # donor-derived part, up to and including '# end of file'

# values the KiProject reference introduced in CP-0556 and that Q4 returns to donor/stock
REVERT = {
    'debug.sf.disable_backpressure': '1',          # donor 1 = stock munch product 1
    'ro.config.miui_otamonitor_enable': 'true',    # donor value; stock munch has no key; no project evidence for false
}
for i, l in enumerate(body):
    if '=' in l and not l.startswith('#'):
        k = l.split('=', 1)[0]
        if k in REVERT:
            body[i] = f'{k}={REVERT[k]}'

block = [
    '',
    '# hyperos4-munch (M3 Q4): project values only, from stock munch OS1.0.15.0 and project evidence; no KiProject values',
    '# Kernel v6 (LineageOS 4.19.325) has no Xiaomi Millet driver. The stock vendor build.prop turns these on; product loads later and turns them off',
    '# (persist.sys.powmillet.enable=false above has the same reason)',
    'persist.sys.brightmillet.enable=false',
    'persist.sys.millet.handshake=false',
    'persist.sys.millet.cgroup1=false',
    'persist.sys.millet.newversion=false',
    '',
    '# traced cannot create its vsock endpoint on the 4.19 kernel and restarts every 5 s (CP-0587)',
    'persist.traced.enable=0',
    '',
]
new = body + block
data = '\n'.join(new)
open(out, 'w', encoding='ascii', newline='\n').write(data)

d_donor = props(open(donor, encoding='ascii').read().split('\n'))
d_old = props(lines)
d_new = props(new)
SOURCE = {
    'ro.product.product.brand': ('owner', 'munch identity'),
    'ro.product.product.device': ('owner', 'munch identity'),
    'ro.product.product.manufacturer': ('owner', 'munch identity'),
    'ro.product.product.model': ('owner', 'munch identity'),
    'ro.product.product.name': ('owner', 'munch identity'),
    'ro.product.locale': ('owner', 'Vietnamese locale'),
    'persist.miui.density_v2': ('stock-munch', 'stock munch product build.prop 440 (6.67in 1080x2400)'),
    'ro.sf.lcd_density': ('stock-munch', 'stock munch product build.prop 440'),
    'persist.sys.usap_pool_enabled': ('stock-munch', 'stock munch product build.prop false'),
    'persist.sys.powmillet.enable': ('project', 'kernel v6 has no Millet driver (Q3)'),
    'persist.sys.brightmillet.enable': ('project', 'kernel v6 has no Millet driver; stock vendor sets true'),
    'persist.sys.millet.handshake': ('project', 'kernel v6 has no Millet driver; stock vendor sets true'),
    'persist.sys.millet.cgroup1': ('project', 'kernel v6 has no Millet driver; stock vendor sets true'),
    'persist.sys.millet.newversion': ('project', 'kernel v6 has no Millet driver; stock vendor sets true'),
    'persist.traced.enable': ('project', 'traced vsock restart loop on 4.19 (CP-0587)'),
}
diff = []
for k in sorted(set(d_donor) | set(d_new)):
    if d_donor.get(k) != d_new.get(k):
        s = SOURCE.get(k, ('UNKNOWN', ''))
        diff.append({'key': k, 'donor': d_donor.get(k), 'new': d_new.get(k), 'source': s[0], 'reason': s[1]})
removed = {k: d_old[k] for k in d_old if k not in d_new}
changed = {k: [d_old[k], d_new[k]] for k in d_old if k in d_new and d_old[k] != d_new[k]}
added = {k: d_new[k] for k in d_new if k not in d_old}
rep = {
    'src': src, 'src_sha256': hashlib.sha256(open(src, 'rb').read()).hexdigest(),
    'out': out, 'out_sha256': hashlib.sha256(data.encode()).hexdigest(), 'out_bytes': len(data),
    'vs_m4': {'removed': removed, 'changed': changed, 'added': added},
    'vs_donor': diff,
    'unknown_source': [x['key'] for x in diff if x['source'] == 'UNKNOWN'],
}
json.dump(rep, open(rep_path, 'w'), indent=1)
print(json.dumps({'out_sha256': rep['out_sha256'], 'bytes': len(data), 'removed': len(removed), 'changed': len(changed),
                  'added': len(added), 'vs_donor': len(diff), 'unknown_source': rep['unknown_source']}))
