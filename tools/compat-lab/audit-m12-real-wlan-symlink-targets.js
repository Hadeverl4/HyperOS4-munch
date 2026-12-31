#!/usr/bin/env node
'use strict';
// M12 secondary source audit: vendor_a EROFS inline symlink targets only.
// Do not follow /data, /persist links, inspect personal MAC or execute firmware.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=p=>path.join(root,p);
const read=p=>fs.readFileSync(at(p)),json=p=>JSON.parse(read(p).toString('utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const need=(x,m)=>{if(!x)throw Error('M12 OEM Wi-Fi EROFS link audit fail closed: '+m)};
const parent=json('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json');
need(parent.status==='M12_STOCK_VENDOR_EROFS_FULL_BINARY_PATHS_AND_WIFI_FIRMWARE_INDEX_SOURCE_ONLY'
 &&parent.originalStockVendorAPartitionSha256===
 '8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2'
 &&parent.independentFromSuperVendorCopySha256===parent.originalStockVendorAPartitionSha256
 &&parent.fsMetadata.magic==='0xe0f5e1e2'
 &&parent.fsMetadata.metaBlock===0
 &&parent.fsMetadata.blockBytes===4096,
 'original full source partition provenance incompatible');
const fw=parent.subtreeSearch.find(x=>x.root==='firmware');
const wifi=parent.subtreeSearch.find(x=>x.root==='etc/wifi');
need(fw&&wifi&&wifi.available===true&&wifi.count===wifi.items.length&&wifi.count===10
 &&fw.available===true,'full original vendor etc/wifi coverage changed');
const fileMap=new Map(wifi.items.map(i=>[i.path,i]));
need(fileMap.size===wifi.count&&fileMap.has('etc/wifi/qca6390/WCNSS_qcom_cfg.ini')
 &&!fileMap.has('etc/wifi/qca6490/WCNSS_qcom_cfg.ini')
 &&!fileMap.has('etc/wifi/WCNSS_qcom_cfg.ini'),
 'actual complete OEM etc/wifi entries changed');
const links=fw.items.filter(x=>x.kind==='symlink');
need(links.length===6&&new Set(links.map(x=>x.path)).size===6,
 'original six WLAN/MDSP firmware symlinks changed');
const fd=fs.openSync(at(parent.sourceVendorAPath),'r');
const readAt=(o,n)=>{need(o>=0&&n>=0&&o+n<=parent.originalStockVendorAPartitionBytes,'EROFS read OOB');
 const b=Buffer.alloc(n);need(fs.readSync(fd,b,0,n,o)===n,'short source read');return b};
const sb=readAt(1024,128);
need(sb.readUInt32LE(0)===0xe0f5e1e2&&sb.readUInt32LE(40)===0&&sb[12]===12,
 'EROFS header no longer matches pinned image');
const resolved=[];
for(const item of links){
 const off=item.nid*32,h=readAt(off,32);
 const fmt=h.readUInt16LE(0),xattr=h.readUInt16LE(2),mode=h.readUInt16LE(4),size=h.readUInt32LE(8);
 need((mode&0xf000)===0xa000&&(fmt&1)===0&&((fmt>>1)&7)===2
  &&size===item.bytes&&size>0&&size<256,'not compact inline EROFS link '+item.path);
 const attr=xattr?12+(xattr-1)*4:0,tail=(off+32+attr+3)&~3;
 need(tail%4096+size<=4096,'symlink tail spans EROFS block');
 const text=readAt(tail,size).toString('utf8');
 need(text.startsWith('/')&&!text.includes('\0'),'invalid symlink text');
 const withinVendor=text.startsWith('/vendor/'),inVendor=withinVendor?text.slice('/vendor/'.length):null;
 const itemFound=inVendor?fileMap.get(inVendor)||null:null;
 const category=withinVendor?itemFound?'VENDOR_SOURCE_SYMLINK_TARGET_PRESENT':'VENDOR_SOURCE_SYMLINK_TARGET_NOT_IN_STOCK_VENDOR':
  'RUNTIME_MOUNT_OUTSIDE_VENDOR_SOURCE_UNINSPECTED';
 resolved.push({originalPath:item.path,target:text,sourceInodeNid:item.nid,
  sourceSymlinkSize:size,sourceSymlinkSha256:sha(Buffer.from(text)),
  targetCategory:category,
  targetWithinVendorPath:inVendor,
  vendorImageHasExactTarget:withinVendor?!!itemFound:null,
  resolvedInRealDeviceRuntime:false});
}
fs.closeSync(fd);
resolved.sort((a,b)=>a.originalPath.localeCompare(b.originalPath));
const counts={
 vendorSourceValid:resolved.filter(x=>x.targetCategory==='VENDOR_SOURCE_SYMLINK_TARGET_PRESENT').length,
 vendorSourceMissing:resolved.filter(x=>x.targetCategory==='VENDOR_SOURCE_SYMLINK_TARGET_NOT_IN_STOCK_VENDOR').length,
 externalRuntimePaths:resolved.filter(x=>x.targetCategory==='RUNTIME_MOUNT_OUTSIDE_VENDOR_SOURCE_UNINSPECTED').length
};
need(counts.vendorSourceValid===1&&counts.vendorSourceMissing===2&&counts.externalRuntimePaths===3,
 'six symlink source categories have changed');
const by=new Map(resolved.map(x=>[x.originalPath,x]));
const variants=[
 ['qca6390','/vendor/etc/wifi/qca6390/WCNSS_qcom_cfg.ini',true],
 ['qca6490','/vendor/etc/wifi/qca6490/WCNSS_qcom_cfg.ini',false]
].map(([name,link,present])=>{
 const r=by.get('firmware/wlan/qca_cld/'+name+'/WCNSS_qcom_cfg.ini');
 need(r&&r.target===link&&r.vendorImageHasExactTarget===present,'variant source target mismatch '+name);
 const mac=by.get('firmware/wlan/qca_cld/'+name+'/wlan_mac.bin');
 need(mac&&mac.target==='/mnt/vendor/persist/wlan/wlan_mac.bin'
  &&mac.vendorImageHasExactTarget===null,
  'no private persist MAC was read');
 return {variant:name,configLinkTarget:link,targetInOriginalVendorImage:present,
  sourceSymlinkVerified:true,originalDTSSelectedBoardVariantUnknown:true};
});
need(by.get('firmware/wlan/qca_cld/WCNSS_qcom_cfg.ini')?.target===
 '/vendor/etc/wifi/WCNSS_qcom_cfg.ini'
 &&by.get('firmware/wlanmdsp.otaupdate')?.target==='/data/vendor/firmware/wlanmdsp.mbn',
 'shared wlan source link or firmware updater destination changed');
const hal=parent.exactOriginalVendorHalAndRcPaths.filter(x=>x.path.startsWith('bin/hw/'));
const libs=parent.subtreeSearch.find(x=>x.root==='lib64/hw');
need(hal.length===2&&hal.every(x=>x.entry?.kind==='file'&&x.entry.layout===3)
 &&libs.items.some(x=>x.path==='lib64/hw/fingerprint.fpc.so'&&x.layout===3)
 &&libs.items.some(x=>x.path==='lib64/hw/fingerprint.goodix.so'&&x.layout===3),
 'source HAL firmware binary presence changed');
const report={
 status:'M12_AUTHENTIC_VENDOR_WLAN_QCA6390_6490_EROFS_SYMLINK_TARGETS_RECONCILED_SOURCE_ONLY',
 originalVendorSha256:parent.originalStockVendorAPartitionSha256,
 completeVendorIndexReportSha256:sha(read('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json')),
  vendorEtcWifiSourceDirectoryFiles:wifi.count,
  originalWlanVariantSymlinks:variants,
  resolvedSourceSymlinks:resolved,
  sourceTargetCounts:counts,
  originalVendorHasFingerprintFpcAndGoodixHalLib64:true,
  originalVendorFingerprintAndWifiServiceExecutablesPresentAsCompressedEROFInodes:true,
  compressedVendorServiceELFNeededDependenciesExtracted:false,
  qca6490ExactConfigTargetMissingInOriginalVendorImage:true,
  genericWcnssExactConfigTargetMissingInOriginalVendorImage:true,
  absenceInStockVendorDoesNotProveRuntimePathUnavailable:true,
  selectedWlanChipsetVariantUnknown:true,
  userPersistWlanMacContentAccessed:false,
  deviceRuntimeWifiFirmwareSelectedAndVerified:false,
  noFirmwareBinaryOrKernelOrInitAltered:true,noDeviceAccess:true,
  notFlashable:true,
  releaseDecision:'NO_GO_WLAN_QCA_VARIANT_VENDOR_LINK_TARGET_ABSENCE_AND_RUNTIME_NOT_VERIFIED'
};
const dest='logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.json',
 doc='logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.md';
const md=[
 '# M12 authentic K40S vendor EROFS firmware symlink targets — source only',
 '',
 'The original vendor_a EROFS contains both FPC/Goodix fingerprint.so libraries and two original HAL service executable inode paths. Executables use compressed EROFS layout 3; ELF DT_NEEDED not extracted here.',
 '',
 'Source EROFS directory etc/wifi is complete for this bounded audit (10 children). All six WLAN/MDSP symlink targets were read directly from exact compact inline EROFS inode bytes, without following any target or reading private /persist.',
 '',
 '| Original OEM vendor symlink | Exact original target | Source target presence |',
 '|---|---|---|',
 ...resolved.map(x=>'| '+x.originalPath+' | '+x.target+' | '+x.targetCategory+' |'),
 '',
 'QCA6390 config link points to an actual vendor/etc/wifi/qca6390/WCNSS_qcom_cfg.ini original inode. QCA6490 config link points to vendor/etc/wifi/qca6490/WCNSS_qcom_cfg.ini, which is NOT present in this complete original source vendor directory; generic WCNSS link also points to a path not present in this vendor image. Does not prove that QCA6490 is present, selected, broken, or that runtime dynamic mount/SKU overlay fails.',
 'Both wlan_mac.bin symlinks target /mnt/vendor/persist/wlan/wlan_mac.bin; this private per-device data was neither accessed nor copied. wlanmdsp.otaupdate targets /data/vendor/firmware/wlanmdsp.mbn; this runtime file was not read.',
 '',
 'M11 fingerprint nodes and M10 generic WLAN built-in config do not prove actual hardware driver/HAL/firmware compatibility. NO_FLASH.',
 ''
].join('\n');
const rbytes=Buffer.from(JSON.stringify(report,null,2)+'\n'),dbytes=Buffer.from(md);
if(process.argv.includes('--verify')){
 need(read(dest).equals(rbytes),'M12 symlink JSON regeneration changed');
 need(read(doc).equals(dbytes),'M12 symlink MD regeneration changed');
}else{
 need(!fs.existsSync(at(dest))&&!fs.existsSync(at(doc)),'M12 report overwrite refused');
 fs.writeFileSync(at(dest),rbytes);fs.writeFileSync(at(doc),dbytes);
}
console.log(JSON.stringify({status:report.status,sourceTargets:counts,qca:variants,
 privateDataRead:false,notFlashable:true}));
