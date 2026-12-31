#!/usr/bin/env node
'use strict';
// Offline-only experiment bundle: copies 30.0 compatibility files and VNDK30 APEX.
// This is NOT a ROM build, OTA update, or flash image. No installer is generated.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const dest=path.join(root,'work','compat-lab','patchset-v1');
const shaFile=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const entries=[
 ['system/etc/selinux/mapping/30.0.cil','logs/reference-ki/unpacked/ki-system/system/etc/selinux/mapping/30.0.cil'],
 ['system/etc/selinux/mapping/30.0.compat.cil','logs/reference-ki/unpacked/ki-system/system/etc/selinux/mapping/30.0.compat.cil'],
 ['system_ext/etc/selinux/mapping/30.0.cil','logs/reference-ki/unpacked/ki-system_ext/etc/selinux/mapping/30.0.cil'],
 ['system_ext/etc/selinux/mapping/30.0.compat.cil','logs/reference-ki/unpacked/ki-system_ext/etc/selinux/mapping/30.0.compat.cil'],
 ['product/etc/selinux/mapping/30.0.cil','logs/reference-ki/unpacked/ki-product/etc/selinux/mapping/30.0.cil'],
 ['system_ext/apex/com.android.vndk.v30.apex','work/compat-lab/com.android.vndk.v30.apex']
];
const platformPairs=[
 ['platform','logs/vintf/unpacked/pudding-system/system/etc/selinux/plat_sepolicy.cil','logs/reference-ki/unpacked/ki-system/system/etc/selinux/plat_sepolicy.cil'],
 ['system_ext','logs/vintf/unpacked/pudding-system_ext/etc/selinux/system_ext_sepolicy.cil','logs/reference-ki/unpacked/ki-system_ext/etc/selinux/system_ext_sepolicy.cil'],
 ['product','logs/vintf/unpacked/pudding-product/etc/selinux/product_sepolicy.cil','logs/reference-ki/unpacked/ki-product/etc/selinux/product_sepolicy.cil']
];
function main(){
 const check=process.argv.includes('--verify');
 if(!check && fs.existsSync(dest))throw Error('REFUSE OVERWRITE '+dest);
 const compare=platformPairs.map(([name,donor,ref])=>{
  const a=path.join(root,donor),b=path.join(root,ref);
  if(!fs.existsSync(a)||!fs.existsSync(b))throw Error('Missing policy input '+name);
  return {component:name,donorSha256:shaFile(a),referenceSha256:shaFile(b),identical:shaFile(a)===shaFile(b)};
 });
 if(check){
  const mf=JSON.parse(fs.readFileSync(path.join(dest,'manifest.json'),'utf8'));
  for(const e of mf.files){
   const f=path.join(dest,e.path);if(!fs.existsSync(f))throw Error('Missing staged file '+e.path);
   if(shaFile(f)!==e.sha256||fs.statSync(f).size!==e.bytes)throw Error('Altered staged file '+e.path);
  }
  console.log('PASS: staged files sha256 and sizes match manifest; count='+mf.files.length);
  return;
 }
 for(const [,src] of entries)if(!fs.existsSync(path.join(root,src)))throw Error('Missing reference file '+src);
 fs.mkdirSync(dest,{recursive:true});
 const output=[];
 for(const [to,from] of entries){
  const source=path.join(root,from),target=path.join(dest,to);
  fs.mkdirSync(path.dirname(target),{recursive:true});
  fs.copyFileSync(source,target,fs.constants.COPYFILE_EXCL);
  const srcHash=shaFile(source),dstHash=shaFile(target);
  if(srcHash!==dstHash)throw Error('Copy hash mismatch '+to);
  output.push({path:to,source:from,sha256:dstHash,bytes:fs.statSync(target).size});
 }
 const manifest={
  name:'Experimental SELinux30 and VNDK30 compatibility overlay (NOT_FLASHABLE)',
  status:'BLOCKED_DO_NOT_INTEGRATE_OR_FLASH',
  sources:{reference:'research/kiproject-HOS4-port-hongkong.zip',framework:'Xiaomi17 pudding Android17',vendor:'munch China Android14'},
  files:output,
  platformPolicyComparison:compare,
  gates:[
   {name:'host SELinux CIL syntax + linking secilc3.11 -N',status:'PASS_DIAGNOSTIC_ONLY'},
   {name:'strict SELinux neverallow',status:'FAIL',details:'316 conflicts in both China and KiProject vendor variants'},
   {name:'framework FCM5 / checkvintf',status:'BLOCKED',details:'framework FCM level5 absent; checkvintf not yet run'},
   {name:'kernel / hardware HAL',status:'UNKNOWN'},
   {name:'VNDK APEX signature trust + linker namespaces',status:'UNKNOWN'},
   {name:'complete build and device boot',status:'NOT_ATTEMPTED'}
  ],
  forbiddenByDefault:['flash','erase','disable_encryption','disable_selinux_enforcing','disable_neverallow','patch_android_signature_checks','auto_root','overclock'],
  note:'Directory is a research bundle, not a valid Android image or OTA. No flash script supplied.'
 };
 fs.writeFileSync(path.join(dest,'manifest.json'),JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
 const note=[
  '# Experimental compatibility patchset (NOT FLASHABLE)',
  '',
  'Contains six unmodified files copied from the locally verified KiProject reference image. All hashes appear in manifest.json.',
  'The actual platform SELinux CIL is byte-identical between reference and donor, BUT system_ext and product CIL are NOT identical. This bundle has not been proven compatible.',
  '',
  '## BLOCKERS',
  '- Strict SELinux 3.11 neverallow failed with 316 compiler diagnostic blocks.',
  '- Framework FCM 5 is missing; no successful official checkvintf result.',
  '- Hardware, dynamic linking, APEX signer trust and device boot remain untested.',
  '',
  'This is intentionally a directory without lpmake/fastboot/recovery installer. DO NOT FLASH.',
  '',
  'Re-verify integrity: node tools/compat-lab/stage-patchset.js --verify',
  ''
 ].join('\n');
 fs.writeFileSync(path.join(dest,'STATUS.md'),note,{flag:'wx'});
 console.log('Created NON-FLASHABLE patchset files='+output.length+' bytes='+output.reduce((s,e)=>s+e.bytes,0)+' policyComparisons='+JSON.stringify(compare.map(x=>[x.component,x.identical])));
}
try{main()}catch(e){console.error(e.message);process.exit(1)}
