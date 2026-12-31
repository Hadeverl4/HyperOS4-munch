#!/usr/bin/env python3
"""Read-only authenticated provenance extraction of donor Android17 Runtime APEX.

Extracts only apex_payload.img and apex_pubkey from verified source archive;
no APK, AVB, ROM or device changes.
"""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path('/source')
SOURCE=ROOT/'system/apex/com.android.runtime.apex'
OUT=pathlib.Path('/out')
LOG=pathlib.Path('/log')
EXPECTED_SHA='021646695ba127260ea9cc96df6c924edfeb86ba783781a9cc276db232443fc4'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1048576):h.update(b)
 return h.hexdigest()
if sha(SOURCE)!=EXPECTED_SHA:raise RuntimeError('Unexpected source SHA256')
if OUT.exists() and list(OUT.iterdir()):raise RuntimeError('Refuse overwrite existing runtime output')
OUT.mkdir(parents=True,exist_ok=True)
manifest={'source':'Verified Xiaomi17 pudding Android17 system apex com.android.runtime.apex',
 'sourceSha256':EXPECTED_SHA,'sourceBytes':SOURCE.stat().st_size,'files':{},'format':None,
 'limits':['ZIP CRC and filesystem extraction are integrity observations, not APEX platform trust/ABI runtime.',
           'Original ROM/APEX image has not been changed.']}
with zipfile.ZipFile(SOURCE,'r') as z:
 bad=z.testzip()
 if bad:raise RuntimeError('Bad APEX ZIP CRC '+bad)
 for name in ['apex_payload.img','apex_pubkey']:
  if name not in z.namelist():raise RuntimeError('Missing '+name)
  dest=OUT/name
  with z.open(name) as source,dest.open('xb') as sink:
   while b:=source.read(1048576):sink.write(b)
  manifest['files'][name]={'bytes':dest.stat().st_size,'sha256':sha(dest)}
payload=OUT/'apex_payload.img'
with payload.open('rb') as r:
 r.seek(1024)
 chunk=r.read(64)
 if len(chunk)<64:raise RuntimeError('APEX payload too small')
 if chunk[:4]==bytes.fromhex('e2e1f5e0'):manifest['format']='EROFS'
 elif chunk[56:58]==bytes.fromhex('53ef'):manifest['format']='EXT4'
 else:raise RuntimeError('APEX payload filesystem magic unknown')
LOG.mkdir(parents=True,exist_ok=True)
(LOG/'donor-runtime-apex-source.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('RUNTIME_SOURCE_SHA256_VERIFIED',EXPECTED_SHA,'FILES',len(manifest['files']),'FORMAT',manifest['format'])
