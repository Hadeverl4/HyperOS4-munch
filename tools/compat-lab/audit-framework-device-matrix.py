#!/usr/bin/env python3
"""Offline HIDL/SDK/VNDK declarations; NOT full AOSP checkvintf."""
import hashlib,json,pathlib,re,xml.etree.ElementTree as ET
D=pathlib.Path('/donor'); S=pathlib.Path('/stock'); R=pathlib.Path('/reference'); O=pathlib.Path('/out')
matrix=D/'vendor/etc/vintf/compatibility_matrix.xml'
variants={
 'pudding-Android17-donor':[D/'system/etc/vintf/manifest.xml',D/'system_ext/etc/vintf/manifest.xml'],
 'munch-Android14-stock':[S/'munch-system/system/etc/vintf/manifest.xml',S/'munch-system_ext/etc/vintf/manifest.xml'],
 'KiProject-reference':[R/'ki-system/system/etc/vintf/manifest.xml',R/'ki-system_ext/etc/vintf/manifest.xml']}
def read(path):
 if not path.exists():raise FileNotFoundError(str(path))
 try:
  return ET.parse(path).getroot()
 except ET.ParseError as exc:
  raise ValueError('Invalid XML source '+str(path)+' first_bytes='+path.read_bytes()[:20].hex()+' error='+str(exc)) from exc
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def hal_instances(hal):
 result=[]
 for fq in hal.findall('fqname'):
  m=re.fullmatch(r'@(\d+)\.(\d+)::([^/]+)/(.+)',(fq.text or '').strip())
  if m:result.append((int(m[1]),int(m[2]),m[3],m[4]))
 for version in hal.findall('version'):
  m=re.fullmatch(r'(\d+)\.(\d+)(?:-(\d+))?',(version.text or '').strip())
  if not m:continue
  for iface in hal.findall('interface'):
   for instance in iface.findall('instance'):
    if iface.findtext('name') and instance.text:
     result.append((int(m[1]),int(m[2]),iface.findtext('name'),instance.text.strip()))
 return result
def hal_reqs(hal):
 name=(hal.findtext('name') or '').strip(); opt=hal.get('optional')=='true'
 return [dict(name=name,major=a,minor=b,interface=c,instance=d,optional=opt) for a,b,c,d in hal_instances(hal)]
v=read(matrix)
if v.tag!='compatibility-matrix' or v.get('type')!='device':raise ValueError('Not device matrix')
req=[x for h in v.findall('hal') for x in hal_reqs(h)]
vndk=sorted((x.text or '').strip() for x in v.findall('vendor-ndk/version'))
sdk=sorted((x.text or '').strip() for x in v.findall('system-sdk/version'))
if not vndk or not sdk or len(req)<5:raise ValueError('Incomplete device matrix input')
report={'matrixSha256':sha(matrix),'vndkRequested':vndk,'systemSdkRequested':sdk,'requiredHalCount':sum(not x['optional'] for x in req),
 'optionalHalCount':sum(x['optional'] for x in req),'frameworks':{},
 'limitations':['HIDL same-major and later-minor compatibility approximation, NOT libvintf.',
 'APEX-supplied VINTF fragments are omitted: missing HAL in these files is not a confirmed runtime failure.',
 'VNDK XML declarations alone are not proof of signed and activated VNDK30 APEX or linker compatibility.',
 'No device, ROM image, or protected source modified.']}
