#!/usr/bin/env node
'use strict';
// M14: bounded genuine Android14/Android17 ELF dynamic symbol and file provenance.
// Offline, no ELF execution, no Android linker simulation, no device/private data.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const ROOT=path.resolve(__dirname,'../..'),at=x=>path.join(ROOT,x),read=x=>fs.readFileSync(at(x));
const SHA=b=>crypto.createHash('sha256').update(b).digest('hex');
const json=x=>JSON.parse(read(x).toString('utf8'));
const need=(ok,msg)=>{if(!ok)throw Error('M14 original versus donor ELF symbol/source check: '+msg)};
const m13=json('logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.json');
const m12=json('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json');
const m11=json('logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json');
need(m13.selectedOriginalELFCount===11&&m13.originalElf64Count===9&&m13.originalElf32Count===2
 &&m13.notFlashable===true&&m12.notFlashable===true&&m11.notFlashable===true,
 'source M11/M12/M13 milestone insufficient');
const inputs=[
 {id:'stockA14WifiIface',file:'work/compat-lab/stock-system-full/system/lib64/libwifi-system-iface.so',
  sha:'29aa3c84ca1d18e619e4150fbfb4eb6782f2f26df82edc68b4124b769d00e2c0',bytes:19568},
 {id:'stockA14FingerprintExtension',file:'work/compat-lab/stock-system_ext-full/lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so',
  sha:'2c22a44a19769c2029742b9ab36ff7d7b99ccb622e2a4f882d870b44f21ee4e1',bytes:79032},
 {id:'donorA17FingerprintExtension',file:'work/compat-lab/donor-system_ext-full/lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so',
  sha:'d9605eeaeea9228c8213574715d2b0ec1b39c9921a9f3a3cf67ec4152583963c',bytes:102144},
 {id:'originalFingerprintService',file:'work/compat-lab/m13-stock-hal-elf/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service',
  sha:m13.files.find(x=>x.path==='bin/hw/android.hardware.biometrics.fingerprint@2.1-service').sha256,bytes:35016},
 {id:'originalWifiService',file:'work/compat-lab/m13-stock-hal-elf/vendor/bin/hw/android.hardware.wifi@1.0-service',
  sha:m13.files.find(x=>x.path==='bin/hw/android.hardware.wifi@1.0-service').sha256,bytes:463576},
 {id:'originalVendorWifiHal',file:'work/compat-lab/m13-stock-hal-elf/vendor/lib64/libwifi-hal.so',
  sha:m13.files.find(x=>x.path==='lib64/libwifi-hal.so').sha256,bytes:460800},
 {id:'originalVendorWifiHalQcom',file:'work/compat-lab/m13-stock-hal-elf/vendor/lib64/libwifi-hal-qcom.so',
  sha:m13.files.find(x=>x.path==='lib64/libwifi-hal-qcom.so').sha256,bytes:450648}
];
function elf(b,id){
 need(b.length>=64&&b.readUInt32BE(0)===0x7f454c46&&b[4]===2&&b[5]===1,
 'not ELF64 little endian '+id);
 need(b.readUInt16LE(18)===183,'not AArch64 '+id);
 const safe=o=>{need(o>=0&&o+8<=b.length,'u64 bounds '+id);const n=b.readBigUInt64LE(o);need(n<=BigInt(Number.MAX_SAFE_INTEGER),'unsafe large ELF offset '+id);return Number(n)};
 const shoff=safe(40),shentsize=b.readUInt16LE(58),shnum=b.readUInt16LE(60);
 need(shentsize>=64&&shnum>0&&shnum<=2048&&shoff+shnum*shentsize<=b.length,
 'ELF section table out of bounds '+id);
 const sections=Array.from({length:shnum},(_,i)=>{
  const o=shoff+i*shentsize;
  const type=b.readUInt32LE(o+4),offset=safe(o+24),size=safe(o+32),link=b.readUInt32LE(o+40),
   entsize=safe(o+56);
  need(offset>=0&&size>=0&&offset+size<=b.length,'section beyond EOF '+id);
  return {type,offset,size,link,entsize};
 });
 const sym=sections.filter(x=>x.type===11);
 need(sym.length===1,'not exactly one SHT_DYNSYM '+id);
 const dyn=sym[0],str=sections[dyn.link];
 need(str&&str.type===3&&dyn.entsize>=24&&dyn.size%dyn.entsize===0,
 'invalid dynamic symbol and string table '+id);
 const st=o=>{need(o>=0&&o<str.size,'invalid string offset '+id);
  const ix=b.indexOf(0,str.offset+o);need(ix>=str.offset+o&&ix<str.offset+str.size,'string terminator '+id);
  return b.toString('utf8',str.offset+o,ix)};
 const out=[];
 for(let j=0;j<dyn.size/dyn.entsize;j++){
  const o=dyn.offset+j*dyn.entsize,ni=b.readUInt32LE(o);
  if(!ni)continue;
  const nm=st(ni),binding=b[o+4]>>4,vis=b[o+5]&3,sec=b.readUInt16LE(o+6);
  if(!nm||binding===0)continue;
  out.push({name:nm,defined:sec!==0,visibility:vis,binding,versioned:nm.includes('@')});
 }
 const uniq=a=>[...new Set(a)].sort();
 const exported=uniq(out.filter(x=>x.defined&&[0,3].includes(x.visibility)&&[1,2].includes(x.binding)).map(x=>x.name));
 const imported=uniq(out.filter(x=>!x.defined&&[1,2].includes(x.binding)).map(x=>x.name));
 need(exported.length>0&&imported.length>0,'no ELF imports/exports '+id);
 return {dynamicSymbolEntryCount:dyn.size/dyn.entsize,exported,imported,
  exportedCount:exported.length,importedCount:imported.length};
}
const sources=inputs.map(x=>{
 const bytes=read(x.file);need(bytes.length===x.bytes&&SHA(bytes)===x.sha,'input SHA/bytes drift '+x.id);
 return {...x,architecture:'ELF64_AARCH64',...elf(bytes,x.id)};
});
const by=Object.fromEntries(sources.map(x=>[x.id,x]));
const old=new Set(by.stockA14FingerprintExtension.exported),
 current=new Set(by.donorA17FingerprintExtension.exported);
