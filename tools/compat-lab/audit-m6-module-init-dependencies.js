#!/usr/bin/env node
'use strict';
/*
 * M6 source-only dependency and trigger audit; NO vendor/init/kernel edits.
 * modules.dep and modules.load are reconstructed ONLY from pinned historical
 * source-image audit, not asserted to have been executed by Android init.
 */
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=p=>path.join(root,p);
const fail=(ok,msg)=>{if(!ok)throw Error('M6 module dependency audit: '+msg)};
const read=p=>fs.readFileSync(at(p));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const get=p=>JSON.parse(read(p).toString('utf8'));
const input={
 inventory:'logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json',
 init:'logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json',
 triggers:'logs/compat-lab/kernel/init-module-trigger-context-v1.json',
 audio:'logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json',
 kernel:'work/compat-lab/kernel-build-v2/Image',
 buildInfo:'work/compat-lab/kernel-build-v2/build-info.txt',
 config:'work/compat-lab/kernel-build-v2/config'
};
const i=get(input.inventory),init=get(input.init),t=get(input.triggers),audio=get(input.audio);
fail(i.status==='READ_ONLY_VENDOR_KERNEL_MODULE_BOOT_PREFLIGHT_BLOCKED'
 &&i.moduleCount===44&&i.initCommands.length===28&&!i.allModulesVermagicTrialCompatible,'previous original vendor inventory');
fail(init.status==='READ_ONLY_INIT_MODULE_COMPATIBILITY_BLOCKED'
 &&init.sourceVendorModuleCount===44&&init.stats.initCommands===28
 &&init.stats.moduleReferences===54&&init.stats.rmnetPerfShsReferences===12
 &&init.stats.rmnetBuiltinUnloadRequests===4&&init.stats.rmnetBuiltinParamLoadRequests===4
 &&init.notFlashable&&!init.phoneModified,'previous init/kernel comparison');
fail(t.status==='READ_ONLY_VENDOR_INIT_TRIGGER_RECONCILIATION'
 &&t.initCommandCount===28&&t.cases.length===28
 &&JSON.stringify(t.triggerPhaseCounts)===JSON.stringify({POST_FS:4,PROPERTY_CONDITIONAL:17,EARLY_INIT:1,BOOT:6})
 &&!t.sourceOrPhoneModified&&t.notFlashable,'trigger phase evidence');
fail(audio.originalAudioModuleCount===26&&audio.rows.length===26
 &&audio.candidateObjectOrSymbolMissing.length===0
 &&audio.stockModuleAbiStillIncompatible===true
 &&audio.sourceCodeRuntimeEquivalent===false&&audio.notFlashable===true,'prior audio source candidate evidence');
const imageHash=sha(read(input.kernel));
fail(imageHash===init.trialKernelImageSha256&&imageHash===audio.trialImageSha256
 &&read(input.buildInfo).toString('utf8').includes('image_sha256='+imageHash),
 'trial kernel v2 SHA/provenance');
const configText=read(input.config).toString('utf8');
fail(/^CONFIG_RMNET_PERF=y$/m.test(configText)
 &&/^CONFIG_RMNET_SHS=y$/m.test(configText),'trial RMNET built-in config');
const filenames=Object.keys(t.originalFileHashes).sort();
fail(filenames.length===7,'original init source file count');
const sourceHashes={};
const sourceLines=new Map();
for(const rel of filenames){
 const file='logs/vintf/unpacked/munch-vendor/'+rel;
 const buf=read(file),h=sha(buf);
 fail(h===t.originalFileHashes[rel],'original source init hash mismatched: '+rel);
 sourceHashes[rel]=h;
 sourceLines.set(rel,buf.toString('utf8').split(/\r?\n/));
}
const byKey=(file,line)=>file+':'+line;
const triggerMap=new Map();
for(const c of t.cases){
 const k=byKey(c.file,c.commandLine);
 fail(!triggerMap.has(k),'duplicate trigger key '+k);
 const lines=sourceLines.get(c.file);
 fail(!!lines&&lines[c.commandLine-1].trim()===c.command.trim(),'original init command text differs at '+k);
 fail(c.triggerLine>=1&&c.triggerLine<c.commandLine
 &&lines[c.triggerLine-1].trim()===c.trigger.trim(),'original trigger differs at '+k);
 triggerMap.set(k,c);
}
const initMap=new Map();
for(const row of init.rows){
 const k=byKey(row.file,row.line),c=triggerMap.get(k);
 fail(!initMap.has(k)&&!!c,'init command missing trigger evidence: '+k);
 fail(row.command===c.command
 &&row.modules.length===c.modules.length
 &&row.modules.every((x,j)=>x===c.modules[j]),'init module action differs '+k);
 initMap.set(k,row);
}
fail(initMap.size===28&&triggerMap.size===28,'all 28 trigger actions not matched');
const files=new Map(i.modules.map(m=>[m.name,m]));
fail(files.size===44&&i.modules.every(x=>x.vermagic.startsWith('4.19.157-perf')&&x.sha256.length===64),'stock module hash/vermagic data');
const lists=Object.fromEntries(i.moduleLists.map(x=>[x.name,x]));
fail(lists['modules.dep']?.lineCount===44&&lists['modules.load']?.lineCount===44
 &&lists['modules.dep'].preview.length===44&&lists['modules.load'].preview.length===44,
 'prior modules.dep/load source inventories not complete');
