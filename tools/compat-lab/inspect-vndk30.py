#!/usr/bin/env python3
"""Read-only APEX / ext4 payload inventory. Never executes the contents."""
import json, zipfile, hashlib, subprocess, pathlib, tempfile, os, re, sys
src=pathlib.Path('/ref/com.android.vndk.v30.apex')
out=pathlib.Path('/out/vndk30-inventory.json')
if not src.is_file(): raise RuntimeError("Missing source APEX")
def parse_pb(b):
    def read_varint(p):
        val=0
        for i in range(10):
            v=b[p];p+=1
            val|=(v&127)<<(i*7)
            if not v&128:return val,p
        raise ValueError('Oversized varint')
    p=0; fields={}
    while p<len(b):
        tag,p=read_varint(p);field,wire=tag>>3,tag&7
        if wire==0: val,p=read_varint(p)
        elif wire==2:
            length,p=read_varint(p)
            if length>len(b)-p:raise ValueError('Bad protobuf length')
            val=b[p:p+length];p+=length
        elif wire==5:val=b[p:p+4];p+=4
        elif wire==1:val=b[p:p+8];p+=8
        else:raise ValueError('Unsupported protobuf wire')
        fields.setdefault(field,[]).append(val)
    return {'name':fields.get(1,[b''])[0].decode('utf8','replace'),
            'version':fields.get(2,[None])[0],
            'versionName':fields.get(5,[b''])[0].decode('utf8','replace')}
with zipfile.ZipFile(src,'r') as z, tempfile.TemporaryDirectory() as tmp:
    bad=z.testzip()
    if bad: raise RuntimeError('ZIP CRC failure: '+bad)
    inf={i.filename:{'bytes':i.file_size,'compressedBytes':i.compress_size} for i in z.infolist()}
    manifest=parse_pb(z.read('apex_manifest.pb'))
    payload=pathlib.Path(tmp)/'apex_payload.img'
    with z.open('apex_payload.img') as r,payload.open('wb') as w:
        for part in iter(lambda:r.read(1048576),b''):w.write(part)
    with payload.open('rb') as f:
        f.seek(1024);superblock=f.read(1024)
    if superblock[56:58]!=b'\x53\xef':
        raise RuntimeError('Payload is not ext4: '+superblock[56:58].hex())
    top={}
    for folder in ['/','/lib','/lib64','/etc']:
        p=subprocess.run(['debugfs','-R','ls -p '+folder,str(payload)],capture_output=True,text=True,timeout=25)
        top[folder]={'exitCode':p.returncode,
                    'lines':p.stdout.splitlines()[:150],
                    'stderr':p.stderr.splitlines()[:3]}
    report={
        'input':str(src),'apexBytes':src.stat().st_size,
        'apexSha256':hashlib.sha256(src.read_bytes()).hexdigest(),
        'apexManifest':manifest,'zipEntries':inf,
        'ext4':{'magic':'53ef','payloadBytes':payload.stat().st_size,
                'blockSize':1024 << superblock[24],
                'inodes':int.from_bytes(superblock[0:4],'little'),
                'blocksLo':int.from_bytes(superblock[4:8],'little')},
        'debugfsDirectories':top,
        'scope':'Read-only structural inventory only; does not validate APEX signature or Android dynamic linker behavior.'
    }
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('APEX:',manifest,'ext4 payload bytes:',payload.stat().st_size)
    for name,v in top.items():
        print('DIR',name,'exit=',v['exitCode'],'entries=',len(v['lines']))
    print('JSON:',out)