const inter=[...old].filter(x=>current.has(x)).sort();
const onlyOld=[...old].filter(x=>!current.has(x)).sort();
const onlyDonor=[...current].filter(x=>!old.has(x)).sort();
const originalServiceNeeded=new Set(by.originalFingerprintService.imported);
const origWifiNeed=new Set(by.originalWifiService.imported);
const vendorHalNeed=new Set(by.originalVendorWifiHal.imported);
const vendorHalQcomNeed=new Set(by.originalVendorWifiHalQcom.imported);
const originalExtensionImported=by.originalFingerprintService.imported.filter(x=>old.has(x));
const missedInDonorExtension=originalExtensionImported.filter(x=>!current.has(x));
const stockWifiExports=new Set(by.stockA14WifiIface.exported);
const originalWifiImports=[
 ['originalWifiService',origWifiNeed],['originalVendorWifiHal',vendorHalNeed],
 ['originalVendorWifiHalQcom',vendorHalQcomNeed]
].map(([id,set])=>({requestor:id,originalSourceWifiInterfaceExportSymbolImportMatches:[...set].filter(x=>stockWifiExports.has(x)).sort()}));
const staged={
 stockA14System:'work/compat-lab/stock-system-full/system',
 stockA14SystemExt:'work/compat-lab/stock-system_ext-full',
 donorA17System:'work/compat-lab/donor-system-full/system',
 donorA17SystemExt:'work/compat-lab/donor-system_ext-full',
 donorA17Runtime:'work/compat-lab/donor-runtime-root'
};
const candidates=['libwifi-system-iface.so','vendor.xiaomi.hardware.fingerprintextension@1.0.so',
 'libQSEEComAPI.so','libgf_hal.so','libion.so','libhwbinder.so','libhidltransport.so'];