const load=lists['modules.load'].preview.map(x=>x.trim());
const loadIndex=new Map(load.map((x,j)=>[x,j]));
fail(load.length===44&&loadIndex.size===44&&load.every(x=>files.has(x)),'44 original modules.load names mismatch');
const dependencyMap=new Map();
for(const line of lists['modules.dep'].preview){
 const match=line.match(/^\/vendor\/lib\/modules\/([^:\s]+\.ko):(?:\s*(.*))?$/);
 fail(!!match,'malformed modules.dep entry: '+line);
 const name=match[1],depTokens=(match[2]||'').trim();
 const dependencies=depTokens?depTokens.split(/\s+/).map(tok=>{
  const found=tok.match(/^\/vendor\/lib\/modules\/([^/\s]+\.ko)$/);
  fail(!!found,'unexpected modules.dep dependency '+tok);
  return found[1];
 }):[];
 fail(files.has(name)&&!dependencyMap.has(name),'duplicate or unknown modules.dep source '+name);
 fail(new Set(dependencies).size===dependencies.length&&dependencies.every(x=>files.has(x)),'modules.dep missing or repeated dependencies '+name);
 dependencyMap.set(name,dependencies);
}
fail(dependencyMap.size===44,'44 modules.dep source graph is incomplete');
const cycles=[];
const visitState=new Map(),stack=[];
function dfs(n){
 if(visitState.get(n)===2)return;
 if(visitState.get(n)===1){cycles.push([...stack,n]);return}
 visitState.set(n,1);stack.push(n);
 for(const dep of dependencyMap.get(n)||[])dfs(dep);
 stack.pop();visitState.set(n,2);
}
for(const n of files.keys())dfs(n);
const misordered=[];
for(const [name,deps] of dependencyMap)
 for(const dep of deps)
  if(loadIndex.get(dep)>loadIndex.get(name))
   misordered.push({module:name,dependency:dep,moduleLoadPosition:loadIndex.get(name)+1,dependencyLoadPosition:loadIndex.get(dep)+1});
