#!/usr/bin/env node
'use strict';
// M8 read-only deterministic JEITA/step profile tuple and driver clamp audit.
// Do not stage safety changes, power or flash device.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),abs=x=>path.join(root,x);
const read=x=>fs.readFileSync(abs(x)),json=x=>JSON.parse(read(x).toString('utf8'));
const need=(a,b)=>{if(!a)throw Error('M8 JEITA safety source audit fail-closed: '+b)};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const gitHash=b=>crypto.createHash('sha1').update('blob '+b.length).update(Buffer.from([0])).update(b).digest('hex');
const u32=(b,o)=>{need(Number.isInteger(o)&&o>=0&&o+4<=b.length,'u32 offset');return b.readUInt32BE(o)};
const sub=(b,o,len)=>{need(o>=0&&len>=0&&o+len<=b.length,'subarray bounds');return b.subarray(o,o+len)};
const string=(b,o)=>{need(o>=0&&o<b.length,'string bounds');const z=b.indexOf(0,o);need(z>=o,'unterminated string');return b.toString('utf8',o,z)};
function parseFdt(b) {
 need(u32(b,0)===0xd00dfeed&&u32(b,4)===b.length,'bad FDT');
 const st=u32(b,8),so=u32(b,12),sz=u32(b,32),slen=u32(b,36),strings=sub(b,so,sz);
 need(st+slen<=b.length,'FDT struct end');const stack=[],nodes=new Map();
 let at=st,done=false;
 while(at<st+slen){
  const tok=u32(b,at);at+=4;
  if(tok===1){const n=string(b,at);at=(at+Buffer.byteLength(n)+4)&~3;
   stack.push(n);const id='/'+stack.filter(Boolean).join('/');need(!nodes.has(id),'duplicate node');nodes.set(id,new Map())}
  else if(tok===2){need(stack.length>0,'node stack');stack.pop()}
  else if(tok===3){const len=u32(b,at),nameOff=u32(b,at+4);at+=8;
   const id='/'+stack.filter(Boolean).join('/'),name=string(strings,nameOff);
   need(nodes.has(id)&&!nodes.get(id).has(name),'duplicate/orphan property');
   nodes.get(id).set(name,sub(b,at,len));at=(at+len+3)&~3}
  else if(tok===4)continue;
  else if(tok===9){need(stack.length===0,'unclosed node');done=true;break}
  else throw Error('unknown FDT token '+tok);
 }
 need(done,'FDT no end');
 return nodes;
}
const board=json('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json');
const prev=json('logs/compat-lab/m7-munch-charger-profile-source-compat-v2.json');
const raw=json('logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json');
need(board.uniquelyNamedMunchIndex===16&&board.uniquelyRootBoardId50Index===16,
 'stock source board identity changed');
const stock=read(raw.source.path),trial=read(raw.trial.path);
need(sha(stock)===raw.source.sha256&&sha(trial)===raw.trial.sha256
 &&sha(stock)===board.inputOriginalSha256&&sha(trial)===board.inputTrialSha256,
 'original/trial DTBO integrity changed');
const originalEntry=board.originalMunchEntry.dtTable;
need(sha(sub(stock,originalEntry.offset,originalEntry.fdtBytes))===board.originalMunchDtbSha256,'entry16 checksum mismatch');
const ori=parseFdt(sub(stock,originalEntry.offset,originalEntry.fdtBytes)),tr=parseFdt(trial);
const pathEnds='/qcom,battery-data/qcom,psyche';
const pick=(nodes)=>{
 const found=[...nodes].filter(([name])=>name.endsWith(pathEnds));
 need(found.length===1,'expected one Munch psyche in original/trial overlay');
 return {path:found[0][0],properties:found[0][1],batteryParent:nodes.get(found[0][0].slice(0,-'/qcom,psyche'.length))};
};
const o=pick(ori),t=pick(tr);
need(o.batteryParent&&t.batteryParent,'battery parent missing');
const requireU32=(p,n)=>{const v=p.get(n);need(!!v&&v.length===4,'requires one u32 '+n);return u32(v,0)};
const oriMaxV=requireU32(o.properties,'qcom,max-voltage-uv');
const trialMaxV=requireU32(t.properties,'qcom,max-voltage-uv');
const oriMaxFcc=requireU32(o.properties,'qcom,fastchg-current-ma');
const trialMaxFcc=requireU32(t.properties,'qcom,fastchg-current-ma');
const oriId=requireU32(o.properties,'qcom,batt-id-kohm'),trialId=requireU32(t.properties,'qcom,batt-id-kohm');
const pctStock=requireU32(o.batteryParent,'qcom,batt-id-range-pct'),pctTrial=requireU32(t.batteryParent,'qcom,batt-id-range-pct');
const signed=n=>n|0;
function tuples(p,n){
 const b=p.get(n);need(!!b&&b.length>0&&b.length%12===0,'invalid three-u32 tuple array '+n);
 return Array.from({length:b.length/12},(_,i)=>({
  lowThreshold:signed(u32(b,i*12)),highThreshold:signed(u32(b,i*12+4)),value:u32(b,i*12+8)
 }));
}
const bundle=json('research/kernel-m8-jeita-reader-pinned-v1.json');
const oldSource=json('research/kernel-m7-munch-charger-pinned-v1.json');
const commit='6b34d24765327d746074c8e53b5ad0d24a51acc7';
need(bundle.commit===commit&&oldSource.commit===commit&&bundle.files.length===2,
 'pinned source revision changed');
