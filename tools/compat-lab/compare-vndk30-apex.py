#!/usr/bin/env python3
"""Read-only compare stock munch vs KiProject VNDK30 APEX integrity and ELF dependencies."""
import hashlib,json,pathlib,zipfile
ROOTS={
 'stock':pathlib.Path('/stock/apex/com.android.vndk.v30.apex'),
 'KiProject':pathlib.Path('/reference/com.android.vndk.v30.apex')}
AUDITS={
 'stock':pathlib.Path('/out/munch-stock-vndk30-elf-audit.json'),
 'KiProject':pathlib.Path('/out/vndk30-elf-audit.json')}
OUT=pathlib.Path('/out')
def sha(data):return hashlib.sha256(data).hexdigest()
def file_sha(p):
 digest=hashlib.sha256()
 with p.open('rb') as f:
  while data:=f.read(1048576):digest.update(data)
 return digest.hexdigest()
summary={}
for label,path in ROOTS.items():
 if not path.is_file():raise RuntimeError(f'Missing {label} APEX')
 audit=json.loads(AUDITS[label].read_text())
 with zipfile.ZipFile(path,'r') as z:
  failed=z.testzip()
  if failed:raise RuntimeError(f'{label} bad ZIP CRC at {failed}')
  inventory={}
  for info in z.infolist():
   if info.filename.endswith('/'):continue
   with z.open(info) as f:
    digest=hashlib.sha256()
    while data:=f.read(1048576):digest.update(data)
   inventory[info.filename]={
    'sha256':digest.hexdigest(),'bytes':info.file_size,
    'compressedBytes':info.compress_size}
 archs={}
 for arch in ['lib','lib64']:
  libs=audit['architectures'][arch]['libraries']
  archs[arch]={name:{
      'needed':sorted(values.get('needed',[])),
      'soname':values.get('soname'),
      'elfClass':values.get('elfClass'),'eMachine':values.get('eMachine')
     } for name,values in libs.items()}
 fileHash=file_sha(path)
 if fileHash!=audit['sourceApexSha256']:
  raise ValueError(label+' source APEX SHA changed after ELF inspection')
 summary[label]={
  'sourceApexSha256':fileHash,'size':path.stat().st_size,
  'files':inventory,'architectures':archs,
  'payloadBytes':audit['payloadBytes'],'structuralErrors':audit['errors']}
diff={'source':'Verified Android14 munch fastboot system_ext vs KiProject reference APEX',
      'status':'STRUCTURAL_RESEARCH_ONLY_NOT_SIGNATURE_VERIFIED',
      'sources':{},'zipFiles':{},'elfComparison':{},'limits':[
       'ZIP CRC and payload/ELF structure do not verify AVB payload signatures or APEX APK certificate trust.',
       'The presence of all VNDK30 library names does not establish linker namespaces or Android17 runtime activation.',
       'No source ROM, APEX package, or device modified.'
      ]}
for name,s in summary.items():
 pub=s['files'].get('apex_pubkey')
 manifest=s['files'].get('apex_manifest.pb')
 payload=s['files'].get('apex_payload.img')
 diff['sources'][name]={'apexSHA256':s['sourceApexSha256'],'size':s['size'],
  'payloadBytes':s['payloadBytes'],'pubkeySha256':pub['sha256'] if pub else None,
  'manifestSha256':manifest['sha256'] if manifest else None,
  'payloadSha256':payload['sha256'] if payload else None,
  'archiveEntries':len(s['files'])}
allZip=sorted(set(summary['stock']['files'])|set(summary['KiProject']['files']))
for name in allZip:
 a=summary['stock']['files'].get(name);b=summary['KiProject']['files'].get(name)
 diff['zipFiles'][name]={'stock':a,'KiProject':b,'identical':a is not None and b is not None and a['sha256']==b['sha256']}
for arch in ['lib','lib64']:
 a=summary['stock']['architectures'][arch];b=summary['KiProject']['architectures'][arch]
 ka,kb=set(a),set(b)
 common=ka&kb
 different=[name for name in sorted(common) if a[name]!=b[name]]
 diff['elfComparison'][arch]={
  'stockLibraryCount':len(ka),'KiProjectLibraryCount':len(kb),
  'stockOnly':sorted(ka-kb),'KiProjectOnly':sorted(kb-ka),
  'commonNames':len(common),
  'dependencyOrSonameDifferences':different,
  'dependencyOrSonameDifferencesCount':len(different)}
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'vndk30-stock-vs-kiproject.json').write_text(json.dumps(diff,indent=2)+'\n',encoding='utf8')
lines=['# VNDK30 APEX comparison: original munch vs KiProject','',
 '**Structural and cryptographic hash comparison ONLY. No APK/APEX signer verification or runtime tests.**','',
 '| Attribute | Munch stock | KiProject |','|---|---|---|']
for attr in ['size','payloadBytes','apexSHA256','pubkeySha256','manifestSha256','payloadSha256','archiveEntries']:
 a=diff['sources']['stock'][attr];b=diff['sources']['KiProject'][attr]
 lines.append(f'| {attr} | {a} | {b} |')
lines.extend(['','## ELF dependency inventory comparison','','| Architecture | Stock | KiProject | Library names shared | DT_NEEDED/SONAME structural differences |','|---|---:|---:|---:|---:|'])
for arch,stats in diff['elfComparison'].items():
 lines.append(f"| {arch} | {stats['stockLibraryCount']} | {stats['KiProjectLibraryCount']} | {stats['commonNames']} | {stats['dependencyOrSonameDifferencesCount']} |")
 if stats['dependencyOrSonameDifferences']:
  lines.append('- '+arch+' differing samples: '+', '.join(stats['dependencyOrSonameDifferences'][:20]))
lines.extend(['','## ZIP archive content equality'])
for name,record in diff['zipFiles'].items():
 lines.append(f"- {name}: {'identical' if record['identical'] else 'DIFFERENT or missing'}")
lines.extend(['','## Limits'])
lines.extend('- '+x for x in diff['limits'])
(OUT/'vndk30-stock-vs-kiproject.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
for x in ['stock','KiProject']:print(x,'APEX SHA',diff['sources'][x]['apexSHA256'],'pubkey SHA',diff['sources'][x]['pubkeySha256'])
for arch,stats in diff['elfComparison'].items():print(arch,'libraries',stats['commonNames'],'dependencyDifferences',stats['dependencyOrSonameDifferencesCount'])