function dependencyClosure(start){
 const s=new Set(),queue=[...start];
 while(queue.length){
  const n=queue.pop();
  if(!files.has(n)||s.has(n))continue;
  s.add(n);queue.push(...(dependencyMap.get(n)||[]));
 }
 return [...s];
}
const early=t.cases.filter(x=>x.phase==='EARLY_INIT');
fail(early.length===1&&early[0].modules.length===26,'early-init original audio chain altered');
const earlyNames=early[0].modules.map(n=>n+'.ko');
fail(earlyNames.every(x=>files.has(x)),'audio early-init names not in original 44 KOs');
const audioByName=new Map(audio.rows.map(x=>[x.stockModule,x]));
fail(audioByName.size===26&&earlyNames.every(n=>audioByName.get(n)?.candidateExists),'audio source candidates missing');
const earlyDependencyClosure=dependencyClosure(earlyNames);
const earlyDependencyExtra=earlyDependencyClosure.filter(x=>!earlyNames.includes(x));
const phaseRank={EARLY_INIT:0,BOOT:1,POST_FS:2,PROPERTY_CONDITIONAL:3};
const commands=t.cases.map(c=>{
 const old=initMap.get(byKey(c.file,c.commandLine));
 const matched=old.assessments.map(x=>x.name+'.ko');
 const known=matched.filter(x=>files.has(x)),unmatched=matched.filter(x=>!files.has(x));
 const builtin=old.assessments.filter(x=>x.builtInByConfig).map(x=>x.name);
 const abiStockKoReferences=old.assessments.filter(x=>x.risk==='ORIGINAL_KO_ABI_MISMATCH').map(x=>x.name);
 // Existing parser does not record insmod trailing params; preserve raw source.
 const insmodTrailing=old.method==='insmod'?
  (c.command.match(/\binsmod\s+\S+\.ko(?:\s+(.+))?$/)?.[1]||''):'';
 const parameterTokens=[...old.parameters,...(insmodTrailing?insmodTrailing.trim().split(/\s+/):[])];
 const issues=[
  ...(abiStockKoReferences.length?['ORIGINAL_4_19_157_KO_ABI_UNUSABLE_WITH_TRIAL_4_19_325']:[]),
  ...(builtin.length&&old.action==='remove'?['BUILTIN_DRIVER_UNLOAD_IMPOSSIBLE']:[]),
  ...(builtin.length&&parameterTokens.length?['BUILTIN_MODULE_PARAMETERS_NOT_EQUIVALENT_TO_MODPROBE']:[]),
  ...(old.method==='insmod'&&parameterTokens.length?['INSMOD_TRAILING_PARAMETERS_REQUIRE_REVIEW']:[]),
  ...(unmatched.length?['NON_STOCK_VENDOR_MODULE_PATH_OR_UNKNOWN_DRIVER']:[]),
  ...(c.phase==='EARLY_INIT'?['EARLY_INIT_VENDOR_EXEC_DEPENDENCY']:[]),
  ...(c.phase==='PROPERTY_CONDITIONAL'?['PROPERTY_MAY_BE_TRUE_DURING_BOOT']:[])
 ];
 return {
  file:c.file,line:c.commandLine,sourceFileSha256:sourceHashes[c.file],
  phase:c.phase,trigger:c.trigger,triggerLine:c.triggerLine,
  command:c.command,action:old.action,method:old.method,
  parsedModuleNames:old.modules,
  originalStockKoNames:known,unknownVendorKoNames:unmatched,
  builtInByConfigNames:builtin,legacyAbiModuleNames:abiStockKoReferences,
  parameters:parameterTokens,issueFlags:issues,
  priority:c.phase==='EARLY_INIT'?'P0_EARLY_INIT':c.phase==='BOOT'?'P0_BOOT':
   c.phase==='POST_FS'?'P1_POST_FS':'P1_CONDITIONAL_COULD_BOOT',
  driverBehaviorVerified:false,
  bootFailureConfirmed:false,
  safeToDeleteOrRewriteInitCommand:false
 };
}).sort((a,b)=>(phaseRank[a.phase]-phaseRank[b.phase]||a.file.localeCompare(b.file)||a.line-b.line));
const moduleRows=[...files.values()].map(m=>{
 const moduleName=m.name.slice(0,-3);
 const refs=commands.filter(c=>c.parsedModuleNames.includes(moduleName));
 const priorities=refs.map(c=>phaseRank[c.phase]);
 const a=audioByName.get(m.name);
 return {
  name:m.name,stockSha256:m.sha256,vermagic:m.vermagic,internalModname:m.modname,
  stockDeclaredModinfoDepends:m.depends,
  listedInOriginalModulesLoad:loadIndex.has(m.name),moduleLoadPosition:(loadIndex.get(m.name)??-1)+1,
  sourceDepNames:dependencyMap.get(m.name),sourceDirectDependencyCount:dependencyMap.get(m.name).length,
  initLocations:refs.map(c=>c.file+':'+c.line),explicitInitCount:refs.length,
  firstExplicitInitPhase:priorities.length?Object.keys(phaseRank).find(p=>phaseRank[p]===Math.min(...priorities)):null,
  audioSourceCandidate:a?{status:a.auditStatus,candidateObject:a.candidateBuiltInObject}:null,
  trial4_19_325VermagicCompatible:false,
  driverAbiOrRuntimeEquivalentProven:false
 };
});
const uniqueUnknown=[...new Set(commands.flatMap(x=>x.unknownVendorKoNames))].sort();
const phaseCounts=Object.fromEntries(Object.keys(phaseRank).map(x=>[x,commands.filter(c=>c.phase===x).length]));
const summary={
 stockModuleCount:moduleRows.length,
 sourceModulesDepRows:dependencyMap.size,sourceModulesLoadRows:load.length,
 sourceDependencyEdges:[...dependencyMap.values()].reduce((n,x)=>n+x.length,0),
 sourceDependencyCycles:cycles.length,loadBeforeDependenciesCount:misordered.length,
 initCommandCount:commands.length,initModuleReferences:commands.reduce((n,x)=>n+x.parsedModuleNames.length,0),
 phases:phaseCounts,
 earlyInitAudioModules:earlyNames.length,earlyInitDependencyClosureCount:earlyDependencyClosure.length,
 earlyInitExtraDependencies:earlyDependencyExtra.length,
 stockOriginalVermagicIncompatibleCount:moduleRows.filter(x=>!x.trial4_19_325VermagicCompatible).length,
 builtInCandidateAudioModules:moduleRows.filter(x=>x.audioSourceCandidate).length,
 rmnetBuiltInUnloadCommands:commands.filter(x=>x.issueFlags.includes('BUILTIN_DRIVER_UNLOAD_IMPOSSIBLE')).length,
 rmnetBuiltInParameterCommands:commands.filter(x=>x.issueFlags.includes('BUILTIN_MODULE_PARAMETERS_NOT_EQUIVALENT_TO_MODPROBE')).length,
 explicitInitReferencedStockKoCount:moduleRows.filter(x=>x.explicitInitCount>0).length,
 uniqueNonStockModuleNameCount:uniqueUnknown.length
};
fail(summary.initCommandCount===28&&summary.initModuleReferences===54
 &&summary.earlyInitAudioModules===26&&summary.stockOriginalVermagicIncompatibleCount===44
 &&summary.builtInCandidateAudioModules===26
 &&summary.rmnetBuiltInUnloadCommands===4&&summary.rmnetBuiltInParameterCommands===4,
 'module and RMNET source reconciliation counts changed');