const visible=candidates.map(name=>{
 const checks={};
 for(const [key,folder] of Object.entries(staged)){
  checks[key]={lib64:fs.existsSync(at(folder+'/lib64/'+name)),lib32:fs.existsSync(at(folder+'/lib/'+name))};
 }
 return {name,stagedVisible:checks,actualAndroidNamespaceResolverNotExecuted:true};
});
const linker=[
 {id:'stockA14LinkerConfig',file:'work/compat-lab/stock-system-full/system/etc/linker.config.pb',sha:'84d4528c4b1d496a797288c763931a7f74bf8357492b08a7c7b3c846c56455e7',bytes:1213},
 {id:'donorA17LinkerConfig',file:'work/compat-lab/donor-system-full/system/etc/linker.config.pb',sha:'0cb3b9fe157fc5fdba0873420d4304a20ff95302d95f86449e3d8001c67c6b35',bytes:1240}
].map(x=>{const b=read(x.file);need(b.length===x.bytes&&SHA(b)===x.sha,'original linker config hash differs '+x.id);
 return {...x,protobufSemanticsParsed:false}});
const assertSubset=(sub,whole)=>need(sub.every(x=>whole.includes(x)),'source exported symbol overlap impossible');
assertSubset(inter,by.stockA14FingerprintExtension.exported);
need(by.stockA14WifiIface.exported.length===11
 &&by.stockA14FingerprintExtension.exported.length>=65
 &&by.donorA17FingerprintExtension.exported.length>=60,
 'original source dynamic symbol table unexpectedly changed');
need(visible.find(x=>x.name==='libwifi-system-iface.so').stagedVisible.stockA14System.lib64
 &&!visible.find(x=>x.name==='libwifi-system-iface.so').stagedVisible.donorA17System.lib64
 &&!visible.find(x=>x.name==='libwifi-system-iface.so').stagedVisible.donorA17SystemExt.lib64,
 'original stock iface and A17 bounded path provenance invalid');
need(visible.find(x=>x.name==='vendor.xiaomi.hardware.fingerprintextension@1.0.so').stagedVisible.stockA14SystemExt.lib64
 &&visible.find(x=>x.name==='vendor.xiaomi.hardware.fingerprintextension@1.0.so').stagedVisible.donorA17SystemExt.lib64,
 'original Xiaomi HAL extension source path missing');
