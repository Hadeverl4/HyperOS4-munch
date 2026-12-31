#!/usr/bin/env python3
"""Offline AOSP avbtool signature + hashtree verification, packaged vs embedded pubkey."""
import hashlib,importlib.util,json,pathlib,subprocess
TOOL=pathlib.Path('/scripts/aosp-avbtool.py')
BASE=pathlib.Path('/input')
OUT=pathlib.Path('/out')
EXPECTED='e5a664a38db623da00f080219bc0ee60a640a9dc4a872803616fae4938ac749b'
def sha(data):return hashlib.sha256(data).hexdigest()
if sha(TOOL.read_bytes())!=EXPECTED:raise RuntimeError('Source AOSP tool changed')
spec=importlib.util.spec_from_file_location('aosp_avb_source',str(TOOL))
avb=importlib.util.module_from_spec(spec)
spec.loader.exec_module(avb)
report={'toolSha256':EXPECTED,'status':'SIGNED_PAYLOAD_AND_PACKAGED_PUBLIC_KEY_MATCH_NOT_ANDROID17_TRUST','images':{},
 'caveats':['Self-signature and hashtree integrity are verified, but not OS trust of public key.',
  'Outer APK certificate verification is not performed.',
  'AOSP Android17 APEX activation and linker namespace compatibility remain untested.',
  'No source partition, APEX archive, or physical device changed.']}
for name in ['munch-stock','kiproject']:
    folder=BASE/name
    image=folder/'apex_payload.img'
    pub=folder/'apex_pubkey'
    if not image.is_file() or not pub.is_file():raise RuntimeError('Missing AVB input '+name)
    proc=subprocess.run(['python3',str(TOOL),'verify_image','--image',str(image)],text=True,
                        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    log=proc.stdout+proc.stderr
    if proc.returncode!=0 or 'Successfully verified footer and SHA256_RSA4096 vbmeta' not in log or 'Successfully verified sha256 hashtree' not in log:
        raise RuntimeError('AVB verification failed '+name+': '+log[-1000:])
    with image.open('rb') as f:
        f.seek(-avb.AvbFooter.SIZE,2)
        footer=avb.AvbFooter(f.read(avb.AvbFooter.SIZE))
        f.seek(footer.vbmeta_offset)
        header=avb.AvbVBMetaHeader(f.read(avb.AvbVBMetaHeader.SIZE))
        offset=footer.vbmeta_offset+avb.AvbVBMetaHeader.SIZE+header.authentication_data_block_size+header.public_key_offset
        f.seek(offset)
        embedded=f.read(header.public_key_size)
    packaged=pub.read_bytes()
    if len(embedded)!=header.public_key_size or embedded!=packaged:raise RuntimeError('Public key mismatch '+name)
    # Streaming payload SHA256 avoids loading >100 MB in one allocation
    digest=hashlib.sha256()
    with image.open('rb') as f:
        while chunk:=f.read(1048576):digest.update(chunk)
    report['images'][name]={
      'payloadSize':image.stat().st_size,'payloadSha256':digest.hexdigest(),
      'packagedPubkeySha256':sha(packaged),'embeddedPubkeySha256':sha(embedded),
      'pubkeyBytes':len(packaged),'pubkeyExactMatch':True,'algorithmType':header.algorithm_type,
      'vbmetaOffset':footer.vbmeta_offset,'vbmetaSize':footer.vbmeta_size,
      'officialSignatureVerified':True,'hashtreeVerified':True,'stdout':log.strip().splitlines()}
    print(name,'AVB_SIGNATURE_PASS HASHTREE_PASS PUBKEY_EXACT_MATCH',len(packaged),flush=True)
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'avb-signature-and-key-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
lines=['# Original munch and KiProject VNDK30 APEX payload AVB verification',
  '', 'AOSP official avbtool verified both VBMeta RSA signatures and SHA256 hashtrees.',
  'Both embedded VBMeta keys match their packaged apex_pubkey bytes exactly.',
  '', 'This is NOT confirmation that Android17 trusts the APEX signer, its APK certificate, or will activate the APEX.',
  '', '| Check | Munch stock | KiProject |',
  '|---|---|---|','| VBMeta signature | PASS | PASS |','| SHA256 hashtree | PASS | PASS |',
  '| Embedded key equals apex_pubkey | PASS | PASS |','| APK signer trust on Android17 | UNKNOWN | UNKNOWN |',
  '| Android17 APEX activation | UNTESTED | UNTESTED |','']
for name,detail in report['images'].items():
    lines.extend(['## '+name,'',
       '- Payload SHA256: '+detail['payloadSha256'],
       '- Public key SHA256: '+detail['packagedPubkeySha256'],
       '- VBMeta offset: '+str(detail['vbmetaOffset']),
       '- Public key bytes: '+str(detail['pubkeyBytes'])])
lines.extend(['','## Caveats']+['- '+c for c in report['caveats']])
(OUT/'avb-signature-and-key-report.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