for label,manifest_paths in variants.items():
 offerings=[]; system_sdk=set(); declared_ndk=set(); unparseable=[]
 # Android also declares per-service HALs in etc/vintf/manifest/*.xml.
 expanded=[]
 for main in manifest_paths:
  expanded.append(main)
  folder=main.parent/'manifest'
  if folder.is_dir():expanded.extend(sorted(folder.glob('*.xml')))
 for p in expanded:
  try:
   doc=read(p)
  except ValueError as exc:
   # A malformed fragment is a genuine source anomaly. Do not rewrite
   # it or treat it as valid; flag it separately in the audit.
   if p in manifest_paths:raise
   unparseable.append({'source':str(p),'sha256':sha(p),'reason':str(exc)})
   continue
  if doc.tag!='manifest' or doc.get('type')!='framework':raise ValueError('Bad manifest '+str(p))
  declared_ndk.update((x.text or '').strip() for x in doc.findall('vendor-ndk/version'))
  system_sdk.update((x.text or '').strip() for x in doc.findall('system-sdk/version'))
  for hal in doc.findall('hal'):
   if hal.get('format','hidl')!='hidl':continue
   max_level=hal.get('max-level')
   if max_level and max_level.isdigit() and int(max_level)<5:continue
   for a,b,c,d in hal_instances(hal):
    offerings.append(dict(name=(hal.findtext('name') or '').strip(),major=a,minor=b,interface=c,instance=d,source=str(p)))
 checked=[]
 for item in req:
  matched=[h for h in offerings if h['name']==item['name'] and h['major']==item['major']
           and h['minor']>=item['minor'] and h['interface']==item['interface'] and h['instance']==item['instance']]
  checked.append({**item,'declared':bool(matched),'matchingManifestEntries':matched})
 missing=[x for x in checked if not x['optional'] and not x['declared']]
 report['frameworks'][label]={'manifestHashes':{str(p):sha(p) for p in expanded},
  'mainManifestCount':len(manifest_paths),'fragmentManifestCount':len(expanded)-len(manifest_paths),
  'unparseableFragments':unparseable,
  'vndkDeclared':sorted(declared_ndk),'vndkRequirementDeclared':all(x in declared_ndk for x in vndk),
  'systemSdkDeclared':sorted(system_sdk),'systemSdkRequirementDeclared':all(x in system_sdk for x in sdk),
  'requiredDeclared':sum(x['declared'] for x in checked if not x['optional']),
  'missingRequiredHalDeclarations':missing,'allRequirements':checked}
O.mkdir(parents=True,exist_ok=True)
(O/'framework-device-matrix-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
lines=['# Munch device matrix vs extracted framework manifests and per-service fragments (offline)', '',
 '**INCOMPLETE: Not checkvintf; APEX-provided manifests not yet included.**',
 '', 'Requested VNDK versions: '+', '.join(vndk)+'. Requested System SDK versions: '+', '.join(sdk),
 '', '| Framework | Fragment XML files | Required HIDL declared | Required HIDL absent after fragments | VNDK declaration satisfied | System SDK declaration satisfied |',
 '|---|---:|---:|---:|---|---|']
for label,entry in report['frameworks'].items():
 lines.append(f"| {label} | {entry['fragmentManifestCount']} | {entry['requiredDeclared']} | {len(entry['missingRequiredHalDeclarations'])} | {entry['vndkRequirementDeclared']} | {entry['systemSdkRequirementDeclared']} |")
for label,entry in report['frameworks'].items():
 lines.extend(['','## '+label+' missing HALs (extracted configs only)'])
 for x in entry['missingRequiredHalDeclarations']:
  lines.append(f"- {x['name']}@{x['major']}.{x['minor']}::{x['interface']}/{x['instance']}")
 if entry['unparseableFragments']:
  lines.extend(['','### Invalid XML fragments (not silently normalized)'])
  for frag in entry['unparseableFragments']:
   lines.append('- '+frag['source']+' SHA256 '+frag['sha256']+': '+frag['reason'])
lines.extend(['','## Limitations'])
lines.extend('- '+s for s in report['limitations'])
(O/'framework-device-matrix-audit.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
for label,entry in report['frameworks'].items():
 print(label,'required_declared',entry['requiredDeclared'],
       'missing',len(entry['missingRequiredHalDeclarations']),
       'VNDK',entry['vndkDeclared'],'sdk_ok',entry['systemSdkRequirementDeclared'])
