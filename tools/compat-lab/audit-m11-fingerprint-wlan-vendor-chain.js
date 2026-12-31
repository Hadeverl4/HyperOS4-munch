#!/usr/bin/env node
'use strict';
// M11: exact source/hardware-data/Android-vendor interface audit. Offline only.
// This does not select a live overlay, probe an actual fingerprint or run HAL.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=x=>path.join(root,x);
const read=x=>fs.readFileSync(at(x)),json=x=>JSON.parse(read(x).toString('utf8'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const blob=x=>crypto.createHash('sha1').update('blob '+x.length).update(Buffer.from([0])).update(x).digest('hex');
const need=(ok,msg)=>{if(!ok)throw Error('M11 fingerprint/HAL/DTBO source audit fail closed: '+msg)};
const U=(b,o)=>{need(o>=0&&o+4<=b.length,'u32 out of bounds');return b.readUInt32BE(o)};
const slice=(b,o,n)=>{need(o>=0&&n>=0&&o+n<=b.length,'slice out of range');return b.subarray(o,o+n)};
const str=(b,o)=>{need(o>=0&&o<b.length,'invalid FDT string offset');const z=b.indexOf(0,o);need(z>=o,'missing terminator');return b.toString('utf8',o,z)};
function fdt(buffer){
 need(U(buffer,0)===0xd00dfeed&&U(buffer,4)===buffer.length,'bad FDT header');
 const st=U(buffer,8),off=U(buffer,12),strings=slice(buffer,off,U(buffer,32)),size=U(buffer,36);
 need(st+size<=buffer.length,'bad FDT struct size');
 const nodes=new Map(),stack=[];let q=st,end=false;
 while(q<st+size){
  const token=U(buffer,q);q+=4;
  if(token===1){
   const name=str(buffer,q);q=(q+Buffer.byteLength(name)+4)&~3;
   stack.push(name);const key='/'+stack.filter(Boolean).join('/');
   need(!nodes.has(key),'duplicate DT key '+key);nodes.set(key,new Map());
  }else if(token===2){need(stack.length>0,'FDT stack underflow');stack.pop()}
  else if(token===3){
   const length=U(buffer,q),nameOff=U(buffer,q+4);q+=8;
   const name=str(strings,nameOff),value=slice(buffer,q,length),key='/'+stack.filter(Boolean).join('/');
   need(nodes.has(key)&&!nodes.get(key).has(name),'orphan/duplicate property');
   nodes.get(key).set(name,value);q=(q+length+3)&~3;
  }else if(token===4)continue;
  else if(token===9){need(stack.length===0,'open DT nodes');end=true;break}
  else throw Error('unknown DT token '+token);
 }
 need(end,'missing FDT end');return nodes;
}
const desc=(p,n)=>p?.get(n)?.toString('utf8').split('\0').filter(Boolean)||[];
const cells=(p,n)=>{const b=p?.get(n);if(!b)return null;need(b.length%4===0,'not a cell array '+n);
 return Array.from({length:b.length/4},(_,i)=>U(b,4*i))};
const manifestFinger='etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml';
const manifestExt='etc/vintf/manifest/manifest_fpc.xml';
const manifestWifi='etc/vintf/manifest/android.hardware.wifi@1.0-service.xml';
const initFinger='etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc';
const initWifi='etc/init/android.hardware.wifi@1.0-service.rc';
const initFpc='etc/init/init.fpc1540_ko.rc';
const initGoodix='etc/init/init.gf_spi_ko.rc';
const vendorPrefix='logs/vintf/unpacked/munch-vendor/';
const vendorPaths=[manifestFinger,manifestExt,manifestWifi,initFinger,initWifi,initFpc,initGoodix];
const vendor={};
for(const x of vendorPaths){const b=read(vendorPrefix+x);vendor[x]={path:vendorPrefix+x,sha256:sha(b),bytes:b.length};}
const fr=read(vendorPrefix+initFinger).toString('utf8');
const wr=read(vendorPrefix+initWifi).toString('utf8');
const fp=read(vendorPrefix+initFpc).toString('utf8');
const gx=read(vendorPrefix+initGoodix).toString('utf8');
const fxml=read(vendorPrefix+manifestFinger).toString('utf8');
const xxml=read(vendorPrefix+manifestExt).toString('utf8');
const wxml=read(vendorPrefix+manifestWifi).toString('utf8');
need(fr.includes('service vendor.fps_hal /vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service')
 &&fr.includes('class late_start')
 &&fr.includes('/dev/goodix_fp')&&fr.includes('/sys/bus/platform/devices/soc:fingerprint_fpc/irq')
 &&gx.includes('insmod /vendor/lib/modules/gf_spi.ko')
 &&fp.includes('insmod /vendor/lib/modules/fpc1540.ko')
 &&wr.includes('service vendor.wifi_hal_legacy /vendor/bin/hw/android.hardware.wifi@1.0-service')
 &&wr.includes('SYS_MODULE'),'original service/init source differences');
need(fxml.includes('android.hardware.biometrics.fingerprint')
 &&fxml.includes('<version>2.1</version>')
 &&xxml.includes('com.fingerprints.extension')
 &&xxml.includes('<version>3.0</version>')
 &&wxml.includes('android.hardware.wifi')&&wxml.includes('<version>1.4</version>'),
 'original HIDL manifest source differs');
const m9=json('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json');
const m10=json('logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.json');
const m7=json('research/kernel-m7-munch-charger-pinned-v1.json');
const m10src=json('research/kernel-m10-twelve-ko-source-pinned-v2.json');
const oldFpc=m9.originalInitFileSha256[initFpc];
const oldGx=m9.originalInitFileSha256[initGoodix];
need(oldFpc===vendor[initFpc].sha256&&oldGx===vendor[initGoodix].sha256,'original M9 init module integrity');
need(m10.pinnedKernelCommit===m7.commit&&m7.commit===m10src.commit&&
 m10.originalTwelveRuntimeValidatedCount===0,'pinned source M7-M10 mismatch');
for(const f of [...m7.files,...m10src.files])
 need(blob(Buffer.from(f.content,'utf8'))===f.gitBlobSha1,'pinned Git sha mismatch '+f.path);
const dtsi=m7.files.find(x=>x.path==='arch/arm64/boot/dts/vendor/qcom/munch-sm8250.dtsi');
const fc=m10src.files.find(x=>x.path==='drivers/input/fingerprint/fpc/fpc1020_tee.c');
const gc=m10src.files.find(x=>x.path==='drivers/input/fingerprint/goodix/gf_spi.c');
need(dtsi&&fc&&gc,'required pinned exact driver sources missing');
const extractNode=name=>{
 const match=dtsi.content.match(new RegExp('\\b'+name+'\\s*\\{([\\s\\S]*?)\\n\\s*\\};'));
 need(match,'Munch DTS missing '+name);return match[1];
};
const fpcNode=extractNode('fingerprint_fpc'),goodNode=extractNode('fingerprint_goodix');
need(fpcNode.includes('"fpc,fpc1020"')
 &&goodNode.includes('"goodix,fingerprint"')
 &&fpcNode.includes('fpc,gpio_rst')&&fpcNode.includes('fpc,gpio_irq')
 &&goodNode.includes('goodix,gpio-reset')&&goodNode.includes('goodix,gpio-irq')
 &&fpcNode.includes('<&tlmm 24 0x0>')&&fpcNode.includes('<&tlmm 23 0x0>')
 &&goodNode.includes('<&tlmm 24 0x0>')&&goodNode.includes('<&tlmm 23 0x0>')
 &&fpcNode.includes('status = "ok"')&&goodNode.includes('status = "ok"'),
 'pinned DTS fingerprint mux gpio not as expected');
need(fc.content.includes('"fpc,fpc1020"')
 &&fc.content.includes('fpc,gpio_irq')
 &&fc.content.includes('fpc1020_probe')
 &&gc.content.includes('GF_SPIDEV_NAME "goodix,fingerprint"')
 &&gc.content.includes('gf_probe'),'pinned C driver compatible/gpio source diverged');
const images=json('logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json');
const stock=read(images.source.path),trial=read(images.trial.path);
const prev=json('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json');
need(sha(stock)===prev.inputOriginalSha256&&sha(stock)===images.source.sha256
 &&sha(trial)===prev.inputTrialSha256&&sha(trial)===images.trial.sha256
 &&prev.uniquelyNamedMunchIndex===16&&prev.uniquelyRootBoardId50Index===16,
 'original/trial FDT SHA or identity mismatch');
const entry=prev.originalMunchEntry.dtTable;
const stockDtb=slice(stock,entry.offset,entry.fdtBytes);
need(sha(stockDtb)===prev.originalMunchDtbSha256,'stock munch DTBO entry16 SHA');
const sourceFdt=fdt(stockDtb),trialFdt=fdt(trial);
const targets=['fpc,fpc1020','goodix,fingerprint'];
function probe(nodes){
 const pairs=[...nodes].flatMap(([loc,props])=>{
  const compat=desc(props,'compatible');
  if(!compat.some(x=>targets.includes(x)))return [];
  const found=targets.find(x=>compat.includes(x));
  return [{path:loc,compatible:compat,family:found==='fpc,fpc1020'?'FPC':'GOODIX',
   status:desc(props,'status'),
   fpcResetGpioCells:cells(props,'fpc,gpio_rst'),
   fpcIrqGpioCells:cells(props,'fpc,gpio_irq'),
   goodixResetGpioCells:cells(props,'goodix,gpio-reset'),
   goodixIrqGpioCells:cells(props,'goodix,gpio-irq'),
   pinctrlNames:desc(props,'pinctrl-names'),
   vregSupplyPhandle:cells(props,'fp_vdd_vreg-supply'),
   gpioCellsContainPhandleNumbersNotHardwareVerification:true}];
 });
 return pairs.sort((a,b)=>a.path.localeCompare(b.path));
}
const originalMatches=probe(sourceFdt),trialMatches=probe(trialFdt);
const sourceWifi=dtsi.content.match(/&wlan\s*\{([\s\S]*?)\n\s*\};/);
need(sourceWifi&&sourceWifi[1].includes('vdd-wlan-dig-supply')&&sourceWifi[1].includes('vdd-wlan-3antenna-supply'),
 'munch WLAN DTS source expected rails');
const config=read('work/compat-lab/kernel-build-v2/config').toString('utf8');
const map=read('work/compat-lab/kernel-build-v2/System.map').toString('utf8');
need(sha(read('work/compat-lab/kernel-build-v2/Image'))===m10.trialKernelImageSha256
 &&sha(Buffer.from(map,'utf8'))===m10.trialSystemMapSha256
 &&/^CONFIG_FINGERPRINT_FPC=y$/m.test(config)
 &&/^CONFIG_FINGERPRINT_GOODIX=y$/m.test(config)
 &&/^CONFIG_QCA_CLD_WLAN=y$/m.test(config)
 &&map.includes(' fpc1020_probe\n')&&map.includes(' gf_probe\n')
 &&map.includes(' hdd_wlan_startup\n'),'exact compiled kernel config/symbol missing');
const oFamilies=[...new Set(originalMatches.map(x=>x.family))].sort();
const tFamilies=[...new Set(trialMatches.map(x=>x.family))].sort();
const out={
 status:'M11_FINGERPRINT_WLAN_OEM_VS_TRIAL_FDT_VENDOR_HIDL_SOURCE_CHAIN_AUDITED_RUNTIME_NO_GO',
 sourceOnlyScope:'Original munch DTBO table entry16 and PC-trial overlay only; true bootloader-selected DTB/overlay, actual device sensor, HIDL registration and WLAN firmware unknown',
 pinnedKernelCommit:m7.commit,
 pinnedM7DtsiGitSha1:dtsi.gitBlobSha1,
 pinnedM10GitBundleSha256:sha(read('research/kernel-m10-twelve-ko-source-pinned-v2.json')),
 m10SourceReportSha256:sha(read('logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.json')),
 m9InitReportSha256:sha(read('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json')),
 stockOriginalDtboSha256:sha(stock),stockMunchEntry16FdtSha256:sha(stockDtb),
 trialDtboSha256:sha(trial),
 stockEntry16FingerprintNodes:originalMatches,
 trialOverlayFingerprintNodes:trialMatches,
 stockEntry16FingerprintFamilies:oFamilies,trialOverlayFingerprintFamilies:tFamilies,
 kernelSourceMunchDtsiFingerprint:{
  fpc:{compatible:'fpc,fpc1020',status:'ok',resetTlmmPin:24,irqTlmmPin:23,
   propertyReset:'fpc,gpio_rst',propertyIrq:'fpc,gpio_irq'},
  goodix:{compatible:'goodix,fingerprint',status:'ok',resetTlmmPin:24,irqTlmmPin:23,
   propertyReset:'goodix,gpio-reset',propertyIrq:'goodix,gpio-irq'},
  sameResetAndIrqPinsInSource:true,sourceDoesNotProveWhichVariantPresent:true,
  fpcAndGoodixCompiledBuiltIn:true},
 trialSourceFingerprintLinkedProbes:['fpc1020_probe','gf_probe'],
 trialSourceWlanLinkedGenericStartup:'hdd_wlan_startup',
 trialSourceWlanRails:['vdd-wlan-dig-supply','vdd-wlan-3antenna-supply'],
 originalVendorFiles:vendor,
 originalVendorFingerprintHidl:'android.hardware.biometrics.fingerprint@2.1::IBiometricsFingerprint/default',
 originalVendorFingerprintExtension:'com.fingerprints.extension@3.0 (non-AOSP extension)',
 originalVendorWifiHidl:'android.hardware.wifi@1.4::IWifi/default',
 originalVendorFingerprintServiceClass:'late_start',
 originalVendorFingerprintDevicePaths:['/dev/goodix_fp','/sys/bus/platform/devices/soc:fingerprint_fpc/irq'],
 originalVendorWifiServiceBinary:'/vendor/bin/hw/android.hardware.wifi@1.0-service',
 originalVendorFingerprintServiceBinary:'/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service',
 vendorBinaryPathsVerifiedInCurrentPartialUnpackedFiles:{
  fingerprint:fs.existsSync(at('logs/vintf/unpacked/munch-vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service')),
  wifi:fs.existsSync(at('logs/vintf/unpacked/munch-vendor/bin/hw/android.hardware.wifi@1.0-service'))
 },
 partialVendorMetadataExtractionDoesNotProveBinaryAbsentFromOriginalVendorImage:true,
 actualActiveFingerprintSensorUnknown:true,hardwareSelectedOverlayUnknown:true,
 fingerprintProbeRuntimeVerified:false,biometricHalRuntimeVerified:false,
 wifiQca6390Or6490SelectedRuntimeVerified:false,wlanFirmwareAndCalibrationMatched:false,
 sourceCompatibilityOnAndroid17Verified:false,
 notFlashable:true,noInitKernelImagesOrPhoneChanges:true,
 releaseDecision:'NO_GO_FINGERPRINT_VARIANT_WLAN_FIRMWARE_AND_HIDL_RUNTIME_UNVERIFIED'
};
const destination='logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json';
const md='logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.md';
const text=[
 '# M11 fingerprint + WLAN source and vendor service chain (no physical runtime)',
 '',
 'Authentic OEM DTBO munch entry16 and trial overlay parsed from immutable bytes; board ID50 unique source. Pinned munch .dtsi fingerprint FPC / Goodix both status ok and share TLMM reset GPIO24 and IRQ GPIO23. Exact FPC and Goodix compiled driver config=y and linked probes fpc1020_probe/gf_probe; **not proof both probe or either sensor physically exists**.',
 '',
 'OEM entry16 fingerprint nodes: '+originalMatches.length+'; families '+oFamilies.join(', ')+'. Trial fingerprint nodes: '+trialMatches.length+'; families '+tFamilies.join(', ')+'.',
 '',
 '| Image | FPC / Goodix matching FDT overlay node paths |',
 '|---|---|',
 ...[['OEM entry16',originalMatches],['PC-trial overlay',trialMatches]].map(([name,rows])=>'| '+name+' | '+rows.map(x=>x.family+' '+x.path+' status='+x.status.join('/')).join('; ')+' |'),
 '',
 'Original vendor metadata fingerprint HIDL 2.1, FPC extension HIDL 3.0, Wi-Fi HIDL IWifi 1.4, fingerprint service late_start; FPC and Goodix post-fs insmod still source-only; generic trial WLAN config=y and linked HDD startup but no matching QCA6390/QCA6490 firmware or actual hardware selection proof. Vendor service binary presence in metadata-only partial extraction is not original full image proof.',
 '',
 'No edits to init.rc, vendor HAL, firmware, DTBO, kernel, or device. Actual fingerprint HAL Android 17 compatibility, sensor probe and WLAN calibration/hardware remain NO GO.',
 ''
].join('\n');
const bytes=Buffer.from(JSON.stringify(out,null,2)+'\n');
const mdbytes=Buffer.from(text);
if(process.argv.includes('--verify')){
 need(read(destination).equals(bytes),'source report byte regeneration failed');
 need(read(md).equals(mdbytes),'source markdown byte regeneration failed');
}else{
 need(!fs.existsSync(at(destination))&&!fs.existsSync(at(md)),'do not overwrite report');
 fs.writeFileSync(at(destination),bytes);
 fs.writeFileSync(at(md),mdbytes);
}
console.log(JSON.stringify({status:out.status,stockFingerprintNodes:originalMatches.length,
 stockFamilies:oFamilies,trialNodes:trialMatches.length,trialFamilies:tFamilies,
 vendorHidlFingerprint:'2.1',wifi:'1.4',noDeviceValidation:true,report:destination}));
