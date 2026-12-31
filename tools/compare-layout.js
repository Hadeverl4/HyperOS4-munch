#!/usr/bin/env node
'use strict';
// Read-only preliminary budget, not an lpmake build recipe.
const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..');
const target=JSON.parse(fs.readFileSync(path.join(root,'logs','munch_super_metadata.json'),'utf8'));
const donor={};
for(const line of fs.readFileSync(path.join(root,'logs','pudding_sizes_kib.txt'),'utf8').split(/\r?\n/)){
  const m=line.match(/^([\w]+):(\d+)$/); if(m)donor[m[1]]=Number(m[2])*1024;
}
const targetActive=Object.fromEntries(target.partitions.filter(p=>p.bytes>0).map(p=>[p.name.replace(/_[ab]$/,''),p.bytes]));
const group=target.groups.find(g=>g.name==='qti_dynamic_partitions_a');
if(!group||!group.maximumBytes||!Object.keys(donor).length)throw new Error('Invalid input metadata');
const g=group.maximumBytes,GiB=n=>(n/1073741824).toFixed(3);
const keys=['system','system_ext','product','vendor','odm','mi_ext'];
const rows=keys.map(k=>({partition:k,targetBytes:targetActive[k]??null,donorBytes:donor[k]??null,donorMinusTargetBytes:(donor[k]??0)-(targetActive[k]??0)}));
const scenarios=[
 {label:'Stock munch allocation (verified metadata)',parts:Object.fromEntries(keys.map(k=>[k,targetActive[k]??0]))},
 {label:'Minimal hybrid proposal (UNTESTED)',parts:{system:donor.system,system_ext:donor.system_ext,product:donor.product,vendor:targetActive.vendor,odm:targetActive.odm,mi_ext:targetActive.mi_ext}},
 {label:'Same plus donor mi_ext (UNTESTED)',parts:{system:donor.system,system_ext:donor.system_ext,product:donor.product,vendor:targetActive.vendor,odm:targetActive.odm,mi_ext:donor.mi_ext}},
 {label:'Full donor dynamic set (DO NOT FLASH)',parts:Object.fromEntries(keys.map(k=>[k,donor[k]??0]))},
 ];
const outcomes=scenarios.map(s=>({...s,totalBytes:Object.values(s.parts).reduce((a,b)=>a+b,0),headroomBytes:g-Object.values(s.parts).reduce((a,b)=>a+b,0),exceeds:g<Object.values(s.parts).reduce((a,b)=>a+b,0)}));
let md='# HyperOS 4 donor vs munch — preliminary dynamic partition budget\n\n';
md+='This is a *static capacity comparison only*. It is **NOT** a valid bootable/flashable layout.\n\n';
md+='Target primary group: `'+group.name+'`, maximum '+GiB(g)+' GiB ('+g+' bytes).\n\n';
md+='## Partition comparison (logical sizes)\n\n| Partition | munch current GiB | pudding donor GiB |\n|---|---:|---:|\n';
for(const r of rows)md+='| '+r.partition+' | '+(r.targetBytes===null?'n/a':GiB(r.targetBytes))+' | '+(r.donorBytes===null?'n/a':GiB(r.donorBytes))+' |\n';
md+='\n## Illustrative allocation scenarios\n\n| Scenario | Total GiB | Headroom GiB | Fits cap? |\n|---|---:|---:|---|\n';
for(const r of outcomes)md+='| '+r.label+' | '+GiB(r.totalBytes)+' | '+GiB(r.headroomBytes)+' | '+(r.exceeds?'NO':'Size only')+' |\n';
md+='\n## Blockers and next checks\n\n';
md+='- Never transplant donor odm/vendor/bootloader/firmware onto munch: chipset, HAL, DTBO, trustzone and kernel differ.\n';
md+='- Even a size-fitting hybrid needs filesystem extraction, HAL/VINTF/SELinux validation, first-stage mount, dynamic metadata planning, A/B slot and rollback/backup policy.\n';
md+='- HyperOS 4 (Android 17 / API 37) system + target Android 14 vendor compatibility is **unverified**, potentially a fundamental block.\n';
md+='- Xiaomi 17 donor has additional system_dlkm, vendor_dlkm and other partitions missing from target logical partition group; no mapping approved.\n';
md+='- Do not repack / sign / disable AVB / flash until compatibility gates and physical backup plan are met.\n';
const out=path.join(root,'logs','partition-budget.md');
fs.writeFileSync(out,md); console.log(md); 
