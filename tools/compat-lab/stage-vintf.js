#!/usr/bin/env node
'use strict';
// Prepare a reproducible read-only VINTF staging filesystem from previously
// extracted firmware configs. Does not modify sources or produce flash images.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const dest=path.join(root,'work','compat-lab','vintf-staging-v1');
const reportPath=path.join(root,'logs','compat-lab','vintf-staging-v1.json');
if(fs.existsSync(dest)||fs.existsSync(reportPath)){console.error('REFUSE OVERWRITE: staging or report already exists');process.exit(2);}
const mappings=[
 ['system/etc/vintf','logs/vintf/unpacked/pudding-system/system/etc/vintf'],
 ['system_ext/etc/vintf','logs/vintf/unpacked/pudding-system_ext/etc/vintf'],
 ['product/etc/vintf','logs/vintf/unpacked/pudding-product/etc/vintf'],
 ['vendor/etc/vintf','logs/vintf/unpacked/munch-vendor/etc/vintf'],
 ['system/build.prop','logs/vintf/unpacked/pudding-system/system/build.prop'],
 ['vendor/build.prop','logs/vintf/unpacked/munch-vendor/build.prop']
];
const records=[];
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function collect(src,dst){
 const stat=fs.statSync(src);
 if(stat.isSymbolicLink())throw Error('Refuse symbolic link '+src);
 if(stat.isDirectory())for(const e of fs.readdirSync(src,{withFileTypes:true})){
  if(e.isSymbolicLink())throw Error('Refuse symlink '+e.name);
  collect(path.join(src,e.name),path.join(dst,e.name));
 }else if(stat.isFile()){
  const data=fs.readFileSync(src);
  fs.mkdirSync(path.dirname(dst),{recursive:true});
  fs.writeFileSync(dst,data,{flag:'wx'});
  records.push({path:path.relative(dest,dst).replaceAll('\\','/'),bytes:data.length,sha256:sha(data),from:path.relative(root,src).replaceAll('\\','/')});
 }
}
for(const [to,from]of mappings){
 const abs=path.join(root,from);
 if(!fs.existsSync(abs))throw Error('Missing required input '+from);
}
fs.mkdirSync(dest,{recursive:true});
for(const [to,from]of mappings) collect(path.join(root,from),path.join(dest,to));
const result={status:'STATIC_STAGING_NOT_FLASHABLE',base:{system:'pudding Android17 HyperOS4',vendor:'munch China Android14'},
 extractedSources:mappings,files:records,filesCount:records.length,knownGaps:[
 'No live target kernel config or complete device VINTF fragment set from additional partitions/APEX',
 'ODM partition provides no /etc/vintf directory in audited source',
 'Not yet passed authentic libvintf checkvintf tool',
 'Do not flash or modify source ROM images']};
fs.mkdirSync(path.dirname(reportPath),{recursive:true});
fs.writeFileSync(reportPath,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log('WROTE '+dest+' FILES='+records.length+' REPORT='+reportPath);
