#!/usr/bin/env node
'use strict';
// M7 static source-to-binary charger audit; NEVER change charging controls.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),abs=p=>path.join(root,p),read=p=>fs.readFileSync(abs(p)),json=p=>JSON.parse(read(p).toString('utf8'));
const need=(c,m)=>{if(!c)throw Error('M7 charger driver/DTBO audit: '+m)};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const gitBlob=b=>crypto.createHash('sha1').update('blob '+b.length).update(Buffer.from([0])).update(b).digest('hex');
const u32=(b,o)=>{need(Number.isInteger(o)&&o>=0&&o+4<=b.length,'u32 OOB');return b.readUInt32BE(o)};
const slice=(b,o,n)=>{need(Number.isInteger(o)&&Number.isInteger(n)&&o>=0&&n>=0&&o+n<=b.length,'FDT OOB');return b.subarray(o,o+n)};
function tree(b){
 need(u32(b,0)===0xd00dfeed&&u32(b,4)===b.length,'FDT header/length');
 const so=u32(b,8),po=u32(b,12),ps=u32(b,32),ss=u32(b,36),pool=slice(b,po,ps);
 const str=(buf,off)=>{need(off>=0&&off<buf.length,'str bounds');const end=buf.indexOf(0,off);need(end>=off,'no null');return buf.toString('utf8',off,end)};
 let at=so,closed=false,stack=[];const m=new Map();
 while(at<so+ss){
  const tok=u32(b,at);at+=4;
  if(tok===1){const name=str(b,at);at=(at+Buffer.byteLength(name)+4)&~3;stack.push(name);m.set('/'+stack.filter(Boolean).join('/'),new Map())}
  else if(tok===2){need(stack.length>0,'stack underflow');stack.pop()}
  else if(tok===3){const size=u32(b,at),off=u32(b,at+4);at+=8;const prop=str(pool,off),node=m.get('/'+stack.filter(Boolean).join('/'));need(!!node&&!node.has(prop),'prop invalid');node.set(prop,slice(b,at,size));at=(at+size+3)&~3}
  else if(tok===4)continue;
  else if(tok===9){need(stack.length===0,'node stack not closed');closed=true;break}
  else throw Error('FDT token '+tok);
 }
 need(closed,'missing FDT end');return m;
}
const board=json('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json');
const m6=json('logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json');
need(board.uniquelyNamedMunchIndex===16&&board.uniquelyRootBoardId50Index===16
 &&board.suffixedRangePropertyCount===12&&board.unsuffixedStandardRangePropertyCount===4
 &&board.originalMunchDtbSha256===m6.stockEntries[16].sha256,'board identity source report changed');
const stock=read(m6.source.path),trial=read(m6.trial.path);
need(sha(stock)===board.inputOriginalSha256&&sha(trial)===board.inputTrialSha256,'stock/trial images changed');
const index=board.originalMunchEntry.dtTable,orig=tree(slice(stock,index.offset,index.fdtBytes)),newOverlay=tree(trial);
const profile=(nodes)=>[...nodes].filter(([k])=>k.endsWith('/qcom,battery-data/qcom,psyche'));
const op=profile(orig),np=profile(newOverlay);
need(op.length===1,'not exactly one stock munch psyche profile');
const originalNode=op[0][1],trialNode=np.length===1?np[0][1]:null;
const trackedKeys=['qcom,batt-id-kohm','qcom,battery-type','qcom,max-voltage-uv',
 'qcom,fastchg-current-ma','qcom,jeita-fcc-ranges','qcom,jeita-fv-ranges',
 'qcom,step-chg-ranges','qcom,cold-step-chg-ranges'];