const report={
 status:'M14_ORIGINAL_A14_VS_DONOR_A17_ELF_DYNAMIC_SYMBOL_AND_LINKER_SOURCE_TRIAGE_NOT_RUNTIME',
 sourceM13ReportSha256:SHA(read('logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.json')),
 sourceM12OriginalVendorSha256:m12.originalStockVendorAPartitionSha256,
 sources:sources.map(x=>({id:x.id,path:x.file,sha256:x.sha,bytes:x.bytes,architecture:x.architecture,
  dynamicSymbolEntryCount:x.dynamicSymbolEntryCount,
  exportedCount:x.exportedCount,importedCount:x.importedCount})),
 fingerprintExtension:{
  stockSoname:'vendor.xiaomi.hardware.fingerprintextension@1.0.so',
  donorSoname:'vendor.xiaomi.hardware.fingerprintextension@1.0.so',
  stockA14Exported:old.size,donorA17Exported:current.size,
  commonExports:inter.length,stockOnlyExports:onlyOld,donorOnlyExports:onlyDonor,
  originalFingerprintServiceUndefinedSymbolsExportedByStockExtension:originalExtensionImported,
  thoseOriginalServiceImportsMissingFromExaminedDonorExtensionExports:missedInDonorExtension,
  matchingMangledSymbolsNotCxxAbiOrVtableEquivalence:true
 },
 wifiSystemIface:{
  sourcePath:by.stockA14WifiIface.file,
  sourceSha256:by.stockA14WifiIface.sha,
  sourceElf64Arm:true,
  directDtNeeded:['libbase.so','libc++.so','libc.so','libm.so','libdl.so'],
  sourceSoname:'libwifi-system-iface.so',
  stockExportedSymbolCount:stockWifiExports.size,
  originalImportSymbolMatches:originalWifiImports,
  sourceNameAbsentFromExaminedDonorA17SystemAndSystemExtLib64:true,
  missingFilenameDoesNotEstablishFullDonorAPEXVendorOrAndroidNamespaceAbsence:true
 },
 stagedLibraryFilePresence:visible,
 linkerConfigSources:linker,
 linkerConfigShaDiffer:true,
 originalA14DynamicLinkerConfigSemanticDiffAnalyzed:false,
 donorA17LinkerNamespaceRuntimeResolutionProven:false,
 originalFingerprintHalRegistrationProven:false,
 originalWifiHalRegistrationProven:false,
 originalDeviceSelectedSensorOrQcaFirmwareProven:false,
 sourceAbiExportedSymbolComparisonOnly:true,
 noProprietaryElfExecuted:true,noPrivatePersistRead:true,noSourceRomImagesChanged:true,
 deviceTouched:false,notFlashable:true,
 releaseDecision:'NO_GO_M14_FINGERPRINT_EXTENSION_EXPORTS_AND_WIFI_IFACE_A17_LINKER_NAMESPACE_UNVERIFIED'
};
const jsonPath='logs/compat-lab/kernel/m14-a14-a17-fingerprint-wifi-dynamic-symbol-linker-source-v1.json';
const mdPath='logs/compat-lab/kernel/m14-a14-a17-fingerprint-wifi-dynamic-symbol-linker-source-v1.md';
const md=[
 '# M14 source-only original Android14 vs Android17 HAL ELF symbols and linker provenance',
 '',
 'Both real Android14 stock and donor Android17 fingerprint-extension ELF64 libraries have the same SONAME but different source SHA/size. This is a bounded symbol-name comparison, **not an Android linker namespace or C++ ABI validation**.',
 '',
 '| Exact SHA-pinned source | Bytes | Defined dynamic exports | Undefined dynamic imports |',
 '|---|---:|---:|---:|',
 ...sources.map(x=>'| '+x.id+' | '+x.bytes+' | '+x.exportedCount+' | '+x.importedCount+' |'),
 '',
 'Fingerprint extension exported names: common '+inter.length+'; original A14 only '+onlyOld.length+'; donor A17 only '+onlyDonor.length+'. Of the original fingerprint service undefined symbols, '+originalExtensionImported.length+' match exports from original stock extension; '+missedInDonorExtension.length+' of those are not exported by examined donor extension. Symbol-name identity is weaker than VNDK linker runtime compatibility.',
 '',
 'Exact stock Wi-Fi libwifi-system-iface.so is 19,568 bytes ELF64 ARM64, SHA '+by.stockA14WifiIface.sha+', SONAME as filename, 5 DT_NEEDED. Missing from the examined A17 donor system/lib64 and system_ext/lib64 file names; APEX/vendor/alternate source paths and runtime namespaces remain open.',
 '',
 'Actual linker.config.pb files were SHA-verified: A14 stock '+linker[0].sha+' ('+linker[0].bytes+' bytes), A17 donor '+linker[1].sha+' ('+linker[1].bytes+' bytes). Binary protobuf semantic linker namespace resolution **not parsed**.',
 '',
 'Reproduce source JSON and Markdown by node tools/compat-lab/audit-m14-linker-symbol-source.js --verify. Original ROM, DTBO, init, kernel, phone and /persist unmodified and private Wi-Fi MAC never read. NOT FLASHABLE.'
].join('\n')+'\n';
const out=Buffer.from(JSON.stringify(report,null,2)+'\n');
if(process.argv.includes('--verify')){
 need(read(jsonPath).equals(out),'source M14 JSON byte mismatch');
 need(read(mdPath).equals(Buffer.from(md)),'source M14 MD byte mismatch');
}else{
 need(!fs.existsSync(at(jsonPath))&&!fs.existsSync(at(mdPath)),'no overwrite M14 report');
 fs.writeFileSync(at(jsonPath),out);fs.writeFileSync(at(mdPath),md);
}
console.log(JSON.stringify({status:report.status,extensionCommon:inter.length,
 stockOnly:onlyOld.length,donorOnly:onlyDonor.length,
 oldServiceImportsFromExtension:originalExtensionImported.length,
 theseMissingInDonor:missedInDonorExtension.length,
 wifiSourceSymbols:by.stockA14WifiIface.exported.length,
 wifiImportMatches:originalWifiImports.map(x=>({id:x.requestor,n:x.originalSourceWifiInterfaceExportSymbolImportMatches.length})),
 noRuntime:true,notFlashable:true}));
