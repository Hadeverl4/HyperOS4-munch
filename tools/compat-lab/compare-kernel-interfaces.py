#!/usr/bin/env python3
"""Static comparison of user-visible kernel interface names between the stock
munch kernel (from boot.img) and a trial Image: sysfs attribute / class names
the stock vendor binaries reference, plus a few driver identity strings.
String presence only; says nothing about behaviour.
Usage: compare-kernel-interfaces.py <stock boot.img> <trial Image> <out.json>"""
import gzip, json, re, struct, sys, zlib
boot, img, outp = sys.argv[1:4]
d = open(boot, 'rb').read()
assert d[:8] == b'ANDROID!'
ksz = struct.unpack_from('<I', d, 8)[0]
ver = struct.unpack_from('<I', d, 40)[0]
k = d[4096:4096 + ksz] if ver >= 3 else d[struct.unpack_from('<I', d, 36)[0]:][:ksz]
if k[:2] == b'\x1f\x8b':
    k = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(k)
new = open(img, 'rb').read()
names = ['disp_param', 'panel_info', 'doze_brightness', 'brightness_clone', 'mi_display', 'disp-DSI', 'panel0-backlight',
         'msm_fb_panel_info', 'lcd-backlight', 'fod_ui', 'dim_layer', 'hbm', 'dc_status', 'thermal_hbm_disabled',
         'xiaomi-touch', 'touch_dev', 'fts_ts', 'fpc1020', 'goodix_fp', 'qca6390', 'qca6490', 'cnss2', 'icnss',
         'tfa98xx', 'cs35l41', 'aw8692', 'bq2597x', 'ln8000', 'bq27z561', 'smart_charge', 'quick_charge_type',
         'mi_thermal', 'thermal_message', 'msm_drm', 'sde_connector', 'dsi_panel_mi', 'mi_disp', 'ir-spi', 'us_prox', 'elliptic']
res = {'stockKernelBytes': len(k), 'trialKernelBytes': len(new), 'names': {}}
for n in names:
    b = n.encode()
    res['names'][n] = {'stock': b in k, 'trial': b in new}
res['inStockNotTrial'] = sorted(n for n, v in res['names'].items() if v['stock'] and not v['trial'])
res['inTrialNotStock'] = sorted(n for n, v in res['names'].items() if v['trial'] and not v['stock'])
def banner(x):
    m = re.search(rb'Linux version \d[^\n]{0,120}', x); return m.group().decode('ascii', 'replace') if m else None
res['stockBanner'] = banner(k); res['trialBanner'] = banner(new)
json.dump(res, open(outp, 'w'), indent=1)
print('stock', res['stockBanner']); print('trial', res['trialBanner'])
print('in stock, not in trial:', res['inStockNotTrial']); print('in trial, not in stock:', res['inTrialNotStock'])
print('both:', sorted(n for n, v in res['names'].items() if v['stock'] and v['trial']))
print('neither:', sorted(n for n, v in res['names'].items() if not v['stock'] and not v['trial']))
