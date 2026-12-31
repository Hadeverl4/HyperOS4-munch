#!/usr/bin/env node
'use strict';
// M10 PC-only conservative source audit of 12 remaining stock .ko. Never flash or edit init.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),abs=x=>path.join(root,x);
const read=x=>fs.readFileSync(abs(x)),parse=x=>JSON.parse(read(x).toString('utf8'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const blob=x=>crypto.createHash('sha1').update('blob '+x.length).update(Buffer.from([0])).update(x).digest('hex');
const need=(x,m)=>{if(!x)throw Error('M10 source triage NO GO: '+m)};
const b=parse('research/kernel-m10-twelve-ko-source-pinned-v2.json');
const m9=parse('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json');
const inv=parse('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json');
const commit='6b34d24765327d746074c8e53b5ad0d24a51acc7';
need(b.status==='M10_PINNED_STOCK_UNRESOLVED_KO_KERNEL_SOURCE_17_BLOBS'
 &&b.commit===commit&&b.files.length===17&&b.sourceOnly&&b.notFlashable,'pinned source version');
const sources=new Map();
for(const f of b.files){
 need(!sources.has(f.path)&&blob(Buffer.from(f.content,'utf8'))===f.gitBlobSha1,'Git blob SHA '+f.path);
 sources.set(f.path,f.content);
}
const srcFile=x=>{need(sources.has(x),'missing source '+x);return sources.get(x)};
const cfg=read('work/compat-lab/kernel-build-v2/config').toString('utf8');
const map=read('work/compat-lab/kernel-build-v2/System.map').toString('utf8');
const imageSha=sha(read('work/compat-lab/kernel-build-v2/Image'));
const mapSha=sha(Buffer.from(map,'utf8'));
need(imageSha===m9.trialImageSha256&&mapSha===m9.trialSystemMapSha256
 &&read('work/compat-lab/kernel-build-v2/build-info.txt').toString('utf8').includes('image_sha256='+imageSha),'trial kernel provenance');
const val=k=>cfg.match(new RegExp('^'+k+'=(.+)$','m'))?.[1]||(
 cfg.includes('# '+k+' is not set')?'n':'NOT_DECLARED');
const syms=name=>map.split(/\r?\n/).filter(x=>new RegExp('^[0-9a-fA-F]+ [a-zA-Z] '+name+'$').test(x));
const has=(file,token)=>{need(srcFile(file).includes(token),file+' missing '+token)};
const rows=[];
const add=(name,category,ev)=>{
 need(!rows.some(x=>x.name===name),'duplicate '+name);
 rows.push({name,category,evidence:ev,originalKoAbiCompatible:false,
   driverRuntimeEquivalentProven:false,initActionSafeToRewrite:false});
};
const fingerprint=[
 ['fpc1540.ko','CONFIG_FINGERPRINT_FPC','drivers/input/fingerprint/fpc/Makefile','fpc1020_tee.o','drivers/input/fingerprint/fpc/fpc1020_tee.c','fpc1020_probe','fpc/'],
 ['gf_spi.ko','CONFIG_FINGERPRINT_GOODIX','drivers/input/fingerprint/goodix/Makefile','gf_spi.o','drivers/input/fingerprint/goodix/gf_spi.c','gf_probe','goodix/']
];
for(const [name,key,kbuild,obj,source,probe,subdir] of fingerprint){
 need(val(key)==='y',name+' config not built-in');
 has('arch/arm64/configs/vendor/xiaomi/munch.config',key+'=y');
 has('drivers/input/fingerprint/Makefile','obj-$('+key+')');
 has(kbuild,'obj-$('+key+')');has(kbuild,obj);has(source,probe);
 const found=syms(probe);need(found.length===1,'missing linked '+probe);
 add(name,'EXACT_FAMILY_BUILTIN_KBUILD_AND_PROBE_SOURCE_ONLY',{
   config:key,value:'y',kbuild,object:obj,source,probe,linkedSymbol:found[0],
   exactOriginalSensorAndBiometricHALRuntimeVerified:false});
}
need(val('CONFIG_USB_GSPCA')==='m','GSPCA expected loadable m');
has('drivers/media/usb/gspca/Makefile','obj-$(CONFIG_USB_GSPCA)');
has('drivers/media/usb/gspca/Makefile','gspca_main.o');
need(srcFile('drivers/media/usb/gspca/gspca.c').length>10000,'GSPCA source truncated');
add('gspca_main.ko','SOURCE_KBUILD_CONFIG_M_NOT_BUILTIN',{
 config:'CONFIG_USB_GSPCA',value:'m',kbuild:'drivers/media/usb/gspca/Makefile',
 originalKoCompatible:false,trialKoArtifactValidated:false});
const disabled=[
 ['llcc_perfmon.ko','CONFIG_QCOM_LLCC_PERFMON','n','drivers/soc/qcom/Makefile','llcc_perfmon.o'],
 ['mpq-adapter.ko','CONFIG_DVB_MPQ','n','drivers/media/platform/msm/dvb/adapter/Makefile','mpq-adapter.o'],
 ['mpq-dmx-hw-plugin.ko','CONFIG_DVB_MPQ_DEMUX','NOT_DECLARED','drivers/media/platform/msm/dvb/demux/Makefile','mpq-dmx-hw-plugin.o'],
 ['rdbg.ko','CONFIG_MSM_RDBG','n','drivers/char/Makefile','rdbg.o']
];
for(const [name,key,value,kbuild,obj] of disabled){
 need(val(key)===value,name+' config mismatch '+val(key));
 has(kbuild,'obj-$('+key+')');has(kbuild,obj);
 if(name==='llcc_perfmon.ko')has('drivers/soc/qcom/Kconfig','config QCOM_LLCC_PERFMON');
 if(name==='rdbg.ko')has('drivers/char/Kconfig','config MSM_RDBG');
 add(name,value==='n'?'PINNED_KBUILD_DISABLED':'PINNED_KBUILD_CONFIG_NOT_DECLARED',{
   config:key,value,kbuild,object:obj,trialKernelConfiguredToBuildExactDriver:false});
}
need(val('CONFIG_DVB_MPQ')==='n','DVB MPQ parent expected disabled');
has('drivers/media/platform/msm/dvb/Makefile','obj-$(CONFIG_DVB_MPQ)');
has('drivers/media/platform/msm/dvb/Makefile','obj-$(CONFIG_DVB_MPQ_DEMUX)');
need(val('CONFIG_QCA_CLD_WLAN')==='y','generic WLAN kernel expected built in');
has('drivers/staging/qcacld-3.0/Kbuild','obj-$(CONFIG_QCA_CLD_WLAN)');
const wlan=syms('hdd_wlan_startup');need(wlan.length===1,'generic WLAN linked symbol missing');
for(const name of ['qca_cld3_qca6390.ko','qca_cld3_qca6490.ko']){
 add(name,'GENERIC_QCA_BUILTIN_VARIANT_NOT_EQUIVALENT',{
  genericConfig:'CONFIG_QCA_CLD_WLAN',value:'y',linkedGenericSymbol:wlan[0],
  exactQCA6390Or6490FirmwareBoardVariantVerified:false});
}
for(const name of ['fragmentize.ko','lcd.ko','sla.ko']){
 add(name,'NO_EXACT_MATCH_IN_PINNED_SOURCE_SET',{
  absenceFrom17SelectedPinnedFilesDoesNotProveSourceAbsent:true,
  preciseKbuildOrLinkedProbeVerified:false});
}
const unresolved=m9.modules.filter(x=>x.sourceCategory==='EXACT_BUILTIN_EQUIVALENCE_NOT_PROVEN')
 .map(x=>x.name).sort();
need(unresolved.length===12&&rows.length===12
 &&JSON.stringify(rows.map(x=>x.name).sort())===JSON.stringify(unresolved),'M9 original 12 names mismatch');
for(const r of rows){
 const old=m9.modules.find(x=>x.name===r.name),vendor=inv.modules.find(x=>x.name===r.name);
 need(old&&vendor&&old.sha256===vendor.sha256&&old.originalKoAbiCompatible===false,
  'original KO SHA/ABI mismatch '+r.name);
}
const classes=Object.fromEntries([...new Set(rows.map(x=>x.category))].sort()
 .map(x=>[x,rows.filter(y=>y.category===x).length]));
need(classes.EXACT_FAMILY_BUILTIN_KBUILD_AND_PROBE_SOURCE_ONLY===2
 &&classes.SOURCE_KBUILD_CONFIG_M_NOT_BUILTIN===1
 &&classes.PINNED_KBUILD_DISABLED===3
 &&classes.PINNED_KBUILD_CONFIG_NOT_DECLARED===1
 &&classes.GENERIC_QCA_BUILTIN_VARIANT_NOT_EQUIVALENT===2
 &&classes.NO_EXACT_MATCH_IN_PINNED_SOURCE_SET===3,'category counts unexpectedly changed');
const result={
 status:'M10_12_ORIGINAL_STOCK_KO_PINNED_BUILD_AND_LINKER_AUDITED_NOT_RUNTIME_EQUIVALENT',
 pinnedKernelCommit:commit,pinnedSourceRepo:b.repository,pinnedGitBlobCount:17,
 sourceBundleSha256:sha(read('research/kernel-m10-twelve-ko-source-pinned-v2.json')),
 previousM9ReportSha256:sha(read('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json')),
 trialKernelImageSha256:imageSha,trialSystemMapSha256:mapSha,
 originalTwelveNameSourceTriageCount:12,originalTwelveRuntimeValidatedCount:0,
 classificationCounts:classes,rows,
 original44KOsDirectlyCompatible:false,original28InitActionsMigrated:false,
 trialGspcaBuiltAndStagedModuleVerified:false,
 fullDeviceFingerprintProbeAndHALVerified:false,
 wlanBothVariantFirmwareVerified:false,
 noKernelOrOriginalInitOrFirmwareChanges:true,noPhoneActions:true,notFlashable:true,
 releaseDecision:'NO_GO_12_KO_SOURCES_NOT_DRIVER_RUNTIME_OR_INIT_MODULE_EQUIVALENCE'};
const out='logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.json';
const md='logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.md';
const lines=[
 '# M10 — 12 stock KO exact pinned source build review',
 '',
 'Source-classified 12/12 previous unresolved names; 0/12 device-runtime-equivalent verified. Original KO ABI remains 0/44 compatible with trial kernel.',
 '',
 '| OEM stock KO | Source class | Config/source evidence |',
 '|---|---|---|',
 ...rows.map(x=>'| '+x.name+' | '+x.category+' | '+JSON.stringify(x.evidence).slice(0,190).replaceAll('|','/')+' |'),
 '',
 'Exact fingerprint FPC and Goodix kernels are built-in and linked by their own probe symbols, but FPC1540 versus FPC1020 sensor and fingerprint HAL are not proven. USB_GSPCA=m requires an actual trial-built module and cannot be replaced with incompatible original KO. LLCC_PERFMON, DVB MPQ adapter and MSM_RDBG are disabled, DVB_MPQ_DEMUX option absent in trial config. Two separate original QCA WLAN KOs cannot be inferred equivalent from a generic WLAN builtin. Fragmentize, LCD and SLA have no proven exact source in 17 pinned files, not proof of absence from repository.',
 '',
 'Original init, vendor KOs, kernel Image, DTBO, vbmeta, firmware and phone untouched. Source triage is NOT a flash release.',
 '',
 'Replay: node tools/compat-lab/audit-m10-twelve-ko-sources.js --verify',
 ''
].join('\n');
const bytes=Buffer.from(JSON.stringify(result,null,2)+'\n');
const text=Buffer.from(lines);
if(process.argv.includes('--verify')){
 need(read(out).equals(bytes),'saved JSON no longer equals rederived sources');
 need(read(md).equals(text),'saved MD no longer equals rederived sources');
}else{
 need(!fs.existsSync(abs(out))&&!fs.existsSync(abs(md)),'would overwrite historical M10 report');
 fs.writeFileSync(abs(out),bytes);fs.writeFileSync(abs(md),text);
}
console.log(JSON.stringify({status:result.status,classes,sourceClassified:12,
 hardwareVerified:0,notFlashable:true,json:out}));
