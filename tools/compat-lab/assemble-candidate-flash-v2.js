#!/usr/bin/env node
'use strict';
// Candidate flash set v2 for munch: the project's Xiaomi 17 CN system layer on top
// of the KiProject hardware layer that is ALREADY on the owner's device and was
// observed booting Android 17 there (CP-0543/0544). Only four logical partitions
// are replaced; boot, dtbo, vendor_boot, vbmeta, vendor and odm are left as they
// are on the device. Records files + SHA256; copies nothing, flashes nothing.
//   node tools/compat-lab/assemble-candidate-flash-v2.js [--verify]
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..'),rel=p=>path.join(root,p);
const out=rel('work/compat-lab/candidate-flash-v2/MANIFEST.json');
function sha(f){const h=crypto.createHash('sha256'),fd=fs.openSync(f,'r'),b=Buffer.alloc(4<<20);try{for(;;){const n=fs.readSync(fd,b,0,b.length,null);if(!n)break;h.update(b.subarray(0,n));}}finally{fs.closeSync(fd);}return h.digest('hex');}
const flash=[
 ['system','work/compat-lab/test-images-v1/out/system.img','Xiaomi 17 CN (OS4.0.6.0.XPCCNXM) system + FCM5 + device FCM + 30.0 mapping'],
 ['system_ext','work/compat-lab/test-images-v1/out/system_ext.img','CN system_ext + vendor-ndk 30 + 30.0 mapping + munch VNDK30 APEX'],
 ['mi_ext','work/compat-lab/test-images-v2/out/mi_ext.img','CN mi_ext, mod_device=munch'],
 ['product','work/compat-lab/product-v3b/out/product.img','FIRST-BOOT product: CN product v3 (density 440, munch.xml, 3 munch overlays) + munch displayconfig + opconfig wait removed + product 30.0 mapping + 2 more munch hardware overlays + reference tuning props; still zh-CN, no Play Store, no Vietnamese layer']
];
const K='work/reference-ki/';
const onDevice=[ // already on the device, verified equal to these reference files (CP-0539); NOT flashed
 ['boot',K+'images/boot.img'],['dtbo',K+'images/dtbo.img'],['vendor_boot',K+'images/vendor_boot.img'],
 ['vbmeta',K+'images/vbmeta.img'],['vbmeta_system',K+'images/vbmeta_system.img'],['vendor',K+'partitions/vendor_a.img']
];
const rollback=[['system',K+'partitions/system_a.img'],['system_ext',K+'partitions/system_ext_a.img'],['product',K+'partitions/product_a.img']];
const alt=[['product','work/compat-lab/globalization-v9/out/product.img','LOCALISED product v9: everything in v3b + vi-VN default + Gboard + 95 Vietnamese overlays (l10n-vi v2) + real Play Store from the Global ROM (CN stub removed) - 8 CN data-app packages; more changes, so second step after v3b boots']];
const row=([partition,file,what])=>({partition,file,what:what||'',bytes:fs.statSync(rel(file)).size,sha256:sha(rel(file))});
if(process.argv.includes('--verify')){
 const m=JSON.parse(fs.readFileSync(out,'utf8'));let n=0;
 for(const g of ['flash','hardwareLayerAlreadyOnDevice','rollbackKiProject','alternativeLocalisedProduct'])for(const r of m[g]){
  if(fs.statSync(rel(r.file)).size!==r.bytes||sha(rel(r.file))!==r.sha256){console.error('MISMATCH '+r.file);process.exit(1);}n++;}
 if(m.status!=='EXPERIMENTAL_CANDIDATE_V2_NOT_APPROVED_NEVER_BOOTED'){console.error('status changed');process.exit(1);}
 console.log('PASS: candidate-flash-v2 '+n+' files re-hashed; status '+m.status);process.exit(0);
}
const f=flash.map(row),hw=onDevice.map(row);
const groupMax=9124708352, odmOnDevice=57344; // read from the device's super metadata (CP-0539)
const altRows=alt.map(row);
const totalAlt=f.filter(x=>x.partition!=='product').reduce((s,x)=>s+x.bytes,0)+altRows[0].bytes+hw.find(x=>x.partition==='vendor').bytes+odmOnDevice;
if(totalAlt>groupMax)throw Error('localised product does not fit the dynamic partition group');
const total=f.reduce((s,x)=>s+x.bytes,0)+hw.find(x=>x.partition==='vendor').bytes+odmOnDevice;
if(total>groupMax)throw Error('logical partitions exceed the dynamic partition group');
const manifest={
 name:'HyperOS 4 Xiaomi 17 CN system layer on the KiProject hardware layer for munch — candidate flash set v2',
 status:'EXPERIMENTAL_CANDIDATE_V2_NOT_APPROVED_NEVER_BOOTED',created:'2026-11-24',
 design:'Keep what was observed booting on the device (KiProject boot/kernel, dtbo, vendor_boot, vbmeta flags 3, vendor, odm). Replace only system, system_ext, product, mi_ext with the project\'s CN images.',
 flash:f,alternativeLocalisedProduct:altRows,alternativeLogicalBytes:totalAlt,hardwareLayerAlreadyOnDevice:hw,rollbackKiProject:rollback.map(row),
 miExtRollback:'The KiProject mi_ext_a currently on the device (657,674,240 bytes) is NOT in the reference archive; it must be read from the device and saved before mi_ext is overwritten.',
 logicalBudget:{groupMaxBytes:groupMax,totalBytes:total,odmOnDeviceBytes:odmOnDevice},
 staticChecks:{
  checkvintfManifestMatrix:'COMPATIBLE exit 0 (logs/compat-lab/checkvintf-a17/run-cn-system-ki-vendor-nokernel.txt)',
  checkvintfWithKiKernelConfig:'INCOMPATIBLE on 5 FCM5 kernel-config items of the KiProject kernel (run-cn-system-ki-vendor.txt); the KiProject ROM itself fails checkvintf and still boots, so this is not boot-enforced',
  initEquivalentPolicyCompile:'exit 0 with KiProject vendor policy (logs/compat-lab/secilc-a17/init-cn-system-ki-vendor.txt)'},
 knownOpenRisks:[
  'The CN system was never booted on any munch; KiProject\'s own system carries unknown framework/init modifications that may be needed with this vendor',
  'M17: the pudding CN donor has no HIDL client for IR, IMS/VoLTE/VoWiFi, NXP NFC, Dolby',
  'KiProject kernel includes KernelSU/SUSFS and overclock/undervolt defaults (not replaced in this set)',
  'KiProject vendor fstab has no file encryption: userdata stays unencrypted',
  'First-boot product v3b is still zh-CN with CN apps and no Play Store; the localised product v9 is a second step. Camera app not adapted in either',
  'KiProject framework hooks (spoofing/convenience features) are intentionally absent; core binaries of KiProject differ from the CN donor for unestablished reasons',
  'userdata must be wiped again and /metadata/apex removed before first boot'],
 neverDo:['relock the bootloader','flash boot, dtbo, vendor_boot, vbmeta, vendor, odm or any firmware partition as part of this set']
};
fs.mkdirSync(path.dirname(out),{recursive:true});
fs.writeFileSync(out,JSON.stringify(manifest,null,1)+'\n');
console.log('WROTE candidate-flash-v2 flash='+f.length+' totalLogicalBytes='+total+' of '+groupMax);
