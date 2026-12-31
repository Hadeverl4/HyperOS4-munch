#!/usr/bin/env node
'use strict';
// M13 PC-only deterministic original stock vendor ELF DT_NEEDED inventory.
// Selected ELF files were extracted from SHA-pinned OEM vendor EROFS via
// offline fsck.erofs. Never execute firmware or use live device/private persist.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=x=>path.join(root,x);
const read=x=>fs.readFileSync(at(x)),json=x=>JSON.parse(read(x).toString('utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const need=(v,m)=>{if(!v)throw Error('M13 source original vendor ELF audit fail closed: '+m)};
const shaVendor='8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2';
const list=[
 ['bin/hw/android.hardware.biometrics.fingerprint@2.1-service','860ed40302d6149f80bda8027910617491cbce81c7c622b899e5e5042564cc55'],
 ['bin/hw/android.hardware.wifi@1.0-service','0000bf5683fbab08558468875fd87ed3b89a73de834c8c5b0688219c51cf9024'],
 ['lib64/hw/fingerprint.fpc.so','d3156504ab12d481b4c92076f54224b502f28f599534f4bed8f35332ebaa3bf3'],
 ['lib64/hw/fingerprint.goodix.so','fb6294255f78af2b8eef31aad8487fbee845c536b7439cca1cb5ecfa86994425'],
 ['lib/hw/fingerprint.fpc.so','9f502bd3ec63c49ad53b25c0e2acb28c52e0ec5a744eaf07dccf28506515bef2'],
 ['lib/hw/fingerprint.goodix.so','3abe0bac5e941d2bef01ca8644a7f33f39662e50e43f26c776338ba535db8519'],
 ['lib64/libgoodixhwfingerprint.so','e9ca32eae58679a26ea4ee1fe0acac6295dc1b3f56cbb94bbffd381de9ca648b'],
 ['lib64/libwifi-hal.so','7e1a24ee767fffb549280e5766bca1a491d0898fb10350e5da718ddb870efd7c'],
 ['lib64/libwifi-hal-qcom.so','d42f46166b445c39da8dd86189eb291cf33917161a8c06bc28c510e087288530'],
 ['lib64/libcld80211.so','767d5126c018cc41ccc2a10f5dc7e11f35ea311ddc8bc6971ef0cd7f60c63496'],
 ['lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so','f2b4a3ab3c8fd8ed7c0694a192000f68021e50205cb97c45342c1a0282568302']
];
const m12=json('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json');
const m12links=json('logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.json');
const m11=json('logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json');
need(m12.originalStockVendorAPartitionSha256===shaVendor
 &&m12.independentFromSuperVendorCopySha256===shaVendor
 &&m12links.originalVendorSha256===shaVendor
 &&m11.originalVendorFingerprintHidl.includes('@2.1')
 &&m11.originalVendorWifiHidl.includes('@1.4')
 &&m12.notFlashable&&m12links.notFlashable,
 'M11/M12 source vendor SHA and HIDL provenance');
const originals=[];
for(const x of m12.exactOriginalVendorHalAndRcPaths)if(x.entry)originals.push({path:x.path,...x.entry});
for(const b of m12.subtreeSearch)for(const v of b.items)originals.push({path:v.path,...v});
const indexed=new Map(originals.map(x=>[x.path,x]));
need(new Set(list.map(x=>x[0])).size===11,'duplicate exact OEM ELF path');
function parseElf(b,name){
 need(b.length>=64&&b.toString('ascii',1,4)==='ELF'&&b[0]===127,
  'not ELF magic '+name);
 const klass=b[4],le=b[5],version=b[6];
 need([1,2].includes(klass)&&le===1&&version===1,'not ARM little endian ELF '+name);
 const is64=klass===2,header=is64?64:52;
 need(b.length>=header,'ELF header truncated');
 const ty=b.readUInt16LE(16),mach=b.readUInt16LE(18);
 need(ty===3,'vendor ELF not ET_DYN '+name);
 need((is64&&mach===183)||(!is64&&mach===40),
  'vendor ELF class/machine does not match AArch64/ARM '+name);
 const u64=(o)=>{need(o+8<=b.length,'u64 bounds');const v=b.readBigUInt64LE(o);
  need(v<=BigInt(Number.MAX_SAFE_INTEGER),'ELF value unsafe integer');return Number(v)};
 const phoff=is64?u64(32):b.readUInt32LE(28);
 const phentsize=b.readUInt16LE(is64?54:42),phnum=b.readUInt16LE(is64?56:44);
 need(phentsize>=(is64?56:32)&&phnum>0&&phnum<=512&&phoff+phentsize*phnum<=b.length,
  'ELF program header bounds '+name);
 const segments=[];
 for(let i=0;i<phnum;i++){
  const o=phoff+i*phentsize,pt=b.readUInt32LE(o);
  const off=is64?u64(o+8):b.readUInt32LE(o+4);
  const addr=is64?u64(o+16):b.readUInt32LE(o+8);
  const size=is64?u64(o+32):b.readUInt32LE(o+16);
  need(off>=0&&off+size<=b.length,'ELF segment file bounds '+name);
  segments.push({type:pt,offset:off,vaddr:addr,size});
 }
 const strs=o=>{need(o>=0&&o<b.length,'ELF string bounds '+name);let end=b.indexOf(0,o);
  need(end>=o&&end-o<=2048,'ELF unterminated string '+name);
  return b.toString('utf8',o,end)};
 const interp=segments.filter(x=>x.type===3).map(x=>strs(x.offset));
 need(interp.length<=1,'duplicate PT_INTERP');
 const dynamics=segments.filter(x=>x.type===2);
 need(dynamics.length===1,'exact one ELF PT_DYNAMIC '+name);
 const dyn=dynamics[0],step=is64?16:8;
 need(dyn.size%step===0&&dyn.size/step<=200000,'ELF dynamic count invalid');
 const tags=[];
 for(let x=dyn.offset;x<dyn.offset+dyn.size;x+=step){
  const tag=is64?u64(x):b.readUInt32LE(x),val=is64?u64(x+8):b.readUInt32LE(x+4);
  if(tag===0)break;
  tags.push({tag,val});
 }
 const tagval=tag=>tags.find(x=>x.tag===tag)?.val;
 const tab=tagval(5),len=tagval(10);
 need(Number.isInteger(tab)&&Number.isInteger(len)&&len>0&&len<1024*1024,
  'ELF STRTAB/STRSZ missing '+name);
 const seg=segments.find(x=>x.type===1&&x.vaddr<=tab&&
  x.vaddr+x.size>=tab+len);
 need(!!seg,'ELF dynamic string table unmapped '+name);
 const base=seg.offset+(tab-seg.vaddr);
 need(base+len<=b.length,'ELF string table outside load '+name);
 const getStr=x=>{need(Number.isInteger(x)&&x>=0&&x<len,
  'ELF dynamic str index outside table');let end=b.indexOf(0,base+x);
  need(end>=base+x&&end<base+len,'ELF dynamic str unterminated');
  return b.toString('utf8',base+x,end)};
 const used=tags.filter(x=>x.tag===1).map(x=>getStr(x.val));
 need(used.length>0&&used.length<150&&used.every(s=>/^[A-Za-z0-9._+@-]+\.so$/.test(s)),
  'ELF DT_NEEDED unexpected '+name);
 const soname=tagval(14)===undefined?null:getStr(tagval(14));
 const runpath=tagval(29)===undefined?null:getStr(tagval(29));
 const rpath=tagval(15)===undefined?null:getStr(tagval(15));
 return {elfClass:is64?'ELF64':'ELF32',machine:is64?'AArch64':'ARM',
  eType:'ET_DYN',interpreter:interp[0]||null,dynamicNeeded:used,
  neededCount:used.length,soname,runpath,rpath,
  textRelTagPresent:tags.some(x=>x.tag===22),hasDtStringTable:true,
  executabilityOnAndroid17Proven:false};
}
const rootCopy='work/compat-lab/m13-stock-hal-elf/vendor/';
const files=list.map(([file,digest])=>{
 const meta=indexed.get(file);need(meta&&meta.kind==='file'&&meta.layout===3,
  'original compressed EROFS source inode missing '+file);
 const bits=read(rootCopy+file);
 need(bits.length===meta.bytes||bits.length===meta.size,
  'decoded EROFS file size differs from source inode '+file);
 need(sha(bits)===digest,'pinned fsck.erofs original extracted file SHA drift '+file);
 return {path:file,bytes:bits.length,sourceErofsLayout:3,sha256:digest,
  ...parseElf(bits,file)};
});
const count=(pat)=>files.filter(x=>pat.test(x.path)).length;
need(files.length===11&&count(/^bin\/hw\//)===2
 &&count(/^lib64\/hw\//)===2&&count(/^lib\/hw\//)===2
 &&files.filter(x=>x.elfClass==='ELF32').length===2
 &&files.filter(x=>x.elfClass==='ELF64').length===9,
 'M13 target ELF arch/folder distribution changed');
const main=files.find(x=>x.path.endsWith('android.hardware.biometrics.fingerprint@2.1-service'));
const wifi=files.find(x=>x.path.endsWith('android.hardware.wifi@1.0-service'));
const fpc=files.find(x=>x.path==='lib64/hw/fingerprint.fpc.so');
const goodix=files.find(x=>x.path==='lib64/hw/fingerprint.goodix.so');
need(main.interpreter==='/system/bin/linker64'&&wifi.interpreter==='/system/bin/linker64',
 'source service PT_INTERP not as tested readelf');
for(const token of ['android.hardware.biometrics.fingerprint@2.1.so',
 'vendor.xiaomi.hardware.fingerprintextension@1.0.so'])need(
  main.dynamicNeeded.includes(token),'original fingerprint service dependency missing '+token);
for(const token of ['libhwbinder.so','libwifi-hal.so','libwifi-system-iface.so',
 'android.hardware.wifi@1.4.so'])need(wifi.dynamicNeeded.includes(token),
 'original Wi-Fi service dependency missing '+token);
for(const token of ['libQSEEComAPI.so','libion.so','libhidltransport.so'])
 need(fpc.dynamicNeeded.includes(token),'original FPC fingerprint HAL dependency missing '+token);
for(const token of ['libgf_hal.so','libgoodixhwfingerprint.so',
 'vendor.xiaomi.hardware.fx.tunnel@1.0.so'])
 need(goodix.dynamicNeeded.includes(token),'original Goodix HAL dependency missing '+token);
const paths=[
 {label:'stockA14System',root:'work/compat-lab/stock-system-full/system'},
 {label:'stockA14SystemExt',root:'work/compat-lab/stock-system_ext-full'},
 {label:'donorA17System',root:'work/compat-lab/donor-system-full/system'},
 {label:'donorA17SystemExt',root:'work/compat-lab/donor-system_ext-full'}
];
need(paths.every(x=>fs.existsSync(at(x.root))),'expected stock/donor research staging missing');
const allDeps=[...new Set(files.flatMap(f=>f.dynamicNeeded))].sort();
const resolution=allDeps.map(dep=>{
 const checks={};
 for(const src of paths){
  checks[src.label+'Lib64FileVisible']=fs.existsSync(at(src.root+'/lib64/'+dep));
  checks[src.label+'LibFileVisible']=fs.existsSync(at(src.root+'/lib/'+dep));
 }
 checks.selectedOriginalVendorLib64FileVisible=files.some(x=>x.path==='lib64/'+dep);
 checks.selectedOriginalVendorLibFileVisible=files.some(x=>x.path==='lib/'+dep);
 return {name:dep,...checks,stagedFilesystemNameOnlyNotAndroidLinkerNamespaceOrABIVerified:true};
});
const missingCandidates=resolution.filter(x=>(
 x.stockA14SystemLib64FileVisible||x.stockA14SystemExtLib64FileVisible)&&
 !x.donorA17SystemLib64FileVisible&&!x.donorA17SystemExtLib64FileVisible)
 .map(x=>x.name);
const report={
 status:'M13_AUTHENTIC_STOCK_11_VENDOR_HAL_ELF_INTERPRETER_NEEDED_SOURCE_VALIDATED_NO_RUNTIME',
 originalVendorImageSha256:shaVendor,
 originalVendorM12ReportSha256:sha(read('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json')),
 originalVendorM12WlanLinkReportSha256:sha(read('logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.json')),
 originalM11ReportSha256:sha(read('logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json')),
 sourceExtraction:'hyperos4-erofs:local fsck.erofs --no-preserve; original vendor_a EROFS mounted read-only, output only 11 selected decoded files',
 selectedOriginalELFCount:11,sourceImageExactDecodedFileSizeAndSha256AllMatch:true,
 originalElf64Count:9,originalElf32Count:2,
 originalExecutableFingerprintHidl2_1NeededCount:main.neededCount,
 originalExecutableWifiHidl1_4NeededCount:wifi.neededCount,
 fpcNeedsLegacyQseeComApiAndIon:true,goodixNeedsVendorGfHalAndFxTunnel:true,
 wifiNeedsLegacyHwbinderAndHidl14:true,
 files,allOriginalDirectNeededUniqueCount:allDeps.length,
 simpleFileNameOnlyComparisonAgainstStagedSystemRoots:resolution,
 dependenciesInStockA14SystemButAbsentFromExaminedDonorA17SystemRoots:missingCandidates,
 missingCandidatesAreNotProofOfAbsenceFromRealCompleteSystemOrApexOrVendor:true,
 androidLinkerNamespacesAndDlOpenNotValidated:true,
 independentReadelfShouldBeChecked:true,
 actualHalExecutableStarted:false,originalVendorKoAbiFixed:false,
 android17RuntimeLinkerCompatibilityValidated:false,
 physicalFingerprintOrWlanFirmwareVerified:false,
 noOriginalImageOrKernelOrInitModified:true,deviceTouched:false,notFlashable:true,
 releaseDecision:'NO_GO_ORIGINAL_VENDOR_HAL_ELF_NEEDED_LINKER_NAMESPACE_AND_ANDROID17_RUNTIME_UNPROVEN'
};
const out='logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.json',
 md='logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.md';
const lines=[
 '# M13 — eleven authentic stock K40S vendor HAL ELF dynamic dependency audit',
 '',
 'Offline fsck.erofs selected decode from SHA-pinned original vendor_a.img. Source original file byte counts equal compressed EROFS inode i_size; each original extracted file SHA256 pinned independently. No proprietary binary executed or copied to phone.',
 '',
 '| Actual original source ELF | Class / architecture | PT_INTERP | DT_NEEDED count | NEEDED |',
 '|---|---|---|---:|---|',
 ...files.map(x=>'| '+x.path+' | '+x.elfClass+'/'+x.machine+' | '+(x.interpreter||'none')+
   ' | '+x.neededCount+' | '+x.dynamicNeeded.join(', ')+' |'),
 '',
 'FPC original module links libQSEEComAPI.so, libion.so and libhidltransport.so. Goodix links libgf_hal.so, libgoodixhwfingerprint.so and vendor.xiaomi.hardware.fx.tunnel@1.0.so. Original Wi-Fi HIDL IWifi 1.4 service depends on libhwbinder.so, libwifi-hal.so and all five Android wifi@1.x interface .so versions. **These are exact source DT_NEEDED dependency names, not proof Android 17 runtime will resolve them.**',
 '',
 'The staging check below compares only filenames visible in previously extracted donor/stock system and system_ext directory trees. It is NOT a full link editor simulation; vendor libraries and APEX namespace paths may change the result.',
 '',
 'Names visible in original stock system/lib64 or system_ext/lib64 yet absent from examined donor A17 system/lib64 and system_ext/lib64 filenames: '+(missingCandidates.join(', ')||'(none)')+'. No actual Android dynamic linker/ld.config/VNDK resolution has been tested.',
 '',
 'Reproduce: node tools/compat-lab/audit-m13-original-hal-elf.js --verify. All original kernel, init, DTBO, ROM partitions, SELinux/AVB and phone untouched. NO FLASH.'
];
const jsonbytes=Buffer.from(JSON.stringify(report,null,2)+'\n');
const mdbytes=Buffer.from(lines.join('\n')+'\n');
if(process.argv.includes('--verify')){
 need(read(out).equals(jsonbytes),'saved M13 ELF source JSON changed');
 need(read(md).equals(mdbytes),'saved M13 ELF source md changed');
}else{
 need(!fs.existsSync(at(out))&&!fs.existsSync(at(md)),
  'refuse overwrite original M13 result');
 fs.writeFileSync(at(out),jsonbytes);fs.writeFileSync(at(md),mdbytes);
}
console.log(JSON.stringify({status:report.status,ELF64:9,ELF32:2,
 mainFingerprintNeeded:main.dynamicNeeded,wifiNeeded:wifi.dynamicNeeded,
 donorStagingNameGaps:missingCandidates,noHardwareValidation:true,
 notFlashable:true}));