const tracked=trackedKeys.map(name=>{
 const original=originalNode.get(name),trialProp=trialNode?.get(name);
 return {name,stockPresent:!!original,trialPresent:!!trialProp,
  stockBytes:original?.length??null,trialBytes:trialProp?.length??null,
  stockSha256:original?sha(original):null,trialSha256:trialProp?sha(trialProp):null,
  byteIdentical:!!original&&!!trialProp&&original.equals(trialProp)};
});
const ranges=tracked.filter(x=>nameIsRange(x.name));
function nameIsRange(n){return /^qcom,(jeita-(fcc|fv)|step-chg|cold-step-chg)-ranges$/.test(n)}
need(ranges.length===4&&ranges.every(x=>x.stockPresent),'4 true stock standard ranges must exist');
const suffixes=[...originalNode.keys()].filter(x=>/^qcom,(jeita-(fcc|fv)|step-chg|cold-step-chg)-ranges-(600|800|1000)$/.test(x)).sort();
need(suffixes.length===12,'12 original suffix source-only ranges');
const suffixTrialPresent=suffixes.filter(x=>trialNode?.has(x)).length;
const stockFlaggedBqPaths=[...new Set(m6.stockEntries[16].records.filter(
 r=>r.name.startsWith('ti,bq2597x,')).map(r=>r.node))].sort();
need(stockFlaggedBqPaths.length===2,'expected exactly 2 BQ flag-bearing source paths');
const origBQ=stockFlaggedBqPaths.map(node=>[node,orig.get(node)]);
const trialBQ=[...newOverlay].filter(([k])=>/^\/fragment@\d+\/__overlay__\/bq25970-(master|slave)@66$/.test(k));
need(origBQ.length===2&&origBQ.every(([,props])=>!!props),'missing either source BQ flagged node');
const safetyFlagKeys=['ti,bq2597x,bus-ocp-disable','ti,bq2597x,bus-ovp-alarm-disable','ti,bq2597x,bus-ocp-alarm-disable'];
const boolFlags={original:origBQ.map(([node,props])=>({node,props:safetyFlagKeys.map(name=>({name,present:props.has(name),bytes:props.get(name)?.length??null}))})),
 trial:trialBQ.map(([node,props])=>({node,props:safetyFlagKeys.map(name=>({name,present:props.has(name),bytes:props.get(name)?.length??null}))}))};
need(boolFlags.original.every(n=>n.props.every(x=>x.present&&x.bytes===0)),'original BQ flag semantics changed');
const sources=json('research/kernel-m7-munch-charger-pinned-v1.json');
const batt=json('research/kernel-m7-munch-battery-profile-source-v1.json');
const commit='6b34d24765327d746074c8e53b5ad0d24a51acc7';
need(sources.commit===commit&&batt.commit===commit&&sources.files.length===6
 &&sources.notFlashable===true&&batt.notFlashable===true,'pinned kernel charger revision mismatch');
const srcMap=new Map();
for(const f of sources.files){
 const raw=Buffer.from(f.content,'utf8');
 need(gitBlob(raw)===f.gitBlobSha1,'Git full blob identity '+f.path);
 srcMap.set(f.path,f.content);
}
need(gitBlob(Buffer.from(batt.content,'utf8'))===batt.gitBlobSha1,'munch profile .dtsi blob');
const source=k=>{need(srcMap.has(k),'missing source '+k);return srcMap.get(k)};
const step=source('drivers/power/supply/qcom/step-chg-jeita-munch.c');
const bq=source('drivers/power/supply/ti/bq2597x_charger_munch.c');
const qcomMake=source('drivers/power/supply/qcom/Makefile');
const tiMake=source('drivers/power/supply/ti/Makefile');
const deviceDtsi=source('arch/arm64/boot/dts/vendor/qcom/munch-sm8250.dtsi');
need(deviceDtsi.includes('#include "jeita-step-cfg-munch.dtsi"')
 &&batt.content.includes('qcom,psyche {')
 &&batt.content.includes('qcom,batt-id-kohm = <100>')
 &&batt.content.includes('qcom,battery-type = "L10A_profile"'),
 'munch actual battery profile declaration differs');
