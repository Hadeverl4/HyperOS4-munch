#!/usr/bin/env python3
"""Milestone 2.5: stage product v18 (base: product v17), PC only.
- overlay/MunchDeviceAndroidOverlay7.apk: android:integer/config_screenBrightnessSettingMaximum_hyper = 4095 (real brightness fix,
  overlays-munch-v7; the donor AospFrameworkResOverlay sets 16383).
- remove app/Calendar (AOSP com.android.calendar added in M2.3; crashes without calendar permission, Xiaomi Calendar is the calendar app).
Container hyperos4-apk:local --network none: /w (work/compat-lab, rw)
"""
import json, os, shutil, sys

P = '/w/product-v18/overlay-product'
shutil.rmtree(P, ignore_errors=True); os.makedirs(P + '/overlay')
base = json.load(open('/w/product-v17/out/product.manifest-after.json'))
REMOVE = ['app/Calendar']
NEW = {'overlay/MunchDeviceAndroidOverlay7.apk': ('/w/overlays-munch-v7/out/MunchDeviceAndroidOverlay7.apk', 'overlay/MunchDeviceAndroidOverlay3.apk')}
for r in REMOVE:
    if r not in base: sys.exit('not in product v17: ' + r)
refs = []
for rel, (src, sib) in NEW.items():
    if rel in base or sib not in base: sys.exit('unexpected base state for ' + rel)
    shutil.copyfile(src, os.path.join(P, rel)); refs.append(rel + '=' + sib)
open('/w/product-v18/args.txt', 'w').write(' '.join(REMOVE + refs) + '\n')
json.dump({'removed': REMOVE, 'productNewFiles': refs}, open('/w/product-v18/m25-prepare-report.json', 'w'), indent=1)
print('OK', REMOVE, refs)
