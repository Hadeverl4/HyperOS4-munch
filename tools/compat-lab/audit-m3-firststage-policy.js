#!/usr/bin/env node
'use strict';
// Read-only M3 source audit; NEVER modifies ramdisk, policy, AVB or phone.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=r=>path.join(root,r);
const in1='logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json';
const in2='logs/compat-lab/m2-hybrid-ramdisk-avb-independent-v1.json';
const out='logs/compat-lab/m3-firststage-selinux-resource-audit-v1.json';
const md='logs/compat-lab/m3-firststage-selinux-resource-audit-v1.md';
const vendor='logs/vintf/unpacked/munch-vendor/etc/selinux';
const sysA17='work/compat-lab/donor-system-full/system/etc/selinux';
const sysA14='work/compat-lab/stock-system-full/system/etc/selinux';
function chk(v,m){if(!v)throw Error(m)}
function sha(f){const h=crypto.createHash('sha256'),fd=fs.openSync(at(f),'r'),b=Buffer.alloc(4<<20);
 try{for(let o=0;;){const n=fs.readSync(fd,b,0,b.length,o);if(!n)break;h.update(b.subarray(0,n));o+=n;}}finally{fs.closeSync(fd)}return h.digest('hex')}
function evidence(f){chk(fs.existsSync(at(f)),'Missing '+f);return {path:f,bytes:fs.statSync(at(f)).size,sha256:sha(f)}}
for(const f of [in1,in2,vendor+'/plat_sepolicy_vers.txt',vendor+'/vendor_sepolicy.cil',
 sysA17+'/plat_sepolicy.cil',sysA14+'/plat_sepolicy.cil',
 'logs/vintf/unpacked/munch-vendor/etc/fstab.qcom',
 'work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img',
 'work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vendor_boot.img',
 'work/compat-lab/firststage-m2/sources/init_boot.img',
 'work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img'])
 chk(fs.existsSync(at(f)),'Source missing '+f);
chk(!fs.existsSync(at(out))&&!fs.existsSync(at(md)),'Refuse existing report');
const src=JSON.parse(fs.readFileSync(at(in1),'utf8')),
 verify=JSON.parse(fs.readFileSync(at(in2),'utf8'));
chk(src.status==='READ_ONLY_M2_FIRST_STAGE_BOOT_LAYOUT_AUDIT_BLOCKED'
 &&verify.bootTested===false&&verify.flashable===false,'M2 provenance invalid');
const version=fs.readFileSync(at(vendor+'/plat_sepolicy_vers.txt'),'utf8').trim();
chk(version==='30.0','Unexpected stock vendor sepolicy version');
const donorMapping=sysA17+'/mapping/'+version+'.cil';
const stockMapping=sysA14+'/mapping/'+version+'.cil';
chk(!fs.existsSync(at(donorMapping))&&fs.existsSync(at(stockMapping)),
 'Platform version mapping risk unexpectedly changed');
const origin=src.imageDetails.stock_boot.ramdisks[0].fileMetadata;
const dest=src.imageDetails.donor_init_boot.ramdisks[0].fileMetadata;
const stockPaths=new Set(origin.map(x=>x.path)),newPaths=new Set(dest.map(x=>x.path));
const files=origin.filter(x=>x.path==='sepolicy'||x.path.endsWith('_file_contexts')
 ||x.path.endsWith('_property_contexts')||x.path.endsWith('/libselinux.so'));
chk(files.length===12&&files.every(x=>!newPaths.has(x.path)),
 'SELinux original ramdisk resource count changed');
const fstab='logs/vintf/unpacked/munch-vendor/etc/fstab.qcom';
chk(sha(fstab)===src.stockFstabSha256,'Stock fstab drift');
const txt=fs.readFileSync(at(fstab),'utf8');
const keys=[...new Set([...txt.matchAll(/\/avb\/([a-z0-9-]+\.avbpubkey)/g)].map(x=>x[1]))].sort();
chk(JSON.stringify(keys)===JSON.stringify(['q-gsi.avbpubkey','r-gsi.avbpubkey','s-gsi.avbpubkey']), 'Unexpected fstab AVB key references');
const avbKeys=keys.map(x=>{
 const e=origin.find(e=>e.path==='first_stage_ramdisk/avb/'+x);
 chk(e&&e.kind==='file'&&!newPaths.has(e.path),'AVB key source or M2 state changed');
 return {path:e.path,bytes:e.bytes,sha256:e.sha256};
});
const fsck=origin.find(x=>x.path==='first_stage_ramdisk/system/bin/e2fsck');
chk(fsck&&fsck.kind==='file'&&!newPaths.has(fsck.path),'fsck state changed');
const donorModules=src.imageDetails.donor_vendor_boot.ramdisks[0].fileNames.filter(x=>x.endsWith('.ko'));
chk(donorModules.length===466,'Donor vendor module inventory changed');
const m2img='work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img';
const m2sha=sha(m2img);
chk(m2sha==='2ef6deef13f0ce67a2a21173b3901c5081938beef866c058ad47fed8e582436e',
 'M2 boot source changed');