const report={
 status:'M6_ORIGINAL_44_KO_DEPENDENCY_AND_28_INIT_TRIGGER_SOURCE_RECONCILED_BOOT_BLOCKED',
 sourceReportSha256:Object.fromEntries(Object.entries(input).filter(([k])=>!['kernel','buildInfo','config'].includes(k)).map(([k,v])=>[k,sha(read(v))])),
 trialKernelImageSha256:imageHash,
 originalInitFileSha256:sourceHashes,
 sourceModulesDepPreviewOnly:true,
 sourceModulesLoadPreviewOnly:true,
 modulesLoadActuallyExecutedOnDevice:false,
 modulesDepGraphCompatibleWithTrialKernel:false,
 modulesLoadOrderingDiagnosticNotLoaderExecution:true,
 summary,misorderedDependencies:misordered,dependencyCycles:cycles,
 earlyInitAudio:{modules:earlyNames,dependencyClosure:earlyDependencyClosure,extraDependencies:earlyDependencyExtra,sourceCandidateCount:26,runtimeReplacementVerified:false},
 uniqueNonStockExplicitModuleNames:uniqueUnknown,
 commands,modules:moduleRows,
 releaseDecision:'NO_GO_44_KO_ABI_AND_INIT_BUILTIN_SEMANTICS_UNVERIFIED',
 noInitOrKernelModified:true,phoneAccess:false,hardwareRuntimeValidated:false,notFlashable:true
};
const outJ='logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json';
const outM='logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.md';
fail(!fs.existsSync(at(outJ))&&!fs.existsSync(at(outM)),'refuse to overwrite previous M6 audit');
const md=[
 '# M6 vendor .ko dependency and init trigger matrix',
 '',
 '**SOURCE ONLY / HARDWARE NO GO / NOT FLASHABLE.** The vendor modules.dep/modules.load are historical source-audit previews, NOT verified device loader execution. Do not delete original init commands.',
 '',
 'Kernel trial: '+imageHash+' (4.19.325); 44 original KOs have 4.19.157 vermagic and cannot be treated as compatible.',
 '',
 ...Object.entries(summary).map(([key,v])=>'- **'+key+'**: '+(typeof v==='object'?JSON.stringify(v):v)),
 '',
 '## Early-init audio',
 'Original early-init command has 26 audio module names and all 26 have candidate source evidence. Original dependency closure: '+earlyDependencyClosure.length+' modules; additional closure-only names: '+(earlyDependencyExtra.join(', ')||'(none)')+'. **Source candidate and dependency closure do not prove a functioning audio stack or boot.**',
 '',
 '## Original modules.load ordering diagnostics',
 'Count of dependency edges where listed module precedes its dependency: '+misordered.length+'. This is a source list diagnostic, NOT a claim modules are loaded in this order or that boot fails.',
 '',
 '## Init actions (source-line SHA checked)',
 '| Phase | Location | Action | Modules | Issues |',
 '|---|---|---|---|---|',
 ...commands.map(c=>'| '+c.phase+' | '+c.file+':'+c.line+' | '+c.action+' | '+c.parsedModuleNames.join(', ')+' | '+(c.issueFlags.join(', ')||'SOURCE_UNVERIFIED')+' |'),
 '',
 '## Blockers and next steps',
 '- 44 original .ko must be replaced or accounted for with ABI-compatible builds and verified built-in behavior; do not reuse them against kernel 4.19.325.',
 '- Confirm exact charger driver, 600/800/1000 battery profile and kernel DT bindings before device testing.',
 '- Validate early-init audio chain, QCA WLAN, fingerprints and RMNET built-ins with actual module loading and init semantics in a reversible, separately approved hardware test.',
 '- Preserve OEM AVB/SELinux; never bypass release blockers by deleting service loads or making permissive builds.',
 '',
 'Evidence: '+outJ,
 'Source reports: '+Object.values(input).filter(x=>x.endsWith('.json')).join(', '),
 ''
].join('\n');
fs.writeFileSync(at(outJ),JSON.stringify(report,null,2)+'\n');
fs.writeFileSync(at(outM),md);
console.log(JSON.stringify({status:report.status,summary,unknownNames:uniqueUnknown,report:outJ,markdown:outM,notFlashable:true}));
