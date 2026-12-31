#!/usr/bin/env node
'use strict';
// Static-only VINTF stage incorporating original munch FCM5 into Android17 donor.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const old=path.join(root,'work','compat-lab','vintf-staging-v1');
const dest=path.join(root,'work','compat-lab','vintf-staging-v2');
const file=path.join(root,'logs','compat-lab','vintf-staging-v2.json');
const fcm=path.join(root,'logs','vintf','unpacked','munch-system','system','etc','vintf','compatibility_matrix.5.xml');
if(!fs.existsSync(old)||!fs.existsSync(fcm))throw Error('Missing source');
if(fs.existsSync(dest)||fs.existsSync(file))throw Error('REFUSE OVERWRITE staging v2');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const prior=JSON.parse(fs.readFileSync(path.join(root,'logs','compat-lab','vintf-staging-v1.json'),'utf8'));
for(const f of prior.files){
 const input=path.join(old,f.path);
 if(!fs.existsSync(input)||sha(fs.readFileSync(input))!==f.sha256)throw Error('Old stage changed: '+f.path);
}
fs.cpSync(old,dest,{recursive:true,force:false,errorOnExist:true});
const relative='system/etc/vintf/compatibility_matrix.5.xml';
const out=path.join(dest,relative);
fs.copyFileSync(fcm,out,fs.constants.COPYFILE_EXCL);
const bytes=fs.readFileSync(fcm);
if(sha(bytes)!==sha(fs.readFileSync(out)))throw Error('FCM5 mismatch');
const records=prior.files.concat([{
 path:relative,bytes:bytes.length,sha256:sha(bytes),
 from:'logs/vintf/unpacked/munch-system/system/etc/vintf/compatibility_matrix.5.xml'
}]);
const result={
 status:'STATIC_SANDBOX_WITH_LEGACY_FCM5_NOT_FLASHABLE',
 rationale:'Restore source-accurate FCM5 matrix from munch China HyperOS1 Android14, without editing any donor or device image.',
 sourceStages:['vintf-staging-v1','original munch-system compatibility_matrix.5.xml'],
 matchingTargetLevel:'5',
 kernelVersionBranchesDeclared:['4.14.180','4.19.110','5.4.61'],
 files:records,
 filesCount:records.length,
 gates:{
  fcm5XmlPresent:'PASS_FILE_PRESENCE_ONLY',
  officialCheckvintf:'NOT_RUN',
  kernelConfig:'NOT_AVAILABLE',
  hardwareHalCompatibility:'UNKNOWN',
  policyNeverallow:'FAIL_IN_SEPARATE_LAB',
  flashable:'NO'
 },
 caveat:'Do not assume Android17 accepts the legacy FCM5 matrix. Requires actual libvintf matching, kernel config and complete APEX/ODM HAL fragments.'
};
fs.writeFileSync(file,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log('STAGED_V2 files='+records.length+' fcm5_bytes='+bytes.length+' fcm5_sha='+sha(bytes));
