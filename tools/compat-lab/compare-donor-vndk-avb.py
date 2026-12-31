#!/usr/bin/env python3
"""Read-only original Xiaomi17 VNDK34 APEX AVB audit and compare signed payload pubkeys.

Uses source-pinned official AOSP avbtool.py; does NOT infer target OS trusted
APEX keys, certificate policy, linker compatibility or on-device activation.
"""
import hashlib,importlib.util,json,pathlib,subprocess,tempfile,zipfile
TOOL=pathlib.Path('/scripts/aosp-avbtool.py')
SOURCE=pathlib.Path('/donor/apex/com.android.vndk.v34.apex')
OUT=pathlib.Path('/out')
APEX_SHA='e6dce9a41f4709ccc90554609a9d10f9983f3fab7e0acc65ac0871e3e83f182d'
TOOL_SHA='e5a664a38db623da00f080219bc0ee60a640a9dc4a872803616fae4938ac749b'
def shafile(f):
 h=hashlib.sha256()
 with f.open('rb') as r:
  while b:=r.read(1048576):h.update(b)
 return h.hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
if shafile(SOURCE)!=APEX_SHA or shafile(TOOL)!=TOOL_SHA:raise RuntimeError('Source SHA256 changed')
spec=importlib.util.spec_from_file_location('aosp_avb_tool',str(TOOL))
aosp=importlib.util.module_from_spec(spec)
spec.loader.exec_module(aosp)
prior=json.loads((OUT/'avb-signature-and-key-report.json').read_text())
if prior['toolSha256']!=TOOL_SHA:raise RuntimeError('Prior VNDK30 AVB source mismatch')
old=prior['images']['munch-stock']
with tempfile.TemporaryDirectory(prefix='donor-apex-',dir='/tmp') as tmp:
 destination=pathlib.Path(tmp)/'apex_payload.img'
 with zipfile.ZipFile(SOURCE,'r') as z:
  bad=z.testzip()
  if bad:raise RuntimeError('Bad donor APEX CRC '+bad)
  packaged=z.read('apex_pubkey')
  with z.open('apex_payload.img') as r,destination.open('xb') as w:
   while buf:=r.read(1048576):w.write(buf)
 proc=subprocess.run(['python3',str(TOOL),'verify_image','--image',str(destination)],capture_output=True,text=True,timeout=120)
 output=proc.stdout+proc.stderr
 if proc.returncode!=0 or 'Successfully verified footer and SHA256_RSA4096 vbmeta' not in output or 'Successfully verified sha256 hashtree' not in output:
  raise RuntimeError('Official AOSP AVB verify_image failed: '+output[-1500:])
 with destination.open('rb') as f:
  f.seek(-aosp.AvbFooter.SIZE,2)
  footer=aosp.AvbFooter(f.read(aosp.AvbFooter.SIZE))
  f.seek(footer.vbmeta_offset)
  header=aosp.AvbVBMetaHeader(f.read(aosp.AvbVBMetaHeader.SIZE))
  f.seek(footer.vbmeta_offset+aosp.AvbVBMetaHeader.SIZE+header.authentication_data_block_size+header.public_key_offset)
  embedded=f.read(header.public_key_size)
 if not embedded or embedded!=packaged:raise RuntimeError('Packaged donor VNDK34 pubkey differs from signed VBMeta public key')
 report={'source':'Xiaomi17 pudding Android17 VNDK34 APEX',
    'sourceApexSha256':APEX_SHA,'aospToolSha256':TOOL_SHA,'sourceBytes':SOURCE.stat().st_size,
    'payloadSha256':shafile(destination),'payloadBytes':destination.stat().st_size,
    'signedVbmetaPublicKeySha256':sha(embedded),'packagedApexPubkeySha256':sha(packaged),
    'apexPubkeyBytes':len(packaged),'packagedMatchesVbmeta':True,
    'officialAospVbmetaSignaturePass':True,'officialAospHashtreePass':True,
    'matchesMunchStockVndk30AvbPublicKey':sha(embedded)==old['packagedPubkeySha256'],
    'priorMunchStockVndk30AvbPublicKeySha256':old['packagedPubkeySha256'],
    'limits':[
      'Independent AVB signature and hashtree valid under embedded key is not OS trust proof.',
      'Comparing VNDK34 and VNDK30 APEX packaged keys is not APEX manager runtime validation.',
      'APEX APK signing certificate validated separately by Android SDK apksigner.',
      'No firmware sources, APEX packages, or device partitions were changed.']}
 OUT.joinpath('donor-vndk34-avb-key-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
 lines=['# Xiaomi17 Android17 VNDK34 AVB key compared with munch stock VNDK30','',
  '- Authentic AOSP avbtool signature: **PASS**',
  '- SHA256 hashtree: **PASS**',
  '- VNDK34 packaged apex_pubkey equals signed VBMeta public key: **PASS**',
  '- Same packaged AVB key as munch stock VNDK30: **'+str(report['matchesMunchStockVndk30AvbPublicKey'])+'**',
  '- VNDK34 SHA256: '+APEX_SHA,
  '- VNDK34 apex_pubkey SHA256: '+sha(packaged),
  '- Munch VNDK30 apex_pubkey SHA256: '+old['packagedPubkeySha256'],
  '', '## Remaining unknown',
  'AOSP libvintf validation, Android17 APEX manager trust/activation, APEX namespace linking and SELinux neverallow remain unverified or failed.',
  '',
  '## Caveats']+['- '+v for v in report['limits']]
 OUT.joinpath('donor-vndk34-avb-key-comparison.md').write_text('\n'.join(lines)+'\n')
 print('DONOR_VNDK34_AVB=PASS_HASHTREE_PASS',
       'PACKAGE_VBMETA_PUBKEY_MATCH=True',
       'PUBKEY_MATCH_STOCK_VNDK30='+str(report['matchesMunchStockVndk30AvbPublicKey']))
