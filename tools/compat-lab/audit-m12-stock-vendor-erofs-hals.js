#!/usr/bin/env node
'use strict';
// M12: offline EROFS source directory and inode metadata audit. Strictly no
// full ROM extraction, decompression, binary exec or device/firmware mutation.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=x=>path.join(root,x);
const need=(ok,msg)=>{if(!ok)throw Error('M12 authentic vendor EROFS audit fail closed: '+msg)};
const read=x=>fs.readFileSync(at(x)),json=x=>JSON.parse(read(x).toString('utf8'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
function fileHash(p){const fd=fs.openSync(p,'r'),b=Buffer.alloc(4*1024*1024),h=crypto.createHash('sha256');let pos=0;try{
 const total=fs.fstatSync(fd).size;
 while(pos<total){const n=fs.readSync(fd,b,0,Math.min(b.length,total-pos),pos);need(n>0,'image EOF');h.update(b.subarray(0,n));pos+=n}
 return h.digest('hex');
}finally{fs.closeSync(fd)}}
const srcImage='work/munch/partitions/vendor_a.img',
 copyImage='work/compat-lab/m12-stock-vendor-source/vendor_a.img';
const prev=json('logs/compat-lab/stock-vendor-apk-audit-v1.json');
const expected='8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2';
need(prev.sourceImageSha256===expected&&prev.sourceImage==='work/munch/partitions/vendor_a.img',
 'original vendor historical APK source provenance changed');
const meta=json('logs/munch_super_metadata.json');
const part=meta.partitions.find(p=>p.name==='vendor_a');
need(part&&part.bytes===1127686144&&meta.sparse&&
 meta.metadata.checksum.geometry&&meta.metadata.checksum.header&&meta.metadata.checksum.tables,
 'verified sparse liblp vendor original bytes changed');
need(fs.statSync(at(srcImage)).size===part.bytes&&fs.statSync(at(copyImage)).size===part.bytes,
 'vendor original/copy length invalid');
const oldSha=fileHash(at(srcImage)),copySha=fileHash(at(copyImage));
need(oldSha===expected&&copySha===expected,'independently extracted OEM vendor EROFS source SHA differs');
const fd=fs.openSync(at(srcImage),'r');
const readAt=(o,n)=>{need(Number.isSafeInteger(o)&&o>=0&&n>=0&&o+n<=part.bytes,'read past source vendor');
 const b=Buffer.alloc(n);if(n)need(fs.readSync(fd,b,0,n,o)===n,'short read vendor data');return b};
const superblock=readAt(1024,128);
need(superblock.readUInt32LE(0)===0xe0f5e1e2,'invalid original OEM EROFS magic');
const blockBits=superblock[12],blockSize=2**blockBits;
const rootNid=superblock.readUInt16LE(14),metaBlock=superblock.readUInt32LE(40);
need(blockBits===12&&blockSize===4096&&rootNid>0,'unexpected OEM EROFS superblock geometry');
const inodeCache=new Map(),dirCache=new Map();
function inode(nid){
 need(Number.isSafeInteger(nid)&&nid>0&&nid<part.bytes/32,'inode NID out of bounds');
 if(inodeCache.has(nid))return inodeCache.get(nid);
 const off=metaBlock*blockSize+nid*32;const h=readAt(off,64);
 const format=h.readUInt16LE(0),xattrCount=h.readUInt16LE(2),mode=h.readUInt16LE(4);
 const extent=(format&1)===1;const layout=(format>>1)&7,headBytes=extent?64:32;
 need([0,1,2,3,4].includes(layout),'unknown inode layout');
 const size=extent?Number(h.readBigUInt64LE(8)):h.readUInt32LE(8);
 need(Number.isSafeInteger(size)&&size>=0&&size<=part.bytes,'invalid inode size');
 const rawBlock=h.readUInt32LE(16);
 const attrBytes=xattrCount===0?0:12+(xattrCount-1)*4;
 const result={nid,inodeOffset:off,format,mode:'0o'+mode.toString(8),
  kind:(mode&0xf000)===0x4000?'directory':(mode&0xf000)===0x8000?'file':
  (mode&0xf000)===0xa000?'symlink':'other',
  layout,size,rawBlock,inodeBytes:headBytes,xattrBytes:attrBytes};
 inodeCache.set(nid,result);return result;
}
function readUncompressed(entry,maxBytes=1048576){
 need(entry.size<=maxBytes,'requested EROFS payload exceeds cap');
 need(entry.layout===0||entry.layout===2,'compressed or other layout not decoded');
 const full=entry.layout===0?Math.ceil(entry.size/blockSize):Math.floor(entry.size/blockSize);
 const tail=entry.size-full*blockSize;
 const chunks=[];
 if(full){
  need(entry.rawBlock!==0xffffffff,'missing raw block for uncompressed EROFS payload');
  chunks.push(readAt(entry.rawBlock*blockSize,Math.min(entry.size,full*blockSize)));
 }
 if(tail){
  need(entry.layout===2,'unhandled tail without inline layout');
  const off=(entry.inodeOffset+entry.inodeBytes+entry.xattrBytes+3)&~3;
  need(off%blockSize+tail<=blockSize,'inline data spans EROFS block boundary');
  chunks.push(readAt(off,tail));
 }
 const b=Buffer.concat(chunks);
 need(b.length===entry.size,'uncompressed data length mismatch');
 return b;
}
function directory(nid){
 if(dirCache.has(nid))return dirCache.get(nid);
 const entry=inode(nid);need(entry.kind==='directory','not directory nid '+nid);
 need(entry.size<=8*1024*1024,'directory too large');
 const results=[];
 const full=entry.layout===2?Math.floor(entry.size/blockSize):Math.ceil(entry.size/blockSize);
 const tail=entry.layout===2?entry.size-full*blockSize:0;
 need(entry.layout===0||entry.layout===2,'compressed directories unsupported');
 // Every EROFS directory block has its own dirent array whose first nameoff
 // determines its number of entries; first 12 bytes contain the first dirent.
 for(let i=0;i<full+(tail?1:0);i++){
  let b;
  if(i<full){
   need(entry.rawBlock!==0xffffffff,'directory full block without raw address');
   b=readAt((entry.rawBlock+i)*blockSize,entry.layout===0?
    Math.min(blockSize,entry.size-i*blockSize):blockSize);
  }else{
   const o=(entry.inodeOffset+entry.inodeBytes+entry.xattrBytes+3)&~3;
   need(o%blockSize+tail<=blockSize,'inline dir tail crossing block');
   b=readAt(o,tail);
  }
  if(!b.length)continue;
  need(b.length>=12,'directory record too short');
  const direntsOffset=b.readUInt16LE(8);
  need(direntsOffset>0&&direntsOffset%12===0&&direntsOffset<=b.length,'dirent nameoff invalid');
  const count=direntsOffset/12;
  for(let j=0;j<count;j++){
   const start=j*12;
   const childNid=Number(b.readBigUInt64LE(start));
   const nameoff=b.readUInt16LE(start+8),next=j+1<count?b.readUInt16LE(start+20):b.length;
   need(nameoff>=direntsOffset&&nameoff<next&&next<=b.length,'dirent name bounds');
   const name=b.subarray(nameoff,next).toString('utf8').replace(/\0.*$/s,'');
   need(name.length>0&&!name.includes('/')&&name.length<=255,'invalid EROFS entry name');
   results.push({name,nid:childNid,fileType:b[start+10]});
  }
 }
 need(results.filter(x=>x.name==='.'&&x.nid===nid).length===1,'directory missing dot self');
 const names=new Set();
 for(const item of results){need(!names.has(item.name),'duplicate dirent name');names.add(item.name)}
 dirCache.set(nid,results);return results;
}
function lookup(rel){
 if(!rel)return {path:'/',...inode(rootNid)};
 need(!rel.includes('..')&&!rel.includes('\\')&&!rel.startsWith('/'),'unsafe directory lookup');
 let id=rootNid;
 const steps=rel.split('/').filter(Boolean);
 for(const [i,comp] of steps.entries()){
  const found=directory(id).find(x=>x.name===comp);
  if(!found)return null;id=found.nid;
  if(i<steps.length-1&&inode(id).kind!=='directory')return null;
 }
 return {path:rel,...inode(id)};
}
const required=['bin','bin/hw','lib64','lib64/hw','lib','lib/hw','etc','etc/init','etc/vintf',
 'firmware','firmware_mnt','bt_firmware'];
const roots=Object.fromEntries(required.map(x=>[x,lookup(x)]));
need(roots.bin?.kind==='directory'&&roots['bin/hw']?.kind==='directory'&&
 roots.lib64?.kind==='directory'&&roots['etc/init']?.kind==='directory',
 'OEM vendor expected binary and init paths not readable');
const exact=[
 'bin/hw/android.hardware.biometrics.fingerprint@2.1-service',
 'bin/hw/android.hardware.wifi@1.0-service',
 'etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc',
 'etc/init/android.hardware.wifi@1.0-service.rc',
 'etc/init/init.fpc1540_ko.rc',
 'etc/init/init.gf_spi_ko.rc'
];
const exactRecords=exact.map(x=>({path:x,entry:lookup(x)}));
const scanRoot=(rel,maxDepth,match)=>{
 const start=lookup(rel);if(!start||start.kind!=='directory')return {root:rel,available:!!start,count:0,items:[]};
 let count=0;const hits=[];const visited=new Set(),queue=[{rel,nid:start.nid,depth:0}];
 while(queue.length){
  const d=queue.shift();need(!visited.has(d.nid),'recursive source EROFS link/directory cycle');visited.add(d.nid);
  const listing=directory(d.nid);
  for(const item of listing){
   if(item.name==='.'||item.name==='..')continue;
   count++;need(count<=30000,'bounded EROFS audit too many entries');
   const relpath=d.rel+'/'+item.name,stat=inode(item.nid);
   if(match.test(relpath))hits.push({path:relpath,kind:stat.kind,bytes:stat.size,
    layout:stat.layout,nid:stat.nid,
    nodePresentOnlyNotDecompressedOrELFValidated:true});
   if(stat.kind==='directory'&&d.depth<maxDepth)queue.push({rel:relpath,nid:stat.nid,depth:d.depth+1});
  }
 }
 return {root:rel,available:true,count,items:hits.sort((a,b)=>a.path.localeCompare(b.path))};
};
const matching=/(fingerprint|fpc|goodix|fortsense|wifi|wlan|qca|wcnss|bdwlan|board[-_.]|cld|btfw|ath|cnss)/i;
const subtrees=[
 ['bin/hw',0,matching],['lib64/hw',0,matching],['lib/hw',0,matching],
 ['lib64',0,matching],['lib',0,matching],['firmware',5,matching],
 ['firmware_mnt',4,matching],['bt_firmware',4,matching],
 ['etc/firmware',4,matching],['etc/wifi',5,matching],
 ['etc/init',0,matching]
];
const branches=subtrees.map(([p,depth,regex])=>scanRoot(p,depth,regex));
need(branches.find(x=>x.root==='bin/hw').count>0&&
 branches.find(x=>x.root==='lib64').count>0,'missing actual vendor binary roots');
const report={
 status:'M12_STOCK_VENDOR_EROFS_FULL_BINARY_PATHS_AND_WIFI_FIRMWARE_INDEX_SOURCE_ONLY',
 sourceVendorAPath:srcImage,sourceCopyImagePath:copyImage,
 originalStockVendorAPartitionSha256:oldSha,independentFromSuperVendorCopySha256:copySha,
 originalStockVendorAPartitionBytes:part.bytes,
 fsMetadata:{magic:'0xe0f5e1e2',blockBits,blockBytes:blockSize,rootNid,metaBlock,
  sourceCompressedRegularFilesNotDecompressed:true},
 originalVendorHalManifestReportSha256:sha(read('logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json')),
 rootEntries:directory(rootNid).filter(x=>!['.','..'].includes(x.name)).map(x=>({
  path:x.name,kind:inode(x.nid).kind,bytes:inode(x.nid).size})),
 inspectedRoots:roots,exactOriginalVendorHalAndRcPaths:exactRecords,subtreeSearch:branches,
 boundedInodeCount:inodeCache.size,boundedDirectoryCount:dirCache.size,
 originalImageReadOnly:true,originalVendorHalBinaryMetadataChecked:true,
 originalVendorHalExecutableELFNeededDependenciesVerified:false,
 originalVendorWlanFirmwareCalibrationFileContentsVerified:false,
 actualLiveHalBootedOrLoaded:false,actualSelectedHardwareVariantUnknown:true,
 allOld44KOsAbiCompatible:false,allOriginal28InitActionsRuntimeMigrated:false,
 originalOrTrialFirmwareImageModified:false,deviceTouched:false,notFlashable:true,
 releaseDecision:'NO_GO_VENDOR_HAL_BINARY_DEPENDENCIES_AND_WIFI_FIRMWARE_UNVERIFIED'
};
const dest='logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json';
const md='logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.md';
const lines=[
 '# M12 — authentic stock K40S vendor_a EROFS binary-path / Wi-Fi firmware metadata index',
 '',
 'Original stock vendor_a 1,127,686,144 bytes SHA256 '+oldSha+'. Independent source vendor_a extraction SHA256 '+copySha+'. Both EROFS verified. This **lists real EROFS inode entries directly**, not only vendor init/VINTF metadata directory.',
 '',
 '## Exact HAL and init paths in original vendor_a',
 '| Expected path | Exists in authentic vendor_a EROFS? | Inode data layout | Size |',
 '|---|---|---|---:|',
 ...exactRecords.map(x=>'| '+x.path+' | '+(x.entry?'YES':'NO')+' | '+(x.entry?x.entry.layout:'—')+' | '+(x.entry?x.entry.size:'—')+' |'),
 '',
 '## Source bounded root scans',
 '| Root | Exists | Entries enumerated | Matching fingerprint/WLAN/firmware names |',
 '|---|---|---:|---:|',
 ...branches.map(x=>'| '+x.root+' | '+x.available+' | '+x.count+' | '+x.items.length+' |'),
 '',
 ...branches.flatMap(x=>x.items.length?['### '+x.root,...x.items.map(a=>'- '+a.path+' ('+a.kind+', '+a.bytes+' bytes, layout='+a.layout+')'),'']:[]),
 '',
 'A real EROFS inode and file-size path **proves image presence**, not that a compressed file was decompressed, the ELF NEEDED/ABI is satisfiable on Android17, Wi-Fi firmware calibration matches hardware, a HAL service starts or an old KO can load.',
 '',
 'No source vendor image, DTBO, boot, SELinux, device or phone modification, and no flashing.',
 ''
].join('\n');
const jbytes=Buffer.from(JSON.stringify(report,null,2)+'\n'),mbytes=Buffer.from(lines);
if(process.argv.includes('--verify')){
 need(read(dest).equals(jbytes),'saved vendor EROFS JSON changed');
 need(read(md).equals(mbytes),'saved EROFS MD changed');
}else{
 need(!fs.existsSync(at(dest))&&!fs.existsSync(at(md)),'refuse overwrite archived M12 source reports');
 fs.writeFileSync(at(dest),jbytes);fs.writeFileSync(at(md),mbytes);
}
fs.closeSync(fd);
console.log(JSON.stringify({status:report.status,hal:exactRecords.map(x=>({p:x.path,found:!!x.entry,
 kind:x.entry?.kind,size:x.entry?.size,layout:x.entry?.layout})),
 branches:branches.map(x=>({p:x.root,count:x.count,matches:x.items.length})),
 sha:oldSha,notFlashable:true}));
