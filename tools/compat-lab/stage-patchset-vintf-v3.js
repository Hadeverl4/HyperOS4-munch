#!/usr/bin/env node
'use strict';
// VINTF-only compatibility overlay V3 — NOT FLASHABLE, PC-side files only.
// Produces the three VINTF files that the real AOSP checkvintf
// (android17-release) needs for munch vendor + pudding Android 17 framework:
//   1. system/etc/vintf/compatibility_matrix.5.xml      unmodified munch FCM5
//   2. system_ext/etc/vintf/manifest.xml                donor manifest + <vendor-ndk> 30 (from VINTF staging v3)
//   3. system/etc/vintf/compatibility_matrix.device.xml donor device FCM, DERIVED:
//        + <sepolicy-version>30.0</sepolicy-version>
//        + one HIDL <hal> block for each of 15 munch vendor packages, copied verbatim from the
//          original munch device FCM
// and a composed input tree (donor VINTF staging v1 + this overlay) for checkvintf:
//   work/compat-lab/checkvintf-input-v2/root
// The derivation is deterministic; --verify re-derives and compares SHA256.
// Never touches ROM images, source extractions or the phone.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const rel=p=>path.join(root,p);
const dest=rel('work/compat-lab/patchset-v3-vintf');
const composed=rel('work/compat-lab/checkvintf-input-v2');
const reportPath=rel('logs/compat-lab/patchset-v3-vintf.json');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const need=(c,m)=>{if(!c)throw Error('PATCHSET V3 VINTF: '+m);};

