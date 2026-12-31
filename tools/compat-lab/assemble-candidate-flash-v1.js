#!/usr/bin/env node
'use strict';
// Candidate flash set v1 for munch: records which already-built PC artifacts form
// one experimental on-device test set, with byte sizes and SHA256. It copies
// nothing, signs nothing, creates no installer and talks to no device.
//   node tools/compat-lab/assemble-candidate-flash-v1.js            write manifest
//   node tools/compat-lab/assemble-candidate-flash-v1.js --verify   re-hash everything against it
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..'),rel=p=>path.join(root,p);
const out=rel('work/compat-lab/candidate-flash-v1/MANIFEST.json');
function sha(f){const h=crypto.createHash('sha256'),fd=fs.openSync(f,'r'),b=Buffer.alloc(4<<20);try{for(;;){const n=fs.readSync(fd,b,0,b.length,null);if(!n)break;h.update(b.subarray(0,n));}}finally{fs.closeSync(fd);}return h.digest('hex');}
const S='work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/';
const flash=[ // partition, file, what, stage
 ['vbmeta','work/compat-lab/candidate-flash-v1/vbmeta-verification-disabled.img','empty vbmeta, flags 3 (verification + hashtree disabled)','bootloader fastboot'],
 ['vbmeta_system','work/compat-lab/candidate-flash-v1/vbmeta_system-verification-disabled.img','empty vbmeta_system, flags 3','bootloader fastboot'],
 ['boot','work/compat-lab/bootlab-v1/out/boot-kernel-v2-PC-LAB-NOT-FLASH.img','trial kernel v2 4.19.325 (LineageOS lineage-24.0 + uname override) + ORIGINAL stock ramdisk, boot header v3, no AVB footer','bootloader fastboot'],
 ['system','work/compat-lab/test-images-v1/out/system.img','donor Android 17 system + FCM5 + device FCM + 30.0 mapping','fastbootd (logical)'],
 ['system_ext','work/compat-lab/test-images-v1/out/system_ext.img','donor system_ext + vendor-ndk 30 + 30.0 mapping + munch VNDK30 APEX','fastbootd (logical)'],
 ['mi_ext','work/compat-lab/test-images-v2/out/mi_ext.img','donor mi_ext, mod_device=munch','fastbootd (logical)'],
 ['product','work/compat-lab/test-images-v3/out/product.img','donor product, density 440, munch.xml, 3 munch device overlays','fastbootd (logical)']
];
const keep=[ // stay as they are on the device (stock)
 ['dtbo',S+'dtbo.img','STOCK: keeps the original charging tables (the trial dtbo raises max voltage by 50 mV and lacks 15 charging properties)'],
 ['vendor_boot',S+'vendor_boot.img','STOCK first-stage fstab and base DTB'],
 ['vendor','work/munch/partitions/vendor_a.img','STOCK'],['odm','work/munch/partitions/odm_a.img','STOCK']
];
const rollback=[['boot',S+'boot.img'],['dtbo',S+'dtbo.img'],['vendor_boot',S+'vendor_boot.img'],['vbmeta',S+'vbmeta.img'],['vbmeta_system',S+'vbmeta_system.img'],['super',S+'super.img']];
const alt=[['product','work/compat-lab/globalization-v5/out/product.img','ALTERNATIVE, not default: product v5 (v3 + official GmsCore + vi-VN + Gboard); more changes, use only after v3 boots']];
const row=([partition,file,what,stage])=>({partition,file,what,stage,bytes:fs.statSync(rel(file)).size,sha256:sha(rel(file))});
if(process.argv.includes('--verify')){
 const m=JSON.parse(fs.readFileSync(out,'utf8'));let n=0;
 for(const g of ['flash','keepStockOnDevice','rollbackStock','alternatives'])for(const r of m[g]){
  if(fs.statSync(rel(r.file)).size!==r.bytes||sha(rel(r.file))!==r.sha256){console.error('MISMATCH '+r.file);process.exit(1);}n++;}
 if(m.status!=='EXPERIMENTAL_CANDIDATE_NOT_APPROVED_QA_BLOCKED'){console.error('status changed');process.exit(1);}
 console.log('PASS: candidate-flash-v1 '+n+' files re-hashed; status '+m.status);process.exit(0);
}
const groupMax=9122611200;
const logical=flash.filter(x=>x[3].startsWith('fastbootd')).map(row);
const manifest={
 name:'HyperOS 4 (pudding, Android 17, CN) for munch — candidate flash set v1',
 status:'EXPERIMENTAL_CANDIDATE_NOT_APPROVED_QA_BLOCKED',
 created:'2026-11-24',
 meaning:'Physically flashable on an UNLOCKED munch via fastboot/fastbootd. Never booted. Project QA is BLOCKED with open release blockers; first boot may fail. Not signed with OEM keys; Verified Boot is disabled by design of this set.',
 flash:flash.map(row),keepStockOnDevice:keep.map(r=>row([...r,'not flashed'])),
 rollbackStock:rollback.map(r=>row([...r,'original munch OS1.0.15.0.ULMCNXM','restore'])),
 alternatives:alt.map(r=>row([...r,'optional'])),
 logicalBudget:{groupMaxBytes:groupMax,newLogicalBytes:logical.reduce((s,x)=>s+x.bytes,0)+fs.statSync(rel('work/munch/partitions/vendor_a.img')).size+fs.statSync(rel('work/munch/partitions/odm_a.img')).size},
 knownOpenRisks:[
  'Android 17 BPF programs on the backported 4.19 kernel: unverified (netbpfload failure = no boot)',
  '44 stock vendor kernel modules cannot load on 4.19.325; functions rely on built-in drivers; sla/fragmentize/llcc_perfmon/mpq/rdbg/gspca/lcd have no built-in equivalent',
  'Charging: stock dtbo is kept on purpose, but the LineageOS charger drivers reading the stock device tree are untested',
  'SELinux: policy compiles like init does; runtime denials unknown',
  'Features without framework client (M17): IR blaster, VoLTE/VoWiFi/IMS, NFC (NXP), Dolby',
  'Mandatory AIDL HAL expectations of Android 17 not analysed (could block boot)',
  'Donor product/mi_ext content mostly unadapted: camera app, CN apps, zh-CN default locale',
  'userdata must be wiped: all data on the phone is lost'],
 neverDo:['relock the bootloader while this set is installed','flash any partition not listed under flash (no modem, xbl, abl, persist, etc.)','use flash_all_lock from the stock package']
};
if(manifest.logicalBudget.newLogicalBytes>groupMax)throw Error('logical partitions exceed the dynamic partition group');
fs.writeFileSync(out,JSON.stringify(manifest,null,1)+'\n');
console.log('WROTE '+path.relative(root,out)+' flash='+manifest.flash.length+' logicalBytes='+manifest.logicalBudget.newLogicalBytes);
