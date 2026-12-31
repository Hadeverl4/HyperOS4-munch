#!/usr/bin/env node
'use strict';
// Read-only M9 migration triage. No vendor init/KO/kernel/image/phone writes.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=x=>path.join(root,x);
const read=x=>fs.readFileSync(at(x)),get=x=>JSON.parse(read(x).toString('utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const check=(v,s)=>{if(!v)throw Error('M9 fail closed: '+s)};
const paths={
 matrix:'logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json',
 inventory:'logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json',
 init:'logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json',
 triggers:'logs/compat-lab/kernel/init-module-trigger-context-v1.json',
 audio:'logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json',
 extras:'logs/compat-lab/kernel/m6-three-audio-extra-source-symbol-v2.json',
 nonstock:'logs/compat-lab/kernel/m6-nonstock-five-init-module-source-triage-v1.json'
};
const reports=Object.fromEntries(Object.entries(paths).map(([k,v])=>[k,get(v)]));
const {matrix:m,inventory:inv,init,triggers:t,audio,extras,nonstock}=reports;
const sourceSha=Object.fromEntries(Object.entries(paths).map(([k,v])=>[k,sha(read(v))]));
const kernel='work/compat-lab/kernel-build-v2/';
const imageSha=sha(read(kernel+'Image')),mapSha=sha(read(kernel+'System.map'));
const cfg=read(kernel+'config').toString('utf8'),symbols=read(kernel+'System.map').toString('utf8');
check(m.summary.stockModuleCount===44&&m.summary.initCommandCount===28&&m.summary.initModuleReferences===54
 &&m.summary.sourceDependencyEdges===131&&m.summary.earlyInitDependencyClosureCount===29
 &&m.summary.uniqueNonStockModuleNameCount===5
 &&m.sourceModulesDepPreviewOnly===true&&m.sourceModulesLoadPreviewOnly===true
 &&m.modulesLoadActuallyExecutedOnDevice===false,'M6 source module counts');
check(sourceSha.inventory===m.sourceReportSha256.inventory&&sourceSha.init===m.sourceReportSha256.init
 &&sourceSha.triggers===m.sourceReportSha256.triggers&&sourceSha.audio===m.sourceReportSha256.audio,
 'M6 report SHA chain');
check(imageSha===m.trialKernelImageSha256&&imageSha===init.trialKernelImageSha256
 &&imageSha===extras.trialKernelImageSha256&&imageSha===nonstock.kernelImageSha256
 &&read(kernel+'build-info.txt').toString('utf8').includes('image_sha256='+imageSha)
 &&mapSha===extras.trialSystemMapSha256&&mapSha===nonstock.trialSystemMapSha256,
 'trial v2 kernel Image and System.map provenance');
check(inv.moduleCount===44&&m.modules.length===44&&m.commands.length===28
 &&init.rows.length===28&&t.cases.length===28&&extras.sourceRows.length===3
 &&nonstock.rows.length===5&&nonstock.classifiedNames===5&&nonstock.directKernelRuntimeCompatibleNames===0,
 'prior source row counts');
const files=new Map();
for(const [file,h] of Object.entries(m.originalInitFileSha256)){
 const data=read('logs/vintf/unpacked/munch-vendor/'+file);
 check(sha(data)===h&&t.originalFileHashes[file]===h,'original init sha '+file);
 files.set(file,data.toString('utf8').split(/\r?\n/));
}
const early=new Set(m.earlyInitAudio.modules),closure=new Set(m.earlyInitAudio.dependencyClosure);
const three=new Set(extras.sourceRows.map(x=>x.stockModule));
const stock=new Map(m.modules.map(x=>[x.name,x]));
check(early.size===26&&closure.size===29&&three.size===3&&stock.size===44
 &&[...three].every(x=>closure.has(x)&&!early.has(x)),'original audio closure');
const sourceSymbol=name=>symbols.split(/\r?\n/).filter(x=>new RegExp('^[a-fA-F0-9]+ [Tt] '+name+'$').test(x));
const built=[
 {name:'exfat.ko',config:'CONFIG_EXFAT_FS',symbol:'exfat_fill_super'},
 {name:'rmnet_perf.ko',config:'CONFIG_RMNET_PERF',symbol:'rmnet_perf_init'},
 {name:'rmnet_shs.ko',config:'CONFIG_RMNET_SHS',symbol:'rmnet_shs_init'}
];
for(const k of built)check(cfg.includes(k.config+'=y')&&sourceSymbol(k.symbol).length===1,
 'missing exact trial built-in config and symbol '+k.name);
const category=name=>closure.has(name)?
 (early.has(name)?'PINNED_AUDIO_EARLY_SOURCE_ONLY':'PINNED_AUDIO_TRANSITIVE_SOURCE_ONLY'):
 built.some(x=>x.name===name)?'TRIAL_BUILTIN_CONFIG_AND_SYMBOL_SOURCE_ONLY':
 'EXACT_BUILTIN_EQUIVALENCE_NOT_PROVEN';
const modules=m.modules.map(v=>{
 const orig=inv.modules.find(x=>x.name===v.name);
 check(orig&&orig.sha256===v.stockSha256&&!v.trial4_19_325VermagicCompatible
 &&!v.driverAbiOrRuntimeEquivalentProven,'original KO sha/ABI '+v.name);
 if(early.has(v.name))check(v.audioSourceCandidate&&v.audioSourceCandidate.status,
 'missing early audio source '+v.name);
 if(three.has(v.name))check(extras.sourceRows.find(r=>r.stockModule===v.name)?.sourceCodeAndLinkerSymbolPathsFound,
 'missing transitive audio Kbuild '+v.name);
 return {name:v.name,sha256:v.stockSha256,vermagic:v.vermagic,
  originalInitReferences:v.explicitInitCount,
  originalDirectDepCount:v.sourceDirectDependencyCount,
  sourceCategory:category(v.name),
  evidence:early.has(v.name)?v.audioSourceCandidate:
   three.has(v.name)?extras.sourceRows.find(r=>r.stockModule===v.name).candidateObjectPaths:
   built.find(x=>x.name===v.name)||null,
  originalKoAbiCompatible:false,trialRuntimeEquivalent:false};
});
const bound=modules.filter(x=>x.sourceCategory!=='EXACT_BUILTIN_EQUIVALENCE_NOT_PROVEN').length;
check(bound===32&&modules.length-bound===12,'29 audio plus 3 other source candidates expected');
const other=new Map(nonstock.rows.map(x=>[x.requestedModule,x]));
check(other.size===5&&m.uniqueNonStockExplicitModuleNames.every(x=>other.has(x)),
 'five nonvendor name mapping');
const seen=new Set(),rootCounts={};
const rows=m.commands.map(c=>{
 const id=c.file+':'+c.line;
 check(!seen.has(id),'repeated original action');seen.add(id);
 const tr=t.cases.find(x=>x.file===c.file&&x.commandLine===c.line);
 const old=init.rows.find(x=>x.file===c.file&&x.line===c.line);
 check(tr&&old&&old.command===c.command&&tr.command===c.command
  &&tr.phase===c.phase&&tr.trigger===c.trigger
  &&files.get(c.file)[c.line-1].trim()===c.command.trim()
  &&files.get(c.file)[c.triggerLine-1].trim()===c.trigger.trim()
  &&c.parsedModuleNames.length===old.modules.length
  &&c.parsedModuleNames.every((x,i)=>old.modules[i]===x),
  'original RC command/trigger mismatch '+id);
 const txt=c.command;
 const root=txt.includes('/vendor/lib/modules/5.4-gki')?'/vendor/lib/modules/5.4-gki':
  txt.includes('/system/lib/modules/pronto/')?'/system/lib/modules/pronto':
  txt.includes('/vendor/lib/modules')?'/vendor/lib/modules':'UNKNOWN';
 check(root!=='UNKNOWN','module load path unknown '+id);
 rootCounts[root]=(rootCounts[root]||0)+1;
 const mode=txt.startsWith('exec_background ')?'EXEC_BACKGROUND':
  txt.startsWith('exec ')?'EXEC_SYNC':txt.startsWith('insmod ')?'INIT_INSMOD':'UNEXPECTED';
 check(mode!=='UNEXPECTED','unexpected RC command syntax '+id);
 const references=c.parsedModuleNames.map(n=>{
  const file=n+'.ko',v=stock.get(file),s=other.get(file);
  check(v||s,'unknown init reference '+file);
  return {requested:n,originalVendorKo:!!v,sourceClass:v?category(file):s.status,provenRuntimeEquivalent:false};
 });
 const flags=[];
 if(c.phase==='EARLY_INIT')flags.push('26_AUDIO_REQUESTS_29_DEPENDENCY_CLOSURE');
 if(root==='/vendor/lib/modules/5.4-gki')flags.push('5_4_GKI_SEARCH_ROOT_NOT_VERIFIED');
 if(references.some(x=>x.originalVendorKo))flags.push('OLD_4_19_157_KO_NOT_LOADABLE_IN_TRIAL');
 if(references.some(x=>!x.originalVendorKo))flags.push('NOT_IN_44_VENDOR_KO_SOURCE_INVENTORY');
 const perfParam=/rmnet_perf_(ingress_deag|opt_mode)=/.test(txt),prontoParam=txt.includes('con_mode=5');
 if(perfParam)flags.push('BUILTIN_RMNET_PERF_INSERTION_PARAM_NOT_EQUIVALENT');
 if(prontoParam)flags.push('PRONTO_SYSTEM_FACTORY_MODULE_UNKNOWN');
 if(c.action==='remove')flags.push('MODULE_REMOVE_LIFECYCLE_REQUIRES_REVIEW');
 if(c.action==='remove'&&references.some(x=>['rmnet_perf','rmnet_shs'].includes(x.requested)))
  flags.push('BUILTIN_RMNET_CANNOT_BE_REMOVED_BY_MODPROBE');
 if(references.some(x=>x.requested.startsWith('qca_cld3')))
  flags.push('WLAN_VARIANT_KO_VS_GENERIC_BUILTIN_UNVERIFIED');
 if(references.some(x=>['fpc1540','gf_spi'].includes(x.requested)))
  flags.push('FINGERPRINT_DRIVER_AND_VENDOR_HAL_UNVERIFIED');
 if(references.some(x=>x.requested==='rmnet_offload'))flags.push('OFFLOAD_EXACT_DRIVER_UNRESOLVED');
 return {id,file:c.file,line:c.line,phase:c.phase,trigger:c.trigger,
  method:c.method,action:c.action,execMode:mode,sourceModuleRoot:root,
  modules:references,originalCommand:c.command,
  hasModprobeInsertionParameter:perfParam||prontoParam,
  hasRmnetPerfInsertionParameter:perfParam,
  hasProntoFactoryParameter:prontoParam,
  legacy54GkiPath:root==='/vendor/lib/modules/5.4-gki',
  migrationHazards:flags,sourceVerified:true,deviceRuntimeVerified:false,
  safeToRemoveOrEdit:false};
});
const phases=Object.fromEntries(['EARLY_INIT','BOOT','POST_FS','PROPERTY_CONDITIONAL']
 .map(x=>[x,rows.filter(r=>r.phase===x).length]));
const removed=rows.filter(x=>x.action==='remove');
const rmnetRemove=removed.filter(x=>x.modules.some(v=>['rmnet_perf','rmnet_shs'].includes(v.requested)));
const params=rows.filter(x=>x.hasModprobeInsertionParameter);
const stats={stockKoCount:modules.length,legacyKoAbiCompatible:0,
 sourceClassifiedStockKo:44,sourceCandidate29AudioPlus3Builtin:bound,
 stockKoExactSourceUnresolved:12,sourceClassifiedInitActions:28,
 moduleInitReferences:rows.reduce((s,r)=>s+r.modules.length,0),
 explicitlyReferencedStockKoNames:modules.filter(x=>x.originalInitReferences>0).length,
 phases,insmod:rows.filter(x=>x.method==='insmod').length,
 modprobe:rows.filter(x=>x.method==='modprobe').length,remove:removed.length,
 builtinRmnetRemove:rmnetRemove.length,rmnetPerfParamLoads:params.filter(x=>x.hasRmnetPerfInsertionParameter).length,
 prontoFactoryParamLoads:params.filter(x=>x.hasProntoFactoryParameter).length,
 legacy54GkiRootRequests:rows.filter(x=>x.legacy54GkiPath).length,
 sourceRootCounts:rootCounts,nonVendorKoInitNames:other.size,runtimeReadyActions:0};
check(stats.moduleInitReferences===54&&stats.explicitlyReferencedStockKoNames===34
 &&JSON.stringify(phases)===JSON.stringify({EARLY_INIT:1,BOOT:6,POST_FS:4,PROPERTY_CONDITIONAL:17})
 &&stats.insmod===5&&stats.modprobe===23&&stats.remove===6
 &&stats.builtinRmnetRemove===4&&stats.rmnetPerfParamLoads===4&&stats.prontoFactoryParamLoads===1
 &&rows.length===28&&rows.every(r=>r.sourceVerified&&!r.safeToRemoveOrEdit),
 '28 action exact semantics counts');
const result={status:'M9_44_STOCK_KO_AND_28_VENDOR_INIT_SOURCE_DECISION_MATRIX_NOT_RUNTIME_READY',
 sourceReportSha256:sourceSha,originalInitFileSha256:m.originalInitFileSha256,
 trialImageSha256:imageSha,trialSystemMapSha256:mapSha,
 definitionOf100Percent:'Exactly 44 source inventory names and 28 stock init action rows have deterministic decisions; no runtime migration or boot proof',
 boundedSourceTriagePercent:100,hardwareRuntimeValidatedPercent:0,
 summary:stats,modules,initActions:rows,
 sourceOnly:true,original44KoDirectlyAbiCompatible:false,
 originalInitSemanticsMigratedAndTested:false,
 legacyGkiPathExistenceVerified:false,systemProntoPathExistenceVerified:false,
 noChangesToInit:true,noKernelOrImagesModified:true,phoneAccess:false,
 noFlashApproval:true,notFlashable:true,
 releaseDecision:'NO_GO_44_LEGACY_KO_ABI_AND_28_ORIGINAL_INIT_SEMANTICS_UNVERIFIED'};
const out='logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json';
const summary='logs/compat-lab/kernel/m9-module-init-migration-decision-v1.md';
const md=['# M9 — 44 stock KO / 28 original init command source migration matrix','',
'44/44 source-classified (29 audio source candidates, 3 non-audio builtin source candidates, 12 no exact source match in pinned audit). 28/28 original RC commands analyzed, all remain NOT APPROVED FOR AUTOMATIC REWRITE. All 44 original KO 4.19.157 incompatible with trial kernel 4.19.325. No phone test.', '',
'| Phase | Commands |','|---|---:|',...Object.entries(phases).map(([k,v])=>'| '+k+' | '+v+' |'),'',
'28 actions contain 54 module references: 5 insmod, 23 modprobe, 6 remove; 4 builtin RMNET PERF/SHS removal requests and 4 perf insertion-parameter loads, plus 1 pronto factory-mode parameter request. 5.4-gki legacy search root requests: '+stats.legacy54GkiRootRequests+'.',
'',
'| Original RC source | Phase | Requested modules | Search path | Source migration blockers |',
'|---|---|---|---|---|',
...rows.map(x=>'| '+x.id+' | '+x.phase+' | '+x.modules.map(y=>y.requested).join(', ')+' | '+x.sourceModuleRoot+' | '+x.migrationHazards.join('; ')+' |'),
'','## Safety decision','',
'Confirmed source config and linked symbols for built-in drivers are NOT equivalent to original insmod/modprobe return semantics, init unload/reload or insertion parameters. Original 26 audio actions expand to 29 dependencies; no proof of audio DSP/codec/HAL runtime. Generic WLAN built-in config is NOT proof two QCA KO variant paths work. /system pronto factory KO and old 5.4-gki paths remain unknown, not proved absent. Never delete RC commands or transplant original KOs.',
'',
'Bounded 100% source inventory triage is not ROM completion or runtime compatibility. RELEASE NO GO. No firmware image, kernel, stock init, module or device modifications.'];
const buffers=[Buffer.from(JSON.stringify(result,null,2)+'\n'),Buffer.from(md.join('\n')+'\n')];
if(process.argv.includes('--verify')){
 check(read(out).equals(buffers[0]),'JSON changed from source');
 check(read(summary).equals(buffers[1]),'MD changed from source');
}else{
 check(!fs.existsSync(at(out))&&!fs.existsSync(at(summary)),'do not overwrite prior M9');
 fs.writeFileSync(at(out),buffers[0]);fs.writeFileSync(at(summary),buffers[1]);
}
console.log(JSON.stringify({status:result.status,stock44:modules.length,sourceCandidates:bound,
 exactUnresolved:12,init28:rows.length,refs:54,legacyGki:stats.legacy54GkiRootRequests,
 builtinRmnetUnload:4,perfParam:4,hardwareValidated:0,
 release:result.releaseDecision,report:out}));
