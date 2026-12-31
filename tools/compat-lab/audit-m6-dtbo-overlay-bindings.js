#!/usr/bin/env node
'use strict';
/**
 * M6 read-only Android DTBO FDT overlay link audit. Never touches images/devices.
 * Do not infer board selection or driver support from structural matching.
 */
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..');
const absolute=p=>path.join(root,p), read=p=>fs.readFileSync(absolute(p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const req=(yes,msg)=>{if(!yes)throw Error('M6 overlay audit blocked: '+msg)};
const u32=(buf,off)=>{req(Number.isSafeInteger(off)&&off>=0&&off+4<=buf.length,'invalid u32 offset');return buf.readUInt32BE(off)};
const range=(buf,off,len)=>{req(Number.isSafeInteger(off)&&Number.isSafeInteger(len)&&off>=0&&len>=0&&off+len<=buf.length,'invalid FDT range');return buf.subarray(off,off+len)};
function parseFdt(buf) {
 req(u32(buf,0)===0xd00dfeed,'FDT magic');
 req(u32(buf,4)===buf.length,'FDT totalsize');
 const structure=u32(buf,8),stringsOff=u32(buf,12),strSize=u32(buf,32),structSize=u32(buf,36);
 const strings=range(buf,stringsOff,strSize),end=structure+structSize;
 req(end<=buf.length,'FDT structure out of bounds');
 let at=structure,closed=false;const stack=[],nodes=new Map();
 const cstr=(bytes,off)=>{
  req(off>=0&&off<bytes.length,'string offset');
  const end=bytes.indexOf(0,off);req(end!==-1,'unterminated string');
  return bytes.toString('utf8',off,end);
 };
 while(at<end) {
  const token=u32(buf,at);at+=4;
  if(token===1) {
   const name=cstr(buf,at);
   at=(at+Buffer.byteLength(name)+4)&~3;
   stack.push(name); const key='/'+stack.filter(Boolean).join('/');
   req(!nodes.has(key),'duplicate node '+key);
   nodes.set(key,new Map());
  } else if(token===2) {
   req(stack.length>0,'FDT stack underflow');stack.pop();
  } else if(token===3) {
   const len=u32(buf,at), nameOff=u32(buf,at+4);at+=8;
   const name=cstr(strings,nameOff),value=range(buf,at,len);
   at=(at+len+3)&~3;
   const node='/'+stack.filter(Boolean).join('/'),props=nodes.get(node);
   req(!!props,'orphan property');
   req(!props.has(name),'duplicate property '+node+'/'+name);
   props.set(name,value);
  } else if(token===4) {
   continue;
  } else if(token===9) {
   req(stack.length===0,'unterminated FDT nodes');
   closed=true;break;
  } else throw Error('invalid FDT token '+token);
 }
 req(closed,'FDT_END missing');
 return nodes;
}
const historic=json('logs/compat-lab/kernel/dtbo-stock-vs-built.json');
const previous=json('logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json');
const stock=read(previous.source.path),trial=read(previous.trial.path);
req(hash(stock)===previous.source.sha256,'stock source SHA mismatch');
req(hash(trial)===previous.trial.sha256,'trial source SHA mismatch');
req(u32(stock,0)===0xd7b7ab1e,'DTBO header');
const count=u32(stock,16),esize=u32(stock,12),eoff=u32(stock,20);
req(count===27&&count===previous.stockEntries.length&&count===historic.stockEntries.length,'stock entry count');
req(esize>=8&&eoff>=32&&eoff+count*esize<=stock.length,'entry table bounds');
const targetIndex=previous.selectedIndex;
req(targetIndex===historic.closestStockEntry&&targetIndex===16,'source matching changed');
let selectedBlob;
for(let i=0;i<count;i++) {
 const off=eoff+i*esize,sz=u32(stock,off),start=u32(stock,off+4),blob=range(stock,start,sz);
 req(hash(blob)===previous.stockEntries[i].sha256,'entry sha changed '+i);
 if(i===targetIndex)selectedBlob=blob;
}
const selected=parseFdt(selectedBlob), trialNodes=parseFdt(trial);
const stockRecords=previous.stockEntries[targetIndex].records;
req(stockRecords.length===18,'expected 18 original charger instances');
for(const entry of stockRecords) {
 const v=selected.get(entry.node)?.get(entry.name);
 req(v!==undefined&&v.length===entry.length&&v.toString('hex')===entry.hex,'source value changed '+entry.name+' at '+entry.node);
}
const expectedNames=new Set(previous.expectedChargingNames);
req(expectedNames.size===15,'expected 15 unique source names');
let trialMatching=0;
for(const [,properties] of trialNodes)
 for(const name of properties.keys())if(expectedNames.has(name))trialMatching++;
req(trialMatching===0&&previous.trialMissingChargingNames.length===15,'trial charging gaps changed');
const fragmentIds=[...new Set(stockRecords.map(x=>x.node.match(/^\/fragment@[^/]+/)?.[0]))].sort();
req(fragmentIds.length===3&&fragmentIds.every(Boolean),'expected three charger fragments');
const decodeNullList=b=>b.toString('utf8').split('\0').filter(Boolean);
const fixups=selected.get('/__fixups__')||new Map();
const localFixups=[...selected.keys()].filter(k=>k.startsWith('/__local_fixups__/')).length;
const fragments=fragmentIds.map(fragment=>{
 const node=selected.get(fragment);
 req(!!node,'source fragment absent '+fragment);
 const phandle=node.get('target')||null,targetPath=node.get('target-path')||null;
 const fixupRefs=[];
 for(const [symbol,refs] of fixups)
  for(const ref of decodeNullList(refs))
   if(ref.startsWith(fragment+':')||ref.startsWith(fragment.slice(1)+':'))
    fixupRefs.push({symbol,reference:ref});
 const records=stockRecords.filter(x=>x.node.startsWith(fragment+'/'));
 const propNames=[...new Set(records.map(x=>x.name))];
 return {
  fragment, targetPropertyBytes:phandle?.length??null,
  targetPhandleBE:phandle?.length===4?u32(phandle,0):null,
  targetPath:targetPath?decodeNullList(targetPath):[],
  fixupReferences:fixupRefs,
  chargerNodePaths:[...new Set(records.map(x=>x.node))],
  chargingPropertyInstances:records.length,chargingPropertyNames:propNames,
  batteryTableLengths:records.filter(x=>x.name.startsWith('qcom,')).map(x=>({name:x.name,bytes:x.length})),
  booleanChargingFlags:records.filter(x=>x.name.startsWith('ti,bq')).map(x=>({name:x.name,bytes:x.length})),
  targetResolvedAgainstLiveBaseDtb:false
 };
});
req(fragments.reduce((sum,x)=>sum+x.chargingPropertyInstances,0)===18,'charger fragment counts');
const sourceFlags=stockRecords.filter(x=>x.name.startsWith('ti,bq'));
req(sourceFlags.length===6&&sourceFlags.every(x=>x.length===0),'expected 6 FDT presence-only BQ flags');
const tableRecords=stockRecords.filter(x=>x.name.startsWith('qcom,'));
req(tableRecords.length===12&&tableRecords.every(x=>x.length>0&&x.length%4===0),'expected 12 32-bit charger tables');
const report={
 status:'M6_SOURCE_FDT_FRAGMENT_LINKS_EXTRACTED_RUNTIME_UNRESOLVED_NO_GO',
 source:{path:previous.source.path,sha256:previous.source.sha256,verifiedEntries:count,selectedIndex:targetIndex,selectedEntrySha256:hash(selectedBlob)},
 trial:{path:previous.trial.path,sha256:previous.trial.sha256,missing15ChargingPropertyNames:true},
 inspectedSelectedFdtNodeCount:selected.size,
 inspectedTrialFdtNodeCount:trialNodes.size,
 sourceFixupsSymbolCount:fixups.size,sourceLocalFixupNodeCount:localFixups,
 chargerFragmentCount:fragments.length,fragments,
 sourceChargingPropertyInstances:18,sourceUniqueChargingPropertyNames:15,
 sourceBatteryTableInstances:12,sourceZeroByteBooleanFlags:6,
 driverBindingSourceMatched:false,
 baseDtbAndOverlayMerged:false,
 selectedRealDeviceBatteryProfile:false,
 deviceRuntimeValidated:false,
 notFlashable:true,
 releaseDecision:'NO_GO_FDT_TARGET_REQUIRES_BASE_DTB_BINDING_AND_BATTERY_VARIANT_PROOF',
 nextSteps:[
  'Resolve fragment target phandles and fixup symbols against the actual K40S base DTB and board selector (not nearest structural match)',
  'Verify compatible charger drivers and battery data table formats from exact kernel source, then compare trial kernel bindings',
  'Keep stock/vendor module ABI and OEM AVB boot trust veto until separately resolved'
 ]
};
const out='logs/compat-lab/m6-charging-overlay-binding-v1.json';
req(!fs.existsSync(absolute(out)),'refuse to overwrite M6 evidence');
fs.writeFileSync(absolute(out),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({status:report.status,selectedFdtNodes:selected.size,trialFdtNodes:trialNodes.size,fragments:fragments.map(x=>({id:x.fragment,instances:x.chargingPropertyInstances,targetPhandle:x.targetPhandleBE,fixups:x.fixupReferences.length,targetPath:x.targetPath})),sourceFixupSymbols:fixups.size,report:out}));