const SRC={
 donorDeviceFcm:['logs/vintf/unpacked/pudding-system/system/etc/vintf/compatibility_matrix.device.xml','0e55fd48a7dccf1a63dfd4979d96237a85fcc8fc0a91c0de54f1939bfe77f94d'],
 munchDeviceFcm:['logs/vintf/unpacked/munch-system/system/etc/vintf/compatibility_matrix.device.xml','1ded618ebf894ab4e4e443640175fcae28b9e4a57d3351c1f9886476f7b7d01c'],
 munchFcm5:['logs/vintf/unpacked/munch-system/system/etc/vintf/compatibility_matrix.5.xml','cd77d0b6e1168e5ac0c9c24aa957e94c0bb7e9bba71c20de14b8b09e2aca8ded'],
 sysExtManifestVndk30:['work/compat-lab/vintf-staging-v3/system_ext/etc/vintf/manifest.xml','6a3c3aac1c168f604707afad366cc2999fd73e1b2c69737d0e787ab4d421b4d5']
};
// Packages reported by checkvintf (run-hybrid-input-v1.txt) as "in the device
// manifest but not specified in framework compatibility matrix".
const PACKAGES=[
 'com.qualcomm.qti.bluetooth_audio','vendor.qti.gnss','vendor.qti.hardware.audiohalext',
 'vendor.rongcard.hardware.eid','vendor.xiaomi.hardware.antdtx','vendor.xiaomi.hardware.citsensorservice',
 'vendor.xiaomi.hardware.citvendorservice','vendor.xiaomi.hardware.mfidoca','vendor.xiaomi.hardware.midevauth',
 'vendor.xiaomi.hardware.mioob','vendor.xiaomi.hardware.mlipay','vendor.xiaomi.hardware.mtdservice',
 'vendor.xiaomi.hardware.tidaservice','vendor.xiaomi.hardware.touchfeature','vendor.xiaomi.hardware.vsimapp'
];
function source(key){
 const [p,h]=SRC[key];const b=fs.readFileSync(rel(p));
 need(sha(b)===h,'source changed: '+p);
 return b;
}
function derive(){
 const donor=source('donorDeviceFcm').toString('utf8'),munch=source('munchDeviceFcm').toString('utf8');
 need(!donor.includes('\r')&&!munch.includes('\r'),'unexpected CRLF in source matrices');
 const blocks=munch.match(/^[ \t]*<hal\b[\s\S]*?<\/hal>[ \t]*\n/gm)||[];
 const picked=[],review=[];
 for(const pkg of PACKAGES){
  // Only HIDL blocks: every instance checkvintf reported is HIDL. AIDL blocks
  // of the same package (e.g. vendor.qti.gnss ILocAidlGnss) are not needed.
  const hit=blocks.filter(b=>b.includes('<name>'+pkg+'</name>')&&b.includes('<hal format="hidl" optional="true">'));
  need(hit.length===1,'expected exactly one HIDL block in munch device FCM for '+pkg+', got '+hit.length);
  for(const b of hit){
   picked.push(b);
   review.push({package:pkg,versions:(b.match(/<version>([^<]+)<\/version>/g)||[]).map(x=>x.replace(/<\/?version>/g,'')),
    interfaces:(b.match(/<interface>[\s\S]*?<\/interface>/g)||[]).map(i=>({name:(i.match(/<name>([^<]+)<\/name>/)||[])[1],
     instances:(i.match(/<(?:regex-)?instance>[^<]+<\/(?:regex-)?instance>/g)||[]).map(x=>x.replace(/<[^>]+>/g,''))})),
    donorAlreadyDeclaresPackage:donor.includes('<name>'+pkg+'</name>')});
  }
 }
 const sepLine='        <sepolicy-version>31.0</sepolicy-version>\n';
 need(donor.split(sepLine).length===2&&!donor.includes('<sepolicy-version>30.0</sepolicy-version>'),'donor sepolicy block unexpected');
 need(donor.split('    <sepolicy>\n').length===2,'donor <sepolicy> anchor unexpected');
 let out=donor.replace(sepLine,'        <sepolicy-version>30.0</sepolicy-version>\n'+sepLine);
 out=out.replace('    <sepolicy>\n',
  '    <!-- munch port: vendor HAL entries copied verbatim from the original munch device FCM -->\n'+picked.join('')+'    <sepolicy>\n');
 return {xml:Buffer.from(out,'utf8'),review,blocks:picked.length};
}
function plan(){
 const d=derive();
 return {d,files:[
  {path:'system/etc/vintf/compatibility_matrix.5.xml',data:source('munchFcm5'),kind:'UNMODIFIED_COPY',source:SRC.munchFcm5[0]},
  {path:'system_ext/etc/vintf/manifest.xml',data:source('sysExtManifestVndk30'),kind:'DERIVED_IN_VINTF_STAGING_V3 (donor manifest + vendor-ndk 30)',source:SRC.sysExtManifestVndk30[0]},
  {path:'system/etc/vintf/compatibility_matrix.device.xml',data:d.xml,kind:'DERIVED (donor device FCM + sepolicy-version 30.0 + '+d.blocks+' munch hal blocks)',source:SRC.donorDeviceFcm[0]+' + '+SRC.munchDeviceFcm[0]}
 ]};
}
function walk(dir,base=dir,out=[]){
 for(const e of fs.readdirSync(dir,{withFileTypes:true})){
  const p=path.join(dir,e.name);
  if(e.isDirectory())walk(p,base,out);else out.push(path.relative(base,p).split(path.sep).join('/'));
 }
 return out.sort();
}
function check(){
 const {files}=plan();
 const mf=JSON.parse(fs.readFileSync(path.join(dest,'manifest.json'),'utf8'));
 need(mf.status==='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH'&&mf.files.length===3,'manifest status/count');
 for(const f of files){
  const row=mf.files.find(x=>x.path===f.path);
  need(row&&row.sha256===sha(f.data)&&row.bytes===f.data.length,'manifest disagrees with re-derivation: '+f.path);
  need(sha(fs.readFileSync(path.join(dest,f.path)))===row.sha256,'staged file changed: '+f.path);
 }
 const cm=JSON.parse(fs.readFileSync(path.join(composed,'manifest.json'),'utf8'));
 need(JSON.stringify(walk(path.join(composed,'root')))===JSON.stringify(cm.files.map(x=>x.path).sort()),'composed tree file set changed');
 for(const x of cm.files)need(sha(fs.readFileSync(path.join(composed,'root',x.path)))===x.sha256,'composed file changed: '+x.path);
 console.log('PASS: patchset-v3-vintf 3 files re-derived and SHA256 matched; composed tree '+cm.files.length+' files; NOT FLASHABLE');
}
function create(){
 need(!fs.existsSync(dest)&&!fs.existsSync(composed)&&!fs.existsSync(reportPath),'refuse to overwrite existing output');
 const {d,files}=plan();
 const rows=[];
 for(const f of files){
  const o=path.join(dest,f.path);
  fs.mkdirSync(path.dirname(o),{recursive:true});
  fs.writeFileSync(o,f.data,{flag:'wx'});
  rows.push({path:f.path,kind:f.kind,source:f.source,bytes:f.data.length,sha256:sha(f.data)});
 }
 const mf={
  name:'HyperOS4 munch VINTF compatibility overlay V3 — NOT FLASHABLE',
  status:'BLOCKED_DO_NOT_INTEGRATE_OR_FLASH',
  contentPolicy:'VINTF XML only. One unmodified copy and two derived files; derivation is deterministic (tools/compat-lab/stage-patchset-vintf-v3.js --verify). No ROM/partition modification, no installer.',
  companion:'work/compat-lab/patchset-v2 (SELinux 30.0 mapping files + VNDK30 APEX) is still required and still unverified',
  sources:Object.fromEntries(Object.entries(SRC).map(([k,[p,h]])=>[k,{path:p,sha256:h}])),
  files:rows,
  deviceFcmChanges:{addedSepolicyVersion:'30.0',addedHalBlocks:d.blocks,packages:PACKAGES,review:d.review},
  gates:[
   {name:'Deterministic derivation',status:'PASS',details:'3 files re-derivable from 4 SHA256-pinned sources'},
   {name:'Official checkvintf',status:'SEE_LOG',details:'logs/compat-lab/checkvintf-a17/run-patchset-v3.txt (run separately with run-host.sh)'},
   {name:'SELinux 30.0 mapping / neverallow',status:'NOT_VERIFIED',details:'Declaring sepolicy 30.0 in the FCM does not make the policy compile or pass neverallow'},
   {name:'VNDK30 APEX activation / linker',status:'NOT_VERIFIED'},
   {name:'Vendor HAL runtime (framework side clients, schedulerservice)',status:'NOT_VERIFIED'},
   {name:'Device boot',status:'NOT_TESTED'}
  ],
  doNotDeploy:true
 };
 fs.writeFileSync(path.join(dest,'manifest.json'),JSON.stringify(mf,null,2)+'\n',{flag:'wx'});
 fs.writeFileSync(path.join(dest,'STATUS.md'),[
  '# V3 VINTF overlay — NOT FLASHABLE','',
  'Three VINTF XML files for munch vendor + pudding Android 17 framework. Not a partition image, OTA or installer.','',
  '- `system/etc/vintf/compatibility_matrix.5.xml`: unmodified munch FCM5.',
  '- `system_ext/etc/vintf/manifest.xml`: donor manifest plus `vendor-ndk` 30 (from VINTF staging v3).',
  '- `system/etc/vintf/compatibility_matrix.device.xml`: donor device FCM plus `sepolicy-version 30.0` and '+d.blocks+' `<hal>` blocks ('+PACKAGES.length+' packages) copied verbatim from the munch device FCM.','',
  '## Still blocking',
  '- XML agreement only. SELinux 30.0 mapping/neverallow, VNDK30 APEX activation, HAL runtime and boot are unverified.',
  '- Needs `patchset-v2` (mapping files + VNDK30 APEX) as companion.',
  '- No approval for flashing or modifying the phone.','',
  '## Verify',
  'node tools/compat-lab/stage-patchset-vintf-v3.js --verify',''
 ].join('\n'),{flag:'wx'});
 // composed checkvintf input: donor VINTF staging v1 (4 partitions) + overlay
 const base=rel('work/compat-lab/vintf-staging-v1');
 const baseMf=JSON.parse(fs.readFileSync(rel('logs/compat-lab/vintf-staging-v1.json'),'utf8').replace(/^﻿/,''));
 for(const x of baseMf.files)need(sha(fs.readFileSync(path.join(base,x.path)))===x.sha256,'VINTF staging v1 changed: '+x.path);
 const croot=path.join(composed,'root');
 fs.mkdirSync(composed,{recursive:true});
 fs.cpSync(base,croot,{recursive:true,force:false,errorOnExist:true});
 for(const f of files){fs.mkdirSync(path.dirname(path.join(croot,f.path)),{recursive:true});fs.writeFileSync(path.join(croot,f.path),f.data);}
 const overlay=new Set(files.map(f=>f.path));
 const cfiles=walk(croot).map(p=>({path:p,sha256:sha(fs.readFileSync(path.join(croot,p))),origin:overlay.has(p)?'patchset-v3-vintf':'vintf-staging-v1'}));
 fs.writeFileSync(path.join(composed,'manifest.json'),JSON.stringify({
  status:'OFFLINE_CHECKVINTF_INPUT_NOT_FLASHABLE',
  description:'vintf-staging-v1 (donor Android17 framework VINTF + munch vendor VINTF) overlaid with patchset-v3-vintf',
  kernelConfig:'work/compat-lab/checkvintf-input-v1/kernel/config (stock munch 4.19.157)',
  files:cfiles},null,2)+'\n',{flag:'wx'});
 fs.writeFileSync(reportPath,JSON.stringify({status:mf.status,files:rows,deviceFcmChanges:mf.deviceFcmChanges,
  composedInput:'work/compat-lab/checkvintf-input-v2/root',composedFiles:cfiles.length},null,2)+'\n',{flag:'wx'});
 console.log('CREATED NOT_FLASHABLE patchset-v3-vintf files=3 halBlocks='+d.blocks+' composedFiles='+cfiles.length);
}
try{if(process.argv.includes('--verify'))check();else create()}catch(e){console.error(e.message);process.exit(1)}
