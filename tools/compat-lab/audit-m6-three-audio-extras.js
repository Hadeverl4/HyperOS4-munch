#!/usr/bin/env node
'use strict';
// Complete bounded 3/3 source-to-linked-symbol audit for the implicit early
// audio KOs. No kernel rebuild, OEM image edits, daemon or device calls.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=p=>path.join(root,p);
const need=(cond,msg)=>{if(!cond)throw Error('M6 audio 3-dependency fail-closed: '+msg)};
const read=p=>fs.readFileSync(at(p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const sha256=b=>crypto.createHash('sha256').update(b).digest('hex');
const sha1Git=b=>crypto.createHash('sha1').update('blob '+b.length).update(Buffer.from([0])).update(b).digest('hex');
const bundle=json('research/kernel-m6-audio-pinned-v1.json');
const matrix=json('logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json');
const inventory=json('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json');
const built=json('logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json');
const info=read('work/compat-lab/kernel-build-v2/build-info.txt').toString('utf8');
const config=read('work/compat-lab/kernel-build-v2/config').toString('utf8');
const imageHash=sha256(read('work/compat-lab/kernel-build-v2/Image'));
const sysmapBuffer=read('work/compat-lab/kernel-build-v2/System.map');
const sysmap=sysmapBuffer.toString('utf8').split(/\r?\n/);
need(bundle.status==='PINNED_KERNEL_AUDIO_SOURCE_V1_PC_RESEARCH_ONLY'
 &&bundle.repository==='LineageOS/android_kernel_xiaomi_sm8250'
 &&bundle.commit==='6b34d24765327d746074c8e53b5ad0d24a51acc7'
 &&bundle.notFlashable===true&&bundle.notRuntimeValidated===true,
 'wrong remote source revision or source status');
need(info.includes(bundle.repository+' @ '+bundle.commit)
 &&info.includes('image_sha256='+imageHash)
 &&info.includes('PC_TRIAL_BUILD_V2_NOT_FOR_FLASHING')
 &&matrix.trialKernelImageSha256===imageHash&&built.trialImageSha256===imageHash,
 'trial kernel output/commit mismatch');
const sources=new Map();
for(const f of bundle.files) {
 const raw=Buffer.from(f.content,'utf8');
 need(f.gitBlobSha1===sha1Git(raw),'git blob SHA1 mismatch '+f.path);
 need(!sources.has(f.path),'duplicate cached file');
 sources.set(f.path,f.content);
}
need(sources.size===5,'expected exact 5 complete pinned audio source files');
function source(p){need(sources.has(p),'missing source '+p);return sources.get(p)}
const c='techpack/audio/config/konaauto.conf',
 h='techpack/audio/config/konaautoconf.h',
 soc='techpack/audio/soc/Kbuild',
 codec='techpack/audio/asoc/codecs/Kbuild';
const mapEntries=sysmap.map(l=>{
 const m=l.match(/^([0-9a-fA-F]+)\s+([a-zA-Z])\s+(\S+)$/);
 return m?{address:m[1],binding:m[2],symbol:m[3]}:null;
}).filter(Boolean);
need(mapEntries.length>50000,'trial System.map likely incomplete');
const exactSymbol=name=>mapEntries.filter(e=>e.symbol===name);
const expected=[...matrix.earlyInitAudio.extraDependencies].sort();
need(JSON.stringify(expected)===JSON.stringify(['audio_mbhc.ko','audio_swr_ctrl.ko','audio_wcd9xxx.ko']),
 'early init transitive dependency set mismatch');
need(matrix.summary.earlyInitAudioModules===26
 &&matrix.summary.earlyInitDependencyClosureCount===29
 &&matrix.summary.earlyInitExtraDependencies===3
 &&inventory.moduleCount===44,'source dependency counts mismatch');
function checkObject(file,cases) {
 const text=source(file);
 for(const s of cases)need(text.includes(s),'Kbuild exact binding missing: '+s+' in '+file);
}
const plans=[
 {
  module:'audio_swr_ctrl.ko',
  internalDriver:'swr_ctrl_dlkm.o',
  path:soc,
  configFlags:['CONFIG_SOUNDWIRE_MSTR_CTRL'],
  kbuildEvidence:['ifdef CONFIG_SOUNDWIRE_MSTR_CTRL','SWR_CTRL_OBJS += swr-mstr-ctrl.o',
   'obj-$(CONFIG_SOUNDWIRE_MSTR_CTRL) += swr_ctrl_dlkm.o',
   'swr_ctrl_dlkm-y := $(SWR_CTRL_OBJS)'],
  builtInObjects:['techpack/audio/soc/swr-mstr-ctrl.o'],
  symbols:['swrm_probe','swrm_remove']
 },
 {
  module:'audio_mbhc.ko',
  internalDriver:'mbhc_dlkm.o',
  path:codec,
  configFlags:['CONFIG_SND_SOC_WCD_MBHC','CONFIG_SND_SOC_WCD_MBHC_ADC'],
  kbuildEvidence:['ifdef CONFIG_SND_SOC_WCD_MBHC','MBHC_OBJS += wcd-mbhc-v2.o',
    'ifdef CONFIG_SND_SOC_WCD_MBHC_ADC','MBHC_OBJS += wcd-mbhc-adc.o',
    'obj-$(CONFIG_SND_SOC_WCD_MBHC) += mbhc_dlkm.o',
    'mbhc_dlkm-y := $(MBHC_OBJS)'],
  builtInObjects:['techpack/audio/asoc/codecs/wcd-mbhc-v2.o','techpack/audio/asoc/codecs/wcd-mbhc-adc.o'],
  symbols:['wcd_mbhc_init','wcd_mbhc_deinit','wcd_mbhc_adc_init']
 },
 {
  module:'audio_wcd9xxx.ko',
  internalDriver:'wcd9xxx_dlkm.o',
  path:codec,
  configFlags:['CONFIG_SND_SOC_WCD9XXX_V2','CONFIG_WCD9XXX_CODEC_CORE_V2'],
  kbuildEvidence:['ifdef CONFIG_SND_SOC_WCD9XXX_V2','WCD9XXX_OBJS += wcd9xxx-soc-init.o',
    'obj-$(CONFIG_SND_SOC_WCD9XXX_V2) += wcd9xxx_dlkm.o',
    'wcd9xxx_dlkm-y := $(WCD9XXX_OBJS)',
    'CORE_OBJS += wcd9xxx-core-init.o',
    'obj-$(CONFIG_WCD9XXX_CODEC_CORE_V2) += wcd_core_dlkm.o'],
  builtInObjects:['techpack/audio/asoc/codecs/wcd9xxx-soc-init.o','techpack/audio/asoc/codecs/wcd9xxx-core-init.o'],
  symbols:['wcd9xxx_soc_init','wcd9xxx_core_init','wcd9xxx_irq_drv_init']
 }
];
const rows=plans.map(plan=>{
 const original=inventory.modules.find(m=>m.name===plan.module);
 need(!!original&&original.vermagic.startsWith('4.19.157-perf'),'original stock KO evidence '+plan.module);
 need(matrix.earlyInitAudio.dependencyClosure.includes(plan.module),'module not in early-init closure');
 need(!matrix.earlyInitAudio.modules.includes(plan.module),'module should be transitive-only');
 checkObject(plan.path,plan.kbuildEvidence);
 const configs=plan.configFlags.map(flag=>{
  need(source(c).includes('export '+flag+'=y'),'kona auto config not y: '+flag);
  need(source(h).includes('#define '+flag+' 1'),'kona autoconf header not enabled: '+flag);
  return {symbol:flag,konaConfY:true,konaAutoconfDefined:true};
 });
 const mapSymbols=plan.symbols.map(sym=>{
  const xs=exactSymbol(sym);
  need(xs.length===1,'expected one exact final System.map symbol '+sym+' got '+xs.length);
  return {symbol:sym,address:xs[0].address,binding:xs[0].binding};
 });
 return {
  stockModule:plan.module,
  stockModuleSha256:original.sha256,stockVermagic:original.vermagic,
  sourceKbuildPath:plan.path,
  sourceKbuildGitBlobSha1:bundle.files.find(f=>f.path===plan.path).gitBlobSha1,
  originalInternalDriverHint:original.modname,
  kernelKbuildTarget:plan.internalDriver,
  candidateObjectPaths:plan.builtInObjects,
  selectedConfigs:configs,
  finalSystemMapSymbols:mapSymbols,
  sourceCodeAndLinkerSymbolPathsFound:true,
  originalModuleLoadSemanticsEquivalent:false,
  codecProbeOnMunchValidated:false,
  audioFirmwareAndHALRuntimeValidated:false
 };
});
need(rows.length===3&&rows.every(r=>r.sourceCodeAndLinkerSymbolPathsFound),'cannot prove three bounded source candidate paths');
const core=source('techpack/audio/asoc/codecs/wcd9xxx-core-init.c');
need(core.includes('module_init(wcd9xxx_core_init)')
 &&core.includes('wcd9xxx_irq_drv_init()')
 &&core.includes('msm_cdc_pinctrl_drv_init()'),'WCD core init source binding changed');
const out={
 status:'M6_EARLY_AUDIO_THREE_TRANSITIVE_DEPENDENCY_SOURCE_BINDINGS_VERIFIED_NOT_RUNTIME',
 definitionOf100Percent:'All three originally omitted modules have pinned Kbuild/config paths and exact trial Image System.map symbols; no runtime equivalence claims',
 totalTransitiveExtras:3,sourceBoundExtraCount:rows.length,
 sourceCoveragePercent:100,deviceRuntimeVerifiedCount:0,deviceRuntimeCoveragePercent:0,
 exactKernelCommit:bundle.commit,repository:bundle.repository,
 pinnedGitBundlePath:'research/kernel-m6-audio-pinned-v1.json',
 pinnedGitBundleSha256:sha256(read('research/kernel-m6-audio-pinned-v1.json')),
 trialKernelImageSha256:imageHash,trialSystemMapSha256:sha256(sysmapBuffer),totalSystemMapEntries:mapEntries.length,
 originalSourceData:'logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json',
 sourceModuleMatrixSha256:sha256(read('logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json')),
 sourceCoreInitCallsVerified:true,
 sourceRows:rows,
 legacyModule44AbiFixed:false,
 earlyAudio29RuntimeResolved:false,
 noModifiedKernelOrOriginalVendorRc:true,
 noImageBuilt:true,phoneTouched:false,notFlashable:true,
 releaseDecision:'NO_GO_AUDIO_KBUILD_AND_SYMBOL_SOURCE_COMPLETE_NOT_PROBE_OR_FIRMWARE'
};
const target='logs/compat-lab/kernel/m6-three-audio-extra-source-symbol-v2.json';
if(process.argv.includes('--verify')) {
 need(fs.existsSync(at(target)),'missing existing v2 report');
 need(read(target).equals(Buffer.from(JSON.stringify(out,null,2)+'\n')),'source rerun differs from v2 report');
} else {
 need(!fs.existsSync(at(target)),'refuse to overwrite prior audit');
 fs.writeFileSync(at(target),JSON.stringify(out,null,2)+'\n');
}
console.log(JSON.stringify({status:out.status,sourceCoveragePercent:out.sourceCoveragePercent,deviceRuntimeCoveragePercent:0,
  finalKernelImageSha256:imageHash,threeExtras:rows.map(r=>({module:r.stockModule,objects:r.candidateObjectPaths,symbols:r.finalSystemMapSymbols.map(x=>x.symbol)})),
  notFlashable:true,report:target}));
