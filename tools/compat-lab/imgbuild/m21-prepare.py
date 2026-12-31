#!/usr/bin/env python3
"""Milestone 2.1: prepare the overlay directories for product v11 and mi_ext v3 (PC only).

Run from the project root AFTER the Global files were copied by the container step into
work/compat-lab/product-v11/overlay-product (see CP for the docker command). This script adds the
project-side edits:
  product: display HBM transition point, AOD device features, island centre, build.prop
  mi_ext : international flag (ro.product.mod_device=munch_global, ro.miui.build.region=global)
"""
import os, re, shutil, sys
P = 'work/compat-lab/product-v11/overlay-product'
M = 'work/compat-lab/mi_ext-v3/overlay-mi_ext'


def sub1(s, pat, rep, what):
    n = len(re.findall(pat, s, flags=re.M))
    if n != 1:
        sys.exit('%s: expected 1 match, got %d' % (what, n))
    return re.sub(pat, rep, s, flags=re.M)


# 1. display config: HBM transition point 0.4998 -> 0.6497 (value used by the KiProject reference on this panel);
#    owner: the slider dropped to a lower level above ~90 % (CP-0593).
src = 'work/compat-lab/product-v3b/overlay-product/etc/displayconfig/display_id_4630946736638489729.xml'
s = open(src, encoding='utf-8', newline='').read()
s = sub1(s, r'<transitionPoint>0\.49975574</transitionPoint>', '<transitionPoint>0.64973131</transitionPoint>', 'transitionPoint')
os.makedirs(P + '/etc/displayconfig', exist_ok=True)
open(P + '/etc/displayconfig/display_id_4630946736638489729.xml', 'w', encoding='utf-8', newline='').write(s)

# 2. device features: three AOD keys present in the KiProject munch.xml and missing in the project's
src = 'work/compat-lab/test-images-v2/overlay-product/etc/device_features/munch.xml'
s = open(src, encoding='utf-8', newline='').read()
for k in ('support_aod_notification_animate', 'doze_display_state_supported', 'doze_proximity_check_before_pulse_intent'):
    if 'name="%s"' % k in s:
        sys.exit('already present: ' + k)
add = ''.join('    <bool name="%s">true</bool>\n' % k for k in ('support_aod_notification_animate', 'doze_display_state_supported', 'doze_proximity_check_before_pulse_intent'))
i = s.rindex('</features>')
s = s[:i] + add + s[i:]
os.makedirs(P + '/etc/device_features', exist_ok=True)
open(P + '/etc/device_features/munch.xml', 'w', encoding='utf-8', newline='').write(s)

# 3. geometry overlays (island centred on the punch hole again, owner CP-0593)
os.makedirs(P + '/overlay', exist_ok=True)
for f in ('MunchDeviceAndroidOverlay3.apk', 'MunchDeviceSystemUIOverlay3.apk'):
    shutil.copyfile('work/compat-lab/overlays-munch-v3/out/' + f, P + '/overlay/' + f)

# 4. mi_ext build.prop: international flag
src = 'work/compat-lab/test-images-v2/overlay-mi_ext/etc/build.prop'
s = open(src, encoding='utf-8', newline='').read()
s = sub1(s, r'^ro\.product\.mod_device=munch$', 'ro.product.mod_device=munch_global', 'mod_device')
s = sub1(s, r'^ro\.miui\.build\.region=cn$', 'ro.miui.build.region=global', 'build.region')
os.makedirs(M + '/etc', exist_ok=True)
open(M + '/etc/build.prop', 'w', encoding='utf-8', newline='').write(s)
print('OK')