function dtsiU32Cells(name){
 const at=batt.content.indexOf(name+' = <');
 need(at>=0,'pinned Munch battery DTS lacks direct property '+name);
 const start=batt.content.indexOf('<',at)+1,end=batt.content.indexOf('>',start);
 need(start>at&&end>start,'invalid source DTS numeric range '+name);
 const tokens=batt.content.slice(start,end).trim().split(/\s+/);
 const buffer=Buffer.alloc(tokens.length*4);
 for(let i=0;i<tokens.length;i++){
  const s=tokens[i].replace(/[()]/g,''),v=Number(s);
  need(Number.isSafeInteger(v)&&v>=-2147483648&&v<=0xffffffff,
   'unsupported source DTS integer '+name);
  buffer.writeUInt32BE(v>>>0,i*4);
 }
 return buffer;
}
const directlyDeclared=[...ranges.map(x=>x.name),'qcom,max-voltage-uv'];
const dtsiSourceVersusFdt=directlyDeclared.map(name=>{
 const fromSource=dtsiU32Cells(name),target=trialNode?.get(name)||null;
 return {name,sourceBytes:fromSource.length,trialBytes:target?.length??null,
  trialByteMatchesPinnedBatteryDtsi:!!target&&fromSource.equals(target)};
});
const sourceMatchedTrialCount=dtsiSourceVersusFdt.filter(x=>x.trialByteMatchesPinnedBatteryDtsi).length;
const profile32bitDrift=directlyDeclared.map(name=>{
 const a=originalNode.get(name),b=trialNode?.get(name);
 need(a&&a.length%4===0,'original standard battery property not u32 array '+name);
 const n=Math.min(a.length,b?.length||0)/4;
 const changedCells=[];
 for(let i=0;i<n;i++)if(a.readUInt32BE(i*4)!==b.readUInt32BE(i*4))changedCells.push(i);
 return {name,originalCellCount:a.length/4,trialCellCount:b?b.length/4:null,
  changedCellsCount:changedCells.length,
  changedCellIndices:changedCells,
  byteIdentical:!!b&&a.equals(b)};
});
need(step.includes('POWER_SUPPLY_PROP_RESISTANCE_ID')
 &&step.includes('of_batterydata_get_best_profile(batt_node,')
 &&step.includes('batt_id_ohms / 1000, NULL)'),'munch battery ID profile selector differs');
const driverReaders=ranges.map(x=>{
 const q='"'+x.name+'"';
 need(step.includes(q),'munch step/JEITA direct reader missing '+x.name);
 return {property:x.name,directReaderFound:true,selectedFromMatchedBatteryProfile:true};
});
const sourceReadsSuffixes=suffixes.filter(x=>step.includes('"'+x+'"'));
need(sourceReadsSuffixes.length===0,'munch step driver now directly uses suffix tables');
for(const flag of safetyFlagKeys)need(bq.includes('"'+flag+'"'),'BQ parser no longer reads safety flag '+flag);
need(deviceDtsi.includes('/*ti,bq2597x,bus-ovp-alarm-disable;')
 &&deviceDtsi.includes('ti,bq2597x,bus-ocp-disable;'),'Munch DTS safety flag comment status changed');
const cfg=read('work/compat-lab/kernel-build-v2/config').toString('utf8');
const image=read('work/compat-lab/kernel-build-v2/Image');
const build=read('work/compat-lab/kernel-build-v2/build-info.txt').toString('utf8');
const sym=read('work/compat-lab/kernel-build-v2/System.map').toString('utf8');
const flags=['CONFIG_QPNP_SMB5_MUNCH','CONFIG_BQ2597X_CHARGE_PUMP_STANDALONE_MUNCH'];
need(build.includes(commit)&&build.includes('image_sha256='+sha(image)),'trial Image provenance changed');
for(const c of flags)need(cfg.includes(c+'=y'),'exact munch charger config not built-in: '+c);
need(qcomMake.includes('obj-$(CONFIG_QPNP_SMB5_MUNCH)')&&qcomMake.includes('step-chg-jeita-munch.o')
 &&tiMake.includes('obj-$(CONFIG_BQ2597X_CHARGE_PUMP_STANDALONE_MUNCH)')&&tiMake.includes('bq2597x_charger_munch.o'),
 'Kbuild does not select munch-specific C sources');
