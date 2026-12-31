#!/usr/bin/env node
'use strict';
// M7 original stock DTBO board identity + battery profile graph source analysis.
// No device calls, boot changes, overlay merge, battery voltage/current edits.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),file=x=>path.join(root,x),read=x=>fs.readFileSync(file(x));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const parseJson=x=>JSON.parse(read(x).toString('utf8'));
const requireTruth=(v,s)=>{if(!v)throw Error('M7 original board/battery audit NO GO: '+s)};
const uint32=(b,o)=>{requireTruth(Number.isInteger(o)&&o>=0&&o+4<=b.length,'u32 range');return b.readUInt32BE(o)};
const range=(b,o,l)=>{requireTruth(Number.isInteger(o)&&Number.isInteger(l)&&o>=0&&l>=0&&o+l<=b.length,'slice range');return b.subarray(o,o+l)};
const cstr=(b,o)=>{requireTruth(o>=0&&o<b.length,'cstr bounds');const x=b.indexOf(0,o);requireTruth(x>=o,'cstr terminated');return b.toString('utf8',o,x)};
const nulStrings=b=>b.toString('utf8').split('\0').filter(Boolean);
function fdt(b){
 requireTruth(uint32(b,0)===0xd00dfeed&&uint32(b,4)===b.length,'FDT header');
 const st=uint32(b,8),ss=uint32(b,12),ssz=uint32(b,32),stz=uint32(b,36);
 const strings=range(b,ss,ssz),end=st+stz;requireTruth(end<=b.length,'FDT structure range');
 let off=st,done=false;const stack=[],nodes=new Map();
 while(off<end){
  const tok=uint32(b,off);off+=4;
  if(tok===1){const name=cstr(b,off);off=(off+Buffer.byteLength(name)+4)&~3;stack.push(name);
   const id='/'+stack.filter(Boolean).join('/');
   requireTruth(!nodes.has(id),'duplicate FDT node '+id);nodes.set(id,new Map());
  }else if(tok===2){requireTruth(stack.length>0,'FDT stack');stack.pop()}
  else if(tok===3){
   const size=uint32(b,off),nameOff=uint32(b,off+4);off+=8;
   const key=cstr(strings,nameOff),id='/'+stack.filter(Boolean).join('/');
   requireTruth(nodes.has(id)&&!nodes.get(id).has(key),'orphan or duplicate FDT prop');
   nodes.get(id).set(key,range(b,off,size));off=(off+size+3)&~3;
  }else if(tok===4)continue;
  else if(tok===9){requireTruth(stack.length===0,'unclosed nodes');done=true;break}
  else throw Error('bad FDT token '+tok);
 }
 requireTruth(done,'FDT end missing');
 return nodes;
}
const historic=parseJson('logs/compat-lab/kernel/dtbo-stock-vs-built.json');
const evidence=parseJson('logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json');
const stock=read(evidence.source.path),trial=read(evidence.trial.path);
requireTruth(sha(stock)===evidence.source.sha256&&sha(trial)===evidence.trial.sha256,'original DTBO SHA changed');
requireTruth(uint32(stock,0)===0xd7b7ab1e,'Android DTBO magic');
const pageBytes=uint32(stock,8),esz=uint32(stock,12),count=uint32(stock,16),eoff=uint32(stock,20),entryVersion=uint32(stock,24);
requireTruth(count===27&&count===historic.stockEntries.length&&count===evidence.stockEntries.length,'entry count');
requireTruth(esz>=32&&eoff>=32&&eoff+esz*count<=stock.length,'DTBO entry table bounds');
const entries=[];let munchNodes,munchBlob,munchEntryMeta;
for(let i=0;i<count;i++){
 const off=eoff+i*esz,len=uint32(stock,off),pos=uint32(stock,off+4),blob=range(stock,pos,len),nodes=fdt(blob);
 const rootProps=nodes.get('/')||new Map(),models=rootProps.has('model')?nulStrings(rootProps.get('model')):[],
  compatible=rootProps.has('compatible')?nulStrings(rootProps.get('compatible')):[],
  board=rootProps.get('qcom,board-id');
 requireTruth(board&&board.length%8===0&&board.length>=8,'missing qcom,board-id on entry '+i);
 const boardPairs=Array.from({length:board.length/8},(_,j)=>[uint32(board,j*8),uint32(board,j*8+4)]);
 requireTruth(sha(blob)===evidence.stockEntries[i].sha256
  &&JSON.stringify(models)===JSON.stringify(evidence.stockEntries[i].model)
  &&JSON.stringify(boardPairs)===JSON.stringify(evidence.stockEntries[i].boardId),'source hash/model/board id mismatch '+i);
 const meta={index:i,model:models,rootCompatible:compatible,rootBoardId:boardPairs,nodeCount:nodes.size,
  rawFdtSha256:sha(blob),
  dtTable:{fdtBytes:len,offset:pos,id:uint32(stock,off+8),rev:uint32(stock,off+12),
   custom0:uint32(stock,off+16),custom1:uint32(stock,off+20),custom2:uint32(stock,off+24),custom3:uint32(stock,off+28)}};
 if(models.some(n=>n.includes('xiaomi munch'))){munchNodes=nodes;munchBlob=blob;munchEntryMeta=meta}
 entries.push(meta);
}
const matching=entries.filter(e=>e.model.some(n=>n.includes('xiaomi munch')));
const board50=entries.filter(e=>e.rootBoardId.some(p=>p[0]===50&&p[1]===0));
requireTruth(matching.length===1&&board50.length===1
 &&matching[0].index===16&&board50[0].index===16
 &&evidence.selectedIndex===16&&historic.closestStockEntry===16,
 'munch OEM source board identity not uniquely entry16');
