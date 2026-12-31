#!/usr/bin/env python3
"""M2.3 survey (read-only, host): classify the packages installed on the device under M2.2
(logs/compat-lab/m22-device/packages.txt, `pm list packages -f`) against the official Global HyperOS 4 ROM of the
Xiaomi 17 (logs/compat-lab/global-hos4-packages-v1.json).
Output: logs/compat-lab/m23-global-survey-v1.json + .md
Classes: SAME_PATH (same package, same APK path -> assumed same build line, to be hash-checked at build time),
OTHER_FLAVOUR (same package, other path in Global -> replace candidate), CN_ONLY (not in Global), GLOBAL_ONLY (not on device).
"""
import collections, json, re

dev = {}
for line in open('logs/compat-lab/m22-device/packages.txt', encoding='utf-8'):
    m = re.match(r'package:(.+)=([^=\s]+)\s*$', line)
    if m: dev[m.group(2)] = m.group(1)
glob = collections.defaultdict(list)
for x in json.load(open('logs/compat-lab/global-hos4-packages-v1.json', encoding='utf-8')):
    if x['package']: glob[x['package']].append(x)

def skip(pkg, path):
    return ('/overlay/' in path or path.startswith(('/vendor/', '/odm/', '/apex/', '/data/app/~~')) or '.overlay' in pkg
            or pkg.startswith('com.hyperos4munch.'))

def norm(p):  # /product/app/X/X.apk and product/app/X/X.apk -> comparable
    p = p.lstrip('/')
    return re.sub(r'^system/system/', 'system/', p)

rows = []
for pkg, path in sorted(dev.items()):
    if skip(pkg, path): continue
    g = glob.get(pkg)
    if not g: cls = 'CN_ONLY'
    else:
        gp = [norm(x['path']) for x in g]
        cls = 'SAME_PATH' if norm(path) in gp else 'OTHER_FLAVOUR'
    main = max(g, key=lambda x: x['bytes']) if g else None
    rows.append({'package': pkg, 'class': cls, 'devicePath': path, 'globalPath': main and main['path'], 'globalVersion': main and main['versionName'],
                 'globalBytes': main and main['bytes']})
for pkg, g in sorted(glob.items()):
    if pkg in dev: continue
    main = max(g, key=lambda x: x['bytes'])
    if '/overlay/' in '/' + main['path'] or '.overlay' in pkg: continue
    rows.append({'package': pkg, 'class': 'GLOBAL_ONLY', 'devicePath': None, 'globalPath': main['path'], 'globalVersion': main['versionName'], 'globalBytes': main['bytes']})
cnt = collections.Counter(r['class'] for r in rows)
json.dump({'status': 'SURVEY_ONLY_PATH_BASED_NOT_HASH_CHECKED', 'counts': cnt, 'rows': rows}, open('logs/compat-lab/m23-global-survey-v1.json', 'w', encoding='utf-8'), indent=1)
with open('logs/compat-lab/m23-global-survey-v1.md', 'w', encoding='utf-8', newline='\n') as f:
    f.write('# M2.3 survey: device (M2.2) packages vs official Global HyperOS 4 (Xiaomi 17)\n\nPath based, not hash checked. Counts: %s\n' % dict(cnt))
    for c in ('OTHER_FLAVOUR', 'CN_ONLY', 'GLOBAL_ONLY', 'SAME_PATH'):
        f.write('\n## %s (%d)\n\n| package | device path | global path | global version | MB |\n|---|---|---|---|---|\n' % (c, cnt[c]))
        for r in rows:
            if r['class'] == c:
                f.write('| %s | %s | %s | %s | %s |\n' % (r['package'], r['devicePath'] or '', r['globalPath'] or '', r['globalVersion'] or '', ('%.0f' % (r['globalBytes'] / 1e6)) if r['globalBytes'] else ''))
print(dict(cnt))
for c in ('OTHER_FLAVOUR', 'CN_ONLY', 'GLOBAL_ONLY'):
    print('==', c)
    for r in rows:
        if r['class'] == c: print('  %-48s %-62s %s' % (r['package'], (r['devicePath'] or '-')[:62], (r['globalPath'] or '-')[:70]))
