#!/usr/bin/env node
'use strict';
// Read-only inventory of APEX package ZIP headers and extracted stock ODM.
// This does not unpack/activate APEX, invoke checkvintf, or modify any firmware.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..'),rel=p=>path.join(root,p);
const groups={
 'donor-system': 'work/compat-lab/donor-system-full/system/apex',
 'donor-system_ext': 'work/compat-lab/donor-system_ext-full/apex',
 'stock-system': 'work/compat-lab/stock-system-full/system/apex',
 'stock-system_ext': 'work/compat-lab/stock-system_ext-full/apex'
};
function assert(x,msg){if(!x)throw Error('APEX/ODM INVENTORY FAILURE: '+msg)}
async function sha256(file){
 return new Promise((resolve,reject)=>{
  const h=crypto.createHash('sha256'),s=fs.createReadStream(file,{highWaterMark:1024*1024});
  s.on('data',b=>h.update(b));s.on('error',reject);s.on('end',()=>resolve(h.digest('hex')));
 });
}
function zipDirectory(file){
 const fd=fs.openSync(file,'r');
 try{
  const size=fs.fstatSync(fd).size,tailLen=Math.min(size,65557);
  const tail=Buffer.alloc(tailLen);
  fs.readSync(fd,tail,0,tailLen,size-tailLen);
  let eocd=-1;
  for(let i=tailLen-22;i>=0;i--){
   if(tail.readUInt32LE(i)===0x06054b50 && i+22+tail.readUInt16LE(i+20)===tailLen){eocd=i;break}
  }
  assert(eocd>=0,'EOCD not found: '+file);
  const entries=tail.readUInt16LE(eocd+10),cdSize=tail.readUInt32LE(eocd+12),cdOffset=tail.readUInt32LE(eocd+16);
  assert(entries!==0xffff&&cdSize!==0xffffffff&&cdOffset!==0xffffffff,'ZIP64 not supported: '+file);
  assert(cdOffset+cdSize<=size&&cdSize<64*1024*1024,'Malformed central directory: '+file);
  const cd=Buffer.alloc(cdSize);
  fs.readSync(fd,cd,0,cdSize,cdOffset);
  const names=[];let off=0;
  for(let i=0;i<entries;i++){
   assert(off+46<=cd.length&&cd.readUInt32LE(off)===0x02014b50,'Bad central directory: '+file);
   const n=cd.readUInt16LE(off+28),extra=cd.readUInt16LE(off+30),comment=cd.readUInt16LE(off+32);
   assert(off+46+n+extra+comment<=cd.length,'Truncated name: '+file);
   names.push(cd.subarray(off+46,off+46+n).toString('utf8'));
   off+=46+n+extra+comment;
  }
  assert(off===cd.length,'Extra data after central directory: '+file);
  return {zipEntries:names.length,hasApexPayloadImage:names.includes('apex_payload.img'),hasOriginalApex:names.includes('original_apex'),hasApexManifestPb:names.includes('apex_manifest.pb')};
 }finally{fs.closeSync(fd)}
}
async function inventory(){
 const apex={};let total=0;
 for(const [label,dir] of Object.entries(groups)){
  assert(fs.existsSync(rel(dir)),'Source APEX dir missing: '+dir);
  const entries=fs.readdirSync(rel(dir),{withFileTypes:true})
   .filter(e=>e.isFile()&&/\.(capex|apex)$/.test(e.name)).map(e=>e.name).sort();
  apex[label]=[];
  for(const name of entries){
   const file=rel(path.join(dir,name)),stat=fs.statSync(file);
   const zip=zipDirectory(file);
   apex[label].push({name,source:path.join(dir,name).replaceAll('\\','/'),bytes:stat.size,sha256:await sha256(file),...zip});
   total++;
  }
 }
 const odmImage='work/munch/partitions/odm_a.img';
 const odmRoot='work/compat-lab/stock-odm-full',sourceRoot=rel(odmRoot);
 assert(fs.existsSync(sourceRoot)&&fs.existsSync(rel(odmImage)),'Verified original ODM source/extraction missing');
 const walk=(dir)=>fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>{
  const full=path.join(dir,e.name);return e.isDirectory()?walk(full):e.isFile()?[path.relative(sourceRoot,full).replaceAll('\\','/')]:[];
 });
 const odmFiles=walk(sourceRoot).sort();
 const odmVintf=odmFiles.filter(x=>/(^|\/)etc\/vintf\//i.test(x));
 const stage=JSON.parse(fs.readFileSync(rel('work/compat-lab/checkvintf-input-v1/manifest.json'),'utf8'));
 assert(stage.status==='OFFLINE_STAGING_ONLY_INCOMPLETE_APEX_NOT_CHECKVINTF'&&stage.files.length===86,'Staging invariant changed');
 return {
  status:'OFFLINE_APEX_ARCHIVE_INVENTORY_ONLY_PAYLOADS_NOT_ACTIVATED',
  genuineCheckvintfRun:false,apexdHostRun:false,doNotFlash:true,
  sources:apex,totalApexArchives:total,
  originalStockOdm:{sourceImage:odmImage,sourceImageSha256:await sha256(rel(odmImage)),extractedRoot:odmRoot,extractedFiles:odmFiles.length,extractedVintfPaths:odmVintf},
  staging:{inputManifest:'work/compat-lab/checkvintf-input-v1/manifest.json',fileCount:86,hasOdmDirectory:fs.existsSync(rel('work/compat-lab/checkvintf-input-v1/root/odm')),hasAppexActivatedVintf:false},
  caveats:[
   'APEX ZIP central directory and archive SHA256 only; cannot establish inner payload VINTF fragments',
   'No APEX was decompressed, activated by apexd_host or merged into VINTF staging',
   'Stock ODM EROFS extracted with fsck.erofs exit 0 in CP-0171, not on a live device',
   'Donor product/vendor and SKU-specific APEX inventories are not complete',
   'Host checkvintf binary has not been obtained or executed'
  ]
 };
}
function markdown(r){
 const lines=['# APEX archive + original stock ODM source inventory','','**Source-only inventory. NOT a VINTF, APEX activation, ROM or boot PASS.**','',
 '| Source partition | ZIP APEX/CAPEX count | Size (MiB) |','|---|---:|---:|'];
 for(const [label,rows] of Object.entries(r.sources)){
  lines.push('| '+label+' | '+rows.length+' | '+(rows.reduce((s,x)=>s+x.bytes,0)/1048576).toFixed(1)+' |');
 }
 lines.push('','Total original APEX/CAPEX archives: **'+r.totalApexArchives+'** (central-directory parsed; full-file SHA256 recorded in JSON).','',
 'Original munch ODM image SHA256: `'+r.originalStockOdm.sourceImageSha256+'`.',
 'Stock ODM full EROFS extraction: **'+r.originalStockOdm.extractedFiles+' files**, **'+r.originalStockOdm.extractedVintfPaths.length+' files under etc/vintf/**. Source package is not staged under `root/odm`.', '',
 'Still missing: per-APEX payload extraction and VINTF fragment discovery, authenticated `apexd_host` activation, donor product/vendor and SKU-dependent properties; kernel/HAL/runtime verification.',
 '',
 'Archive integrity + ZIP entry listing is NOT equivalent to payload verification or platform trust. Do not claim Android17 hybrid compatibility, build a flashable ROM or alter the phone.',
 '','Re-run read-only source checksum inventory: `node tools/compat-lab/inventory-apex-odm.js --verify`.','');
 return lines.join('\n');
}
(async()=>{
 const r=await inventory();
 const jsonPath=rel('logs/compat-lab/apex-odm-source-inventory.json');
 const mdPath=rel('logs/compat-lab/apex-odm-source-inventory.md');
 if(process.argv.includes('--verify')){
  const old=JSON.parse(fs.readFileSync(jsonPath,'utf8'));
  assert(JSON.stringify(old)===JSON.stringify(r),'Live archive ZIP/SHA256/ODM inventory differs from recorded report');
  assert(fs.readFileSync(mdPath,'utf8')===markdown(r),'Markdown report differs');
  console.log('PASS: source provenance '+r.totalApexArchives+' archives, original ODM '+r.originalStockOdm.extractedFiles+' files, no VINTF/flash PASS');
 }else{
  assert(!fs.existsSync(jsonPath)&&!fs.existsSync(mdPath),'Refuse to overwrite previous inventory');
  fs.writeFileSync(jsonPath,JSON.stringify(r,null,2)+'\n',{flag:'wx'});
  fs.writeFileSync(mdPath,markdown(r),{flag:'wx'});
  console.log('SAVED: '+r.totalApexArchives+' APEX archives, ODM '+r.originalStockOdm.extractedFiles+' files, doNotFlash=true');
 }
})().catch(e=>{console.error(e.message);process.exit(1)});
