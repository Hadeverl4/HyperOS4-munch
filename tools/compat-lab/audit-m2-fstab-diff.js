#!/usr/bin/env node
'use strict';
// Read-only comparison of stock munch first-stage fstab and donor pudding
// vendor_boot-v4 first-stage fstab: never copy donor hardware mount table.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const out='logs/compat-lab/m2-firststage-mount-compat-v1.json';
const md='logs/compat-lab/m2-firststage-mount-compat-v1.md';
function chk(v,msg){if(!v)throw Error(msg);}
chk(!fs.existsSync(path.join(root,out))&&!fs.existsSync(path.join(root,md)),'Refusing overwrite');
const report=JSON.parse(read('logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json'));
chk(report.status==='READ_ONLY_M2_FIRST_STAGE_BOOT_LAYOUT_AUDIT_BLOCKED'&&report.stockFirstStageMountCount===13,'Unexpected input report');
const vboot=report.imageDetails.donor_vendor_boot;
const fstabFile=vboot.ramdisks[0].interestingFiles.find(x=>x.file==='first_stage_ramdisk/fstab.qcom');
chk(fstabFile&&fstabFile.bytes===13814,'Missing donor first-stage fstab source');
const stock=report.stockFstabMounts.filter(x=>x.fsMgrFlags.includes('first_stage_mount'));
const donor=fstabFile.firstStageOrServiceLines.map(line=>{
 const cols=line.trim().split(/\s+/);
 chk(cols.length>=5,'Donor fstab excerpt malformed '+line);
 return {device:cols[0],mount:cols[1],fs:cols[2],mountFlags:cols[3],fsMgrFlags:cols[4]};
});
chk(donor.length===22&&stock.length===13,'Unexpected source first-stage records');
const setKey=arr=>[...new Set(arr.map(x=>x.mount))].sort();
const stockMounts=setKey(stock),donorMounts=setKey(donor);
const common=stockMounts.filter(x=>donorMounts.includes(x));
const donorOnly=donorMounts.filter(x=>!stockMounts.includes(x));
const stockOnly=stockMounts.filter(x=>!donorMounts.includes(x));
const compare=common.map(m=>{
 const s=stock.filter(x=>x.mount===m),d=donor.filter(x=>x.mount===m);
 const avb=arr=>[...new Set(arr.map(x=>{
 const matched=x.fsMgrFlags.split(',').filter(t=>t==='avb'||t.startsWith('avb='));
 return matched.join('|')||'NO_AVB';
 }))].sort();
 return {mount:m,stockAVB:avb(s),donorAVB:avb(d),
   avbPoliciesDiffer:JSON.stringify(avb(s))!==JSON.stringify(avb(d)),
   stockFs:[...new Set(s.map(x=>x.fs))].sort(),donorFs:[...new Set(d.map(x=>x.fs))].sort()};
});
const changedAVB=compare.filter(x=>x.avbPoliciesDiffer);
const stockFstab=path.join(root,report.stockFstabPath);
const sourceSHA=crypto.createHash('sha256').update(fs.readFileSync(stockFstab)).digest('hex');
chk(sourceSHA===report.stockFstabSha256,'Stock fstab source hash changed');
const requiredDonorSpecific= ['/init_boot','/vendor_dlkm','/system_dlkm'];
chk(requiredDonorSpecific.every(x=>donorMounts.includes(x)&&!stockMounts.includes(x)),
 'Unrecognized donor-specific first-stage mounts');
const result={
 status:'READ_ONLY_FIRST_STAGE_FSTAB_INCOMPATIBLE_NO_TRANSPLANT',
 sourceStockFstabPath:report.stockFstabPath,sourceStockFstabSha256:sourceSHA,
 sourceDonorVendorBootSha256:report.imageDetails.donor_vendor_boot.sourceSha256,
 sourceDonorV4FstabSha256:fstabFile.sha256,
 stockFirstStageRows:stock.length,donorFirstStageExcerptRows:donor.length,
 stockFirstStageMounts:stockMounts,donorFirstStageMounts:donorMounts,
 commonMounts:common,donorOnlyMounts:donorOnly,stockOnlyMounts:stockOnly,
 commonMountAVBPolicyDifferences:changedAVB,
 donorSpecificPartitionNamesNotEvidenceForMunch:requiredDonorSpecific,
 notes:[
  'Stock package/super layouts do not establish that donor-specific /init_boot, /vendor_dlkm, /system_dlkm can be mounted on munch; physical partition absence NOT proven',
  'Donor fstab also uses vendor/odm AVB assignments unlike stock; any switch requires compatible signed vbmeta descriptors, not a text-only mount patch',
  'K40S vendor_boot v3 already includes its own first_stage_ramdisk/fstab.qcom and stock vendor/etc/fstab.qcom',
  'Do not copy Xiaomi 17 pudding hardware fstab, vendor_boot DTB, or AVB key paths into munch',
  'First-stage mount stages and kernel/SELinux runtime remain UNKNOWN'],
 noRamdiskOrFstabModified:true,notFlashable:true,deviceTested:false
};
fs.writeFileSync(path.join(root,out),JSON.stringify(result,null,2)+'\n','utf8');
const lines=[
 '# M2 - first-stage fstab comparison, stock munch vs Android17 pudding',
 '',
 '**Research-only. DO NOT transplant donor fstab or boot image.**',
 '',
 '- Stock first-stage mount rows: '+stock.length+'; unique mountpoints: '+stockMounts.length,
 '- Donor v4 fstab excerpt first-stage rows: '+donor.length+'; unique mountpoints: '+donorMounts.length,
 '- Donor-only mountpoints: '+donorOnly.join(', '),
 '- Stock-only mountpoints: '+stockOnly.join(', '),
 '- Common mountpoints with different AVB policies: '+changedAVB.map(x=>x.mount).join(', '),
 '',
 '| mount | stock AVB | donor AVB |',
 '|---|---|---|',
 ...changedAVB.map(x=>'| '+x.mount+' | '+x.stockAVB.join(', ')+' | '+x.donorAVB.join(', ')+' |'),
 '',
 'Physical partition topology must be independently verified on munch; the absence of entries in firmware packaging is not conclusive proof of physical absence.',
 '',
 'No generated fstab or vendor_boot overlay has been approved; AVB/SELinux are unchanged.',
 ''
];
fs.writeFileSync(path.join(root,md),lines.join('\n'),'utf8');
console.log(JSON.stringify({status:result.status,stock:stock.length,donor:donor.length,
 donorOnly,stockOnly,changedAVB:changedAVB.map(x=>x.mount)},null,2));