const expectedSymbols=['smb5_probe','bq2597x_charger_probe','read_range_data_from_node'];
const linked=expectedSymbols.map(n=>{
 const rows=sym.split(/\r?\n/).filter(x=>new RegExp('^[0-9a-fA-F]+ [a-zA-Z] '+n+'$').test(x));
 return {symbol:n,present:rows.length>0,matchingRows:rows.length};
});
need(linked.every(x=>x.present),'missing pinned kernel linked munch driver symbols');
const profileByteEqualCount=tracked.filter(x=>x.byteIdentical).length;
const report={
 status:'M7_MUNCH_CHARGER_SOURCE_SELECTED_AND_STOCK_TRIAL_PROFILE_BYTES_AUDITED_NO_RUNTIME_GO',
 sourceBoardIdentityUniqueMunchBoard50:true,originalMunchEntryIndex:16,
 pinnedKernelCommit:commit,pinnedSourceGitBlobCount:sources.files.length+1,
 trialKernelImageSha256:sha(image),trialSystemMapSha256:sha(Buffer.from(sym)),
 trialDtsiMunchIncludesPsycheProfile:true,profileSelectionMethod:'POWER_SUPPLY_PROP_RESISTANCE_ID in ohms / 1000 -> of_batterydata_get_best_profile',
 physicalBatteryIdMeasured:false,activeBatteryProfileVerified:false,
 originalPsycheProfilePath:op[0][0],trialPsycheProfilePath:np.length===1?np[0][0]:null,
 trialProfileCount:np.length,
 trackedProfileProperties:tracked,identicalTrackedCount:profileByteEqualCount,
 directlyDeclaredPinnedMunchBatteryDtsiPropertyCount:directlyDeclared.length,
 pinnedSourceMatchedTrialProfilePropertyCount:sourceMatchedTrialCount,
 pinnedDtsiSourceVersusTrialFdt:dtsiSourceVersusFdt,
 standardBatteryTableAndMaxVoltage32bitDrift:profile32bitDrift,
 directStandardChargingTableReaders:driverReaders,
 fourStandardChargingTableByteMatches:ranges.filter(x=>x.byteIdentical).length,
 stockSuffixedProfilePropertyNames:suffixes,stockSuffixedPropertyCount:12,
 suffixNamesPresentInTrialProfile:suffixTrialPresent,
 exactSuffixNamedReadersInExaminedMunchStepJeitaDriver:sourceReadsSuffixes,
 examinedMunchDriverOnlyNotAllPossibleReaderPaths:true,
 bqBooleanSafetyFlagNames:safetyFlagKeys,bqBooleanFlagPresence:boolFlags,
 allStockBQ2597xMasterSlaveNodeCount:[...orig].filter(([k])=>/\/bq25970-(master|slave)@66$/.test(k)).length,
 bqDriverReadsAllThreeFlagNames:true,
 mismatchedSafetyBooleanRuntimeEffectUnverified:true,
 kernelMunchChargerConfigY:flags,trialLinkedKernelChargerSymbols:linked,
 originalAndTrialProfileEquivalentAtRuntime:false,
 original44LegacyModulesCompatible:false,
 batteryChargeSafetyRuntimeValidated:false,
 noBatteryValuePorted:true,noChargerFlagsChanged:true,noFirmwareModified:true,
 phoneTouched:false,notFlashable:true,
 releaseDecision:'NO_GO_CHARGER_DRIVER_SOURCE_PROVEN_PROFILE_RUNTIME_AND_SAFETY_NOT_PROVEN'
};
const target='logs/compat-lab/m7-munch-charger-profile-source-compat-v2.json';
if(process.argv.includes('--verify')){
 need(read(target).equals(Buffer.from(JSON.stringify(report,null,2)+'\n')),'stored source report differed from rederived values');
}else{
 need(!fs.existsSync(abs(target)),'refuse previous report overwrite');
 fs.writeFileSync(abs(target),JSON.stringify(report,null,2)+'\n');
}
console.log(JSON.stringify({status:report.status,profileFoundInTrial:np.length,
 stockTrialProfileIdentityMatches:profileByteEqualCount,
 trialTablesMatchingPinnedMunchSource:sourceMatchedTrialCount,
 standardChargingTableMatches:report.fourStandardChargingTableByteMatches,
 stockSuffix12:12,trialSuffixPresent:suffixTrialPresent,
 matchedExactChargerKernelSymbols:linked.map(x=>x.symbol),safetyFlags:boolFlags,
 activeBatteryVerified:false,notFlashable:true,report:target}));
