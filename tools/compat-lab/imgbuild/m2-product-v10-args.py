#!/usr/bin/env python3
"""Print the rebuild-remove.py argument list for product v10 (milestone 2), built from product v3h.
Run from the project root: removals must exist in the v3h manifest; every overlay file that is new
gets a <path>=<existing sibling> reference for its SELinux label.
"""
import json, os, sys
m = json.load(open('work/compat-lab/product-v3h/out/product.manifest-after.json'))
REMOVE = [
 # CN debloat batch 1 (logs/compat-lab/cn-debloat-batch1.md)
 'data-app/wps-lite', 'data-app/BaiduIME', 'data-app/iFlytekIME', 'data-app/MIUIVirtualSim', 'data-app/VoiceAssistProxy',
 'data-app/MIUIXiaoAiSpeechEngine', 'data-app/OS4VipAccount', 'data-app/MIUIMiDrive',
 # Play Store stub replaced by the real Phonesky; island-height overlay withdrawn (owner feedback CP-0586)
 'priv-app/GooglePlayServicesUpdater', 'overlay/MunchDeviceSysUIPluginOverlay3.apk',
 # CN debloat batch 2 (CP-0587): absent from the Global ROM, no sharedUserId, not persistent
 'app/CarWith', 'app/HybridPlatform', 'app/MINextpay', 'app/UPTsmService', 'app/PaymentService', 'app/MIUIgreenguard', 'app/MSA',
 'app/VoiceTrigger', 'app/XiaoaiRecommendation', 'priv-app/VoiceAssistAndroidT', 'priv-app/MiniGameService', 'priv-app/MiGameCenterSDKService',
]
SIBLING = {'overlay': 'overlay/MunchDeviceAndroidOverlay2.apk', 'app': 'app/MIUIThemeManager/MIUIThemeManager.apk', 'priv-app': 'priv-app/MiuiCamera/MiuiCamera.apk'}
for r in REMOVE:
    if r not in m:
        sys.exit('not in v3h manifest: ' + r)
for s in SIBLING.values():
    if s not in m or any(s.startswith(r + '/') for r in REMOVE):
        sys.exit('bad sibling: ' + s)
O = 'work/compat-lab/product-v10/overlay-product'
refs = []
for dp, _, fns in os.walk(O):
    for f in sorted(fns):
        rel = os.path.relpath(os.path.join(dp, f), O).replace(os.sep, '/')
        if rel not in m:
            refs.append(rel + '=' + SIBLING[rel.split('/')[0]])
print(' '.join(REMOVE + sorted(refs)))
print(len(REMOVE), 'removals', len(refs), 'new files', file=sys.stderr)