const trialNodes=fdt(trial),trialRoot=trialNodes.get('/')||new Map();
const trialBoard=trialRoot.get('qcom,board-id');
const profileNodes=[...munchNodes].filter(([node])=>/qcom,battery-data|battery-data|qcom,psyche/i.test(node)).map(([node,props])=>({
 node,props:[...props.keys()].sort(),batteryType:props.has('qcom,battery-type')?nulStrings(props.get('qcom,battery-type')):[],
 battIdKohm:props.has('qcom,batt-id-kohm')?(props.get('qcom,batt-id-kohm').length%4===0?
  Array.from({length:props.get('qcom,batt-id-kohm').length/4},(_,j)=>uint32(props.get('qcom,batt-id-kohm'),j*4)):null):null,
 chargingRanges:[...props].filter(([k])=>/^(qcom,(jeita-fcc|jeita-fv|step-chg|cold-step-chg)-ranges)(-\d+)?$/.test(k)).map(([name,raw])=>({
  name,bytes:raw.length,cells32:raw.length/4,suffixed:/-\d+$/.test(name),
  dataOnlyNoSafetyApproval:true
 }))
}));
const allRangeEntries=[...munchNodes].flatMap(([node,props])=>[...props].filter(([name])=>/^qcom,(jeita-(fcc|fv)|step-chg|cold-step-chg)-ranges/.test(name)).map(([name,val])=>({node,name,bytes:val.length})));
const psyche=profileNodes.find(p=>p.node==='/fragment@118/__overlay__/qcom,battery-data/qcom,psyche');
const allSuffixedRangeInstances=allRangeEntries.filter(x=>/-\d+$/.test(x.name)).length;
const psycheSuffixed=psyche?.chargingRanges.filter(x=>x.suffixed)||[];
const psycheUnsuffixed=psyche?.chargingRanges.filter(x=>!x.suffixed)||[];
requireTruth(!!psyche&&psycheSuffixed.length===12&&psycheUnsuffixed.length===4
 &&allSuffixedRangeInstances===12,
 'psyche 12 suffixed/4 standard reader properties changed: suffixed '+psycheSuffixed.length+
 ', unsuffixed '+psycheUnsuffixed.length+', all suffixes '+allSuffixedRangeInstances);
const flagRecords=evidence.stockEntries[16].records.filter(r=>r.name.startsWith('ti,bq2597x,'));
requireTruth(flagRecords.length===6&&flagRecords.every(r=>r.length===0)
 &&flagRecords.filter(x=>x.node.endsWith('bq25970-master@66')).length===3
 &&flagRecords.filter(x=>x.node.endsWith('bq25970-slave@66')).length===3,'six original BQ flags');
const report={
 status:'M7_AUTHENTIC_STOCK_MUNCH_DTBO_BOARD_ID_UNIQUE_BATTERY_SELECTION_UNRESOLVED',
 inputOriginalSha256:evidence.source.sha256,inputTrialSha256:evidence.trial.sha256,
 dtboTable:{pageBytes,entryBytes:esz,entryCount:count,entryTableOffset:eoff,version:entryVersion},
 allStockEntries:entries,uniquelyNamedMunchIndex:matching[0].index,
 uniquelyRootBoardId50Index:board50[0].index,originalMunchEntry:munchEntryMeta,
 originalMunchDtbSha256:sha(munchBlob),
 trialRoot:{model:trialRoot.has('model')?nulStrings(trialRoot.get('model')):[],
  boardId:trialBoard&&trialBoard.length%8===0?Array.from({length:trialBoard.length/8},(_,j)=>[uint32(trialBoard,8*j),uint32(trialBoard,8*j+4)]):null},
 batteryProfileNodeCount:profileNodes.length,
 batteryProfileNodeSummaries:profileNodes,chargingRangePropertiesAcrossMunchOverlay:allRangeEntries,
 suffixedRangePropertyCount:psycheSuffixed.length,
 unsuffixedStandardRangePropertyCount:psycheUnsuffixed.length,
 unsuffixedStandardRangeNames:psycheUnsuffixed.map(x=>x.name),
 allSuffixedRangeInstances,
 suffixedRangeLocation:psyche.node,psycheNodeHasBatteryType:psyche.batteryType.length>0,
 booleanBQ2597xSourceFlags:flagRecords.map(x=>({node:x.node,name:x.name,bytes:x.length})),
 sourceOverlayDedicatedToMunch:true,sourceOverlayRuntimeSelectedByBootloaderVerified:false,
 stockBoardIdFromPhysicalDeviceVerified:false,
 active6008001000BatteryVariantKnown:false,
 psycheTableActiveForMunchBatteryVerified:false,
 noChargingSafetyValuesPorted:true,noImageChanged:true,noDeviceAction:true,notFlashable:true,
 releaseDecision:'NO_GO_REAL_BATTERY_PROFILE_AND_DRIVER_SEMANTICS_NOT_PROVEN'
};
const out='logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json';
if(process.argv.includes('--verify')){
 requireTruth(read(out).equals(Buffer.from(JSON.stringify(report,null,2)+'\n')),'saved report diverged from original source');
}else{
 requireTruth(!fs.existsSync(file(out)),'do not overwrite report');
 fs.writeFileSync(file(out),JSON.stringify(report,null,2)+'\n');
}
console.log(JSON.stringify({status:report.status,uniqueMunchIndex:16,uniqueBoardId50Index:16,
 selectedMunchDtbSha256:report.originalMunchDtbSha256,batteryProfileNodes:profileNodes.length,
 allChargingRanges:allRangeEntries.length,psycheSuffixedRanges:psycheSuffixed.length,
 psycheUnsuffixedRanges:psycheUnsuffixed.length,
 trialRoot:report.trialRoot,realActiveBatteryProfileVerified:false,notFlashable:true,report:out}));
