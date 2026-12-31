#!/usr/bin/env python3
"""Extract (no execution) source APEX payload and public key for official avbtool verification."""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path('/ref')
OUT=pathlib.Path('/out')
INPUT={
 'munch-stock':(ROOT/'stock-system_ext-full/apex/com.android.vndk.v30.apex','11f1adb99e5eb4b5d0f2956bfd7917fb1d82dec695f3c73e794e40db3ed8ae1e'),
 'kiproject':(ROOT/'com.android.vndk.v30.apex','acc061023e1db91fe870a3fbbdfbaffe165557508a8962eaf8155b8f23c7e0f7')
}
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while chunk:=f.read(1048576):h.update(chunk)
 return h.hexdigest()
if OUT.exists() and any(OUT.iterdir()):raise RuntimeError('REFUSE overwrite avb-audit directory')
OUT.mkdir(parents=True,exist_ok=True)
index={'apexArchiveSources':{},'extracted':{}}
for name,(source,expected) in INPUT.items():
 if sha_file(source)!=expected:raise ValueError('Unexpected source SHA256 '+name)
 with zipfile.ZipFile(source,'r') as z:
  if z.testzip():raise RuntimeError('ZIP CRC failed '+name)
  index['apexArchiveSources'][name]={'source':str(source),'bytes':source.stat().st_size,'sha256':expected}
  folder=OUT/name
  folder.mkdir()
  for entry in ['apex_payload.img','apex_pubkey']:
   if entry not in z.namelist():raise RuntimeError('Missing '+entry)
   target=folder/entry
   with z.open(entry) as src,target.open('xb') as dst:
    while chunk:=src.read(1048576):dst.write(chunk)
   index['extracted'][str(folder.name)+'/'+entry]={'bytes':target.stat().st_size,'sha256':sha_file(target)}
  print(name,'payload',index['extracted'][name+'/apex_payload.img']['bytes'],'pubkeySHA256',index['extracted'][name+'/apex_pubkey']['sha256'],flush=True)
(OUT/'extraction-manifest.json').write_text(json.dumps(index,indent=2)+'\n',encoding='utf8')
print('Done offline extraction. No APEX or ROM source changed.')