for(const f of bundle.files)need(gitHash(Buffer.from(f.content,'utf8'))===f.gitBlobSha1,
 'Git source blob sha mismatch '+f.path);
const header=bundle.files.find(x=>x.path.endsWith('step-chg-jeita.h')).content;
const profileSelector=bundle.files.find(x=>x.path.endsWith('of_batterydata.c')).content;
const step=oldSource.files.find(x=>x.path.endsWith('step-chg-jeita-munch.c')).content;
need(header.includes('#define MAX_STEP_CHG_ENTRIES\t6')
 &&header.includes('#define MAX_COLD_STEP_CHG_ENTRIES\t2')
 &&header.includes('int low_threshold;')&&header.includes('int high_threshold;')
 &&header.includes('u32 value;'),'driver tuple size/signature or maximum changed');
need(step.includes('per_tuple_length = sizeof(struct range_data) / sizeof(u32);')
 &&step.includes('tuples > MAX_STEP_CHG_ENTRIES')
 &&step.includes('ranges[i - 1].high_threshold >')
 &&step.includes('ranges[i].low_threshold')
 &&step.includes('ranges[i].value > max_value'),'driver tuple clamp source contract changed');
need(profileSelector.includes('of_batterydata_get_best_profile(')
 &&profileSelector.includes('qcom,batt-id-range-pct')
 &&profileSelector.includes('delta <= limit')
 &&step.includes('of_batterydata_get_best_profile(batt_node,')
 &&step.includes('batt_id_ohms / 1000, NULL'),'battery ID matching code changed');