chk(sha('work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img')===src.imageDetails.stock_boot.sourceSha256,'Stock boot changed');
chk(sha('work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vendor_boot.img')===src.imageDetails.stock_vendor_boot.sourceSha256,'Vendor boot changed');
const result={
 status:'M3_FIRST_STAGE_POLICY_MAPPING_AND_AVB_RESOURCES_BLOCKED',
 sourceM2ImageSha256:m2sha,
 originalVendorSepolicyVersion:version,
 originalVendorPolicy:evidence(vendor+'/vendor_sepolicy.cil'),
 donorPlatformPolicy:evidence(sysA17+'/plat_sepolicy.cil'),
 originalPlatformPolicy:evidence(sysA14+'/plat_sepolicy.cil'),
 donorSystemMappings:fs.readdirSync(at(sysA17+'/mapping')).filter(x=>x.endsWith('.cil')).sort(),
 requiredLegacyMappingInDonorSystemExists:false,
 requiredLegacyMappingInOriginalSystemExists:true,
 originalMapping:evidence(stockMapping),
 stockBootSelinuxAndContextFilesMissingFromM2:files.map(x=>({path:x.path,bytes:x.bytes,sha256:x.sha256})),
 stockFstabReferencedGsiPublicKeysMissingFromM2:avbKeys,
 stockFirstStageFsckMissingFromM2:{path:fsck.path,bytes:fsck.bytes,sha256:fsck.sha256},
 donorAndroid17PlatformSelinuxFiles:['plat_sepolicy.cil','plat_file_contexts','plat_property_contexts'].map(x=>evidence(sysA17+'/'+x)),
 originalStockBootInitType:origin.find(x=>x.path==='init')?.kind,
 m2DonorA17InitType:dest.find(x=>x.path==='init')?.kind,
 targetVendorBootFirstStageFstabExists:src.imageDetails.stock_vendor_boot.ramdisks[0].fileNames.includes('first_stage_ramdisk/fstab.qcom'),
 incompatiblePuddingVendorBootModuleCount:donorModules.length,
 precompiledStockVendorPolicyInExaminedFolder:fs.existsSync(at(vendor+'/precompiled_sepolicy')),
 unknownFirstStagePolicyAssembly:true,
 safeToCopyOldBinaryPolicyIntoA17:false,
 safeToCopyPuddingModulesIntoMunch:false,
 AVBOrSelinuxDisabled:false,sourceImagesModified:false,phoneModified:false,
 notFlashable:true,
 interpretations:[
 'Stock vendor says platform SELinux version 30.0 but A17 donor system mapping lacks 30.0.cil; original Android14 system has it. Proper platform-vendor mapping assembly is unresolved.',
 'Missing older ramdisk sepolicy files do not prove boot failure: modern first-stage init can load split policies from mounted system/vendor. Verify actual code/policy version before any attempt.',
 'Stock fstab points to three original GSI AVB public keys not in M2 generic ramdisk; this may affect fallback key lookup and requires analysis.',
 'Original first-stage e2fsck is absent from M2 generic ramdisk; first-stage fs_mgr tool needs require validation.',
 'Donor vendor_boot has 466 hardware modules from another SoC and cannot be transplanted blindly.',
 'No compiled policy, trusted AVB or running K40S first-stage has been established.'
 ]};
fs.mkdirSync(path.dirname(at(out)),{recursive:true});
fs.writeFileSync(at(out),JSON.stringify(result,null,2)+'\n');
const markdown=[
 '# M3 SELinux version mapping + original first-stage resource evidence',
 '',
 '**SOURCE ONLY / BLOCKED / NOT FLASHABLE. No boot or phone action.**',
 '',
 '- Target vendor SELinux platform version: '+version,
 '- Android17 donor system mapping/'+version+'.cil: MISSING; original Android14 system mapping: PRESENT.',
 '- Original stock boot SELinux/context resources absent from donor generic init: '+files.length,
 '- Stock fstab AVB public keys missing from donor generic ramdisk: '+avbKeys.length,
 '- Stock first-stage e2fsck source absent in M2 ramdisk: yes',
 '- Donor hardware vendor_boot modules incompatible with automatic transplant: '+donorModules.length,
 '',
 '| Source resource missing from M2 | bytes | SHA256 |',
 '|---|---:|---|',
 ...files.map(x=>'| '+x.path+' | '+x.bytes+' | '+x.sha256+' |'),
 ...avbKeys.map(x=>'| '+x.path+' | '+x.bytes+' | '+x.sha256+' |'),
 '| '+fsck.path+' | '+fsck.bytes+' | '+fsck.sha256+' |',
 '',
 '## Limits and safe path',
 ...result.interpretations.map(x=>'- '+x),
 '',
 'Do not copy stock Android14 binary sepolicy, version mapping or e2fsck blindly into Android17. Do not disable SELinux/AVB; static audit cannot certify boot.'
];
fs.writeFileSync(at(md),markdown.join('\n')+'\n');
console.log(JSON.stringify({status:result.status,vendorVersion:version,
 missingPolicyFiles:files.length,missingAvbKeys:avbKeys.length,
 missingFsck:true,donorVendorModules:donorModules.length,report:out},null,2));
