#!/usr/bin/env node
'use strict';
// Non-flashable source-provenance overlay: copy files only, never patch ROM images.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const dest=path.join(root,'work','compat-lab','patchset-v2');
const entries=[
 ['system/etc/selinux/mapping/30.0.cil','logs/reference-ki/unpacked/ki-system/system/etc/selinux/mapping/30.0.cil','KiProject modified mapping'],
 ['system/etc/selinux/mapping/30.0.compat.cil','logs/reference-ki/unpacked/ki-system/system/etc/selinux/mapping/30.0.compat.cil','KiProject modified mapping'],
 ['system_ext/etc/selinux/mapping/30.0.cil','logs/reference-ki/unpacked/ki-system_ext/etc/selinux/mapping/30.0.cil','KiProject modified mapping'],
 ['system_ext/etc/selinux/mapping/30.0.compat.cil','logs/reference-ki/unpacked/ki-system_ext/etc/selinux/mapping/30.0.compat.cil','KiProject modified mapping'],
 ['product/etc/selinux/mapping/30.0.cil','logs/reference-ki/unpacked/ki-product/etc/selinux/mapping/30.0.cil','KiProject modified mapping'],
 ['system/etc/vintf/compatibility_matrix.5.xml','logs/vintf/unpacked/munch-system/system/etc/vintf/compatibility_matrix.5.xml','Original munch China FCM5'],
 ['system_ext/apex/com.android.vndk.v30.apex','work/compat-lab/stock-system_ext-full/apex/com.android.vndk.v30.apex','Original munch China VNDK30 APEX']
];
function hash(f){const h=crypto.createHash('sha256'),fd=fs.openSync(f,'r');try{let off=0;const buf=Buffer.alloc(1024*1024);for(;;){const n=fs.readSync(fd,buf,0,buf.length,off);if(!n)break;h.update(buf.subarray(0,n));off+=n;}}finally{fs.closeSync(fd);}return h.digest('hex')}
function check(){
 const mf=JSON.parse(fs.readFileSync(path.join(dest,'manifest.json'),'utf8'));
 if(mf.status!=='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH'||mf.files.length!==entries.length)throw Error('Invalid patchset manifest status/count');
 for(const f of mf.files){
  const staged=path.join(dest,f.path),source=path.join(root,f.source);
  if(!fs.existsSync(staged)||!fs.existsSync(source))throw Error('Missing stage or source '+f.path);
  if(fs.statSync(staged).size!==f.bytes||hash(staged)!==f.sha256||hash(source)!==f.sha256)throw Error('Source or stage changed '+f.path);
 }
 console.log('PASS: patchset-v2 7 SHA256 source/stage pairs, NOT FLASHABLE');
}
function create(){
 if(fs.existsSync(dest))throw Error('REFUSE overwrite '+dest);
 for(const [to,from] of entries){if(!fs.existsSync(path.join(root,from)))throw Error('Missing verified source '+from);}
 const kernel=JSON.parse(fs.readFileSync(path.join(root,'logs','compat-lab','munch-fcm5-kernel-config.json'),'utf8'));
 const apex=JSON.parse(fs.readFileSync(path.join(root,'logs','compat-lab','vndk30-stock-vs-kiproject.json'),'utf8'));
 if(kernel.result!=='STATIC_CONFIG_PASS'||kernel.totalApplicableRequirements!==262||apex.status!=='STRUCTURAL_RESEARCH_ONLY_NOT_SIGNATURE_VERIFIED')throw Error('Source research gates inconsistent');
 fs.mkdirSync(dest,{recursive:true});
 const files=[];
 for(const [to,from,provenance] of entries){
  const input=path.join(root,from),output=path.join(dest,to);
  fs.mkdirSync(path.dirname(output),{recursive:true});
  fs.copyFileSync(input,output,fs.constants.COPYFILE_EXCL);
  const s=hash(input),d=hash(output);
  if(s!==d)throw Error('Copy failed SHA256 '+to);
  files.push({path:to,source:from,provenance,bytes:fs.statSync(output).size,sha256:d});
 }
 const mf={
  name:'HyperOS4 munch experimental native-source compatibility patchset V2 — NOT FLASHABLE',
  status:'BLOCKED_DO_NOT_INTEGRATE_OR_FLASH',
  contentPolicy:'Unmodified source files only. No source ROM/partition modification or executable flashing scripts.',
  files,priorPatchset:'work/compat-lab/patchset-v1',
  comparisons:{
   kernelConfig:'logs/compat-lab/munch-fcm5-kernel-config.json',
   vndkApex:'logs/compat-lab/vndk30-stock-vs-kiproject.json',
   policy:'logs/compat-lab/mapping30-compiler-comparison.json',
   frameworkDeviceMatrix:'logs/compat-lab/framework-device-matrix-audit.json'
  },
  gates:[
   {name:'Copy integrity',status:'PASS',details:'Seven SHA256-matched source files'},
   {name:'FCM5 boot config',status:'PASS_DIAGNOSTIC_ONLY',details:'262/262 applicable kernel constraints; no hardware runtime'},
   {name:'Strict SELinux neverallow',status:'FAIL',details:'KiProject mappings + munch vendor 316 errors; original mappings 314 errors'},
   {name:'Munch VNDK30 APEX',status:'PASS_STRUCTURE_ONLY',details:'572 ELF libraries, ZIP CRC PASS; source APEX pubkey bytes same as KiProject, signer trust NOT VERIFIED'},
   {name:'Donor system_ext VNDK30 manifest declaration',status:'MISSING',details:'Android17 original framework manifest declares VNDK34, not VNDK30. No spoofed declaration created.'},
   {name:'Official libvintf checkvintf',status:'NOT_RUN',details:'APEX manifest fragments and complete runtime environment unavailable'},
   {name:'Android17 HAL/device boot',status:'NOT_TESTED'}
  ],
  doNotDeploy:true
 };
 fs.writeFileSync(path.join(dest,'manifest.json'),JSON.stringify(mf,null,2)+'\n',{flag:'wx'});
 fs.writeFileSync(path.join(dest,'STATUS.md'),[
  '# V2 source-tracked HyperOS4 compatibility overlay — NOT FLASHABLE','',
  'Original Xiaomi17 Android17 system remains unchanged. This staging contains five KiProject-modified SELinux mapping files, munch stock FCM5 and munch stock VNDK30 APEX.',
  'It is NOT an Android partition image, installable OTA, or confirmed booting ROM. No installer, fastboot script or AVB modification is included.','',
  '## Blocking issues',
  '- Strict SELinux neverallow policy compile still fails (316 mapping-reference violations).',
  '- Donor system_ext manifest does not declare VNDK30; signer trust and linker namespaces remain unverified.',
  '- Official libvintf checkvintf has not passed, and complete APEX HAL runtime manifests are missing.',
  '- No on-device boot test and no approval for flashing or modifying the phone.','',
  '## Verify',
  'node tools/compat-lab/stage-patchset-v2.js --verify','',
  'Data provenance and SHA256 are listed in manifest.json.',''
 ].join('\n'),{flag:'wx'});
 console.log('CREATED NOT_FLASHABLE V2 files='+files.length+' bytes='+files.reduce((s,x)=>s+x.bytes,0));
}
try{if(process.argv.includes('--verify'))check();else create()}catch(e){console.error(e.message);process.exit(1)}