const list=[
 {name:'qcom,jeita-fcc-ranges',mode:'TEMPERATURE',max:600,maxVal:'FCC',limit:6},
 {name:'qcom,jeita-fv-ranges',mode:'TEMPERATURE',max:600,maxVal:'FV',limit:6},
 {name:'qcom,step-chg-ranges',mode:'OCV_OR_SOC',max:null,maxVal:'FCC',limit:6},
 {name:'qcom,cold-step-chg-ranges',mode:'OCV',max:null,maxVal:'FCC',limit:2}
];
const propsDiff=prev.standardBatteryTableAndMaxVoltage32bitDrift;
function evalDriver(data,maxThreshold,maxValue,limit){
 const issues=[];
 if(data.length>limit)issues.push('TUPLES_EXCEED_DRIVER_MAX');
 const projected=[];
 for(let i=0;i<data.length;i++){
  const q=data[i];
  if(q.lowThreshold>q.highThreshold)issues.push('RANGE_LOW_HIGH_INVALID_AT_'+i);
  if(i&&data[i-1].highThreshold>q.lowThreshold)issues.push('RANGE_ORDER_OVERLAP_AT_'+i);
  projected.push({lowThreshold:Math.min(q.lowThreshold,maxThreshold),
   highThreshold:Math.min(q.highThreshold,maxThreshold),value:Math.min(q.value,maxValue)});
 }
 return {maxThreshold,maxValue,issues,sourceChecksPass:issues.length===0,
  projectedClampOnlyNotActualRuntime:projected,
  inputWouldClamp:projected.some((p,i)=>p.lowThreshold!==data[i].lowThreshold||
   p.highThreshold!==data[i].highThreshold||p.value!==data[i].value)
 };
}
const result=list.map(x=>{
 need(step.includes('"'+x.name+'"'),'direct driver reader not found '+x.name);
 const os=tuples(o.properties,x.name),ts=tuples(t.properties,x.name);
 const om=x.max??oriMaxV,tm=x.max??trialMaxV;
 const ov=x.maxVal==='FCC'?oriMaxFcc*1000:oriMaxV,tv=x.maxVal==='FCC'?trialMaxFcc*1000:trialMaxV;
 const historical=propsDiff.find(y=>y.name===x.name);need(!!historical,'historical cell diff missing '+x.name);
 const changedTuples=os.flatMap((a,i)=>{
  const b=ts[i];if(!b)return [{tupleIndex:i,original:a,trial:null,changedFields:['TUPLE_MISSING']}];
  const fields=['lowThreshold','highThreshold','value'].filter(f=>a[f]!==b[f]);
  return fields.length?[{tupleIndex:i,original:a,trial:b,changedFields:fields}]:[];
 });
 const changedCellCount=changedTuples.reduce((sum,r)=>sum+r.changedFields.length,0);
 need(changedCellCount===historical.changedCellsCount,'source diff count mismatch '+x.name);
 const output={name:x.name,semantics:x.mode,tupleMaxFromPinnedHeader:x.limit,
  originalTuples:os,trialTuples:ts,changedTuples,
  changedCellCount,originalDriverStaticProjection:evalDriver(os,om,ov,x.limit),
  trialDriverStaticProjection:evalDriver(ts,tm,tv,x.limit),
  bothConfigsSourceCheckPass:null, actualBatteryChargeBehaviorValidated:false};
 output.bothConfigsSourceCheckPass=output.originalDriverStaticProjection.sourceChecksPass&&output.trialDriverStaticProjection.sourceChecksPass;
 return output;
});
need(result.length===4,'did not inspect all 4 tables');
const maxVoltageHistorical=propsDiff.find(x=>x.name==='qcom,max-voltage-uv');
need(maxVoltageHistorical?.changedCellsCount===1&&oriMaxV!==trialMaxV,'max voltage drift missing');
need(oriId===trialId&&oriMaxFcc===trialMaxFcc&&oriId===100,'battery ID or max FCC changed');
const checkRange=(id,pct)=>[Math.ceil(id*(100-pct)/100),Math.floor(id*(100+pct)/100)];
const output={
 status:'M8_FOUR_CHARGER_TUPLE_RANGES_AND_BATTERY_SELECTOR_SOURCE_AUDITED_RUNTIME_NO_GO',
 scope:'Original-vs-trial FDT source tuples, exact range_data type/max checks and C-code clamp simulation only, not electrical approval',
 sourceM7BoardIdSha256:sha(read('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json')),
 sourceM7ChargerSha256:sha(read('logs/compat-lab/m7-munch-charger-profile-source-compat-v2.json')),
 sourceGitBundleSha256:sha(read('research/kernel-m8-jeita-reader-pinned-v1.json')),
 pinnedKernelCommit:commit,sourceOriginalDtboSha256:sha(stock),sourceTrialDtboSha256:sha(trial),
 batterySelection:{reader:'POWER_SUPPLY_PROP_RESISTANCE_ID ohms / 1000 -> of_batterydata_get_best_profile',
  originalKohm:oriId,trialKohm:trialId,originalIdRangePct:pctStock,trialIdRangePct:pctTrial,
  originalCandidateKohmInclusive:checkRange(oriId,pctStock),
  trialCandidateKohmInclusive:checkRange(trialId,pctTrial),
  actualMeasuredBmsResistanceUnknown:true,realSelectedProfileUnknown:true},
 originalMaxVoltageUv:oriMaxV,trialMaxVoltageUv:trialMaxV,deltaTrialMinusOriginalVoltageUv:trialMaxV-oriMaxV,
 originalMaxFastChargeMa:oriMaxFcc,trialMaxFastChargeMa:trialMaxFcc,
 namedDirectReaderCount:result.length,
 decodedOriginalAndTrialTables:result,
 totalDifferingCells:result.reduce((s,r)=>s+r.changedCellCount,0),
 staticRangeValidationPassedForBoth:result.every(r=>r.bothConfigsSourceCheckPass),
 sourceClampSimulationOnly:true,chargerHardwareSafetyValidated:false,
 physicalBatteryProfileSelected:false,noParameterApplied:true,
 noBatterySafetySettingsChanged:true,noImagesModified:true,noPhoneActions:true,notFlashable:true,
 releaseDecision:'NO_GO_OEM_VS_TRIAL_JEITA_TUPLE_DRIFT_PHYSICAL_BATTERY_NOT_VERIFIED'
};
const target='logs/compat-lab/m8-charging-jeita-tuple-and-battery-selector-v1.json';
const bytes=Buffer.from(JSON.stringify(output,null,2)+'\n');
if(process.argv.includes('--verify'))need(read(target).equals(bytes),'derived report bytes changed');
else{need(!fs.existsSync(abs(target)),'report already exists, refuse overwrite');fs.writeFileSync(abs(target),bytes)}
console.log(JSON.stringify({status:output.status,originalMaxVoltageUv:oriMaxV,trialMaxVoltageUv:trialMaxV,
 voltageDifferenceUv:output.deltaTrialMinusOriginalVoltageUv,
 originalBatteryCandidateKohm:output.batterySelection.originalCandidateKohmInclusive,
 trialBatteryCandidateKohm:output.batterySelection.trialCandidateKohmInclusive,
 ranges:result.map(x=>({name:x.name,originalTuples:x.originalTuples.length,
 trialTuples:x.trialTuples.length,changedCells:x.changedCellCount,
 originalWouldClamp:x.originalDriverStaticProjection.inputWouldClamp,trialWouldClamp:x.trialDriverStaticProjection.inputWouldClamp,
 sourceValid:x.bothConfigsSourceCheckPass})),
 rangeStaticPass:output.staticRangeValidationPassedForBoth,notFlashable:true,report:target}));
