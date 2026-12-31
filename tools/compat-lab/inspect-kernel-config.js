#!/usr/bin/env node
'use strict';
// Read-only extraction of Linux CONFIG_IKCONFIG from an Android boot v3/v4 image.
// The kernel partition and physical device are never modified.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),zlib=require('zlib');
const root=path.resolve(__dirname,'..','..');
const source=path.join(root,'work','munch','munch_images_OS1.0.15.0.ULMCNXM_14.0','images','boot.img');
const dir=path.join(root,'logs','compat-lab');
function sha(b){return crypto.createHash('sha256').update(b).digest('hex')}
if(!fs.existsSync(source))throw Error('Missing stock munch boot img');
const b=fs.readFileSync(source);
if(b.toString('ascii',0,8)!=='ANDROID!')throw Error('Unexpected image magic');
const ver=b.readUInt32LE(40),n=b.readUInt32LE(8),offset=4096;
if(ver!==3&&ver!==4)throw Error('Only Android boot v3/v4');
if(n<100000||n>120*1048576||offset+n>b.length)throw Error('Kernel boundaries invalid');
const k=b.subarray(offset,offset+n);
if(k.toString('ascii',56,60)!=='ARMd')throw Error('Not a decompressed ARM64 Image');
const start=Buffer.from('IKCFG_ST'),end=Buffer.from('IKCFG_ED');
const starts=[],ends=[];
for(let at=-1;(at=k.indexOf(start,at+1))>=0;)starts.push(at);
for(let at=-1;(at=k.indexOf(end,at+1))>=0;)ends.push(at);
const report={input:'verified munch China stock boot.img',kernelSize:n,
 bootHeaderVersion:ver,kernelSha256:sha(k),configurationIconfigMarkers:{start:starts,end:ends},
 extracted:false,reason:null,configSha256:null,configCount:0,assumptionLimits:[
 'CONFIG_IKCONFIG may be compiled out; marker absence cannot prove any CONFIG_ value.',
 'A string-search over ARM64 Image is not a runtime kernel config test.',
 'No phone, bootloader, partition or source image was modified.'
 ]};
const output=path.join(dir,'munch-kernel-ikconfig-audit.json');
if(starts.length===1&&ends.length===1&&ends[0]>starts[0]+start.length){
 const payload=k.subarray(starts[0]+start.length,ends[0]);
 try{
  const inflated=zlib.gunzipSync(payload,{maxOutputLength:16*1048576});
  const text=inflated.toString('utf8');
  if(!text.includes('CONFIG_')||text.length<1000)throw Error('Unexpected decoded content');
  const count=text.split(/\r?\n/).filter(x=>x.startsWith('CONFIG_')||x.startsWith('# CONFIG_')).length;
  const cfg=path.join(dir,'munch-kernel-extracted.config');
  if(fs.existsSync(cfg))throw Error('Refuse overwrite kernel config');
  fs.writeFileSync(cfg,text,{flag:'wx'});
  report.extracted=true;report.configSha256=sha(inflated);report.configCount=count;
  report.configPath='logs/compat-lab/munch-kernel-extracted.config';
 }catch(e){report.reason='IKCONFIG decompression failed: '+e.message;}
}else{
 report.reason='Kernel CONFIG_IKCONFIG magic absent or ambiguous; cannot derive kernel config from boot.img';
}
fs.writeFileSync(output,JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({markerStarts:starts,markerEnds:ends,extracted:report.extracted,configCount:report.configCount,reason:report.reason},null,2));
