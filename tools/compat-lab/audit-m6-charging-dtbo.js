#!/usr/bin/env node
'use strict';
// Read-only M6 DTBO charging provenance. No image writes or device interaction.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..');
const file=x=>path.join(root,x);
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const stockPath='work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/dtbo.img';
const trialPath='work/compat-lab/kernel-build-v1/dt/munch-sm8250-overlay.dtbo';
const previous=JSON.parse(fs.readFileSync(file('logs/compat-lab/kernel/dtbo-stock-vs-built.json'),'utf8'));
const stock=fs.readFileSync(file(stockPath)),trial=fs.readFileSync(file(trialPath));
const fail=(c,m)=>{if(!c)throw Error('M6 fail closed: '+m)};
const u32=(b,p)=>{fail(p>=0&&p+4<=b.length,'invalid offset');return b.readUInt32BE(p)};
const safeSlice=(b,a,n)=>{fail(a>=0&&n>=0&&a+n<=b.length,'invalid blob range');return b.subarray(a,a+n)};
const names=previous.propNamesOnlyInStock.filter(x=>/^(qcom,(cold-step-chg|jeita-fcc|jeita-fv|step-chg)-ranges-|ti,bq2597x,)/.test(x));
fail(names.length===15,'expected 15 charging properties');
function parse(b){
 fail(u32(b,0)===0xd00dfeed,'bad FDT magic');const total=u32(b,4);
 fail(total===b.length,'FDT total mismatch');
 const structOff=u32(b,8),strOff=u32(b,12),strSize=u32(b,32),structSize=u32(b,36);
 const strings=safeSlice(b,strOff,strSize);let pos=structOff;
 const end=structOff+structSize;fail(end<=b.length,'structure too long');
 const stack=[],records=[];
 const cstr=(v,at)=>{const z=v.indexOf(0,at);fail(z>=at,'unterminated string');return v.toString('utf8',at,z)};
 while(pos<end){
  const tok=u32(b,pos);pos+=4;
  if(tok===1){const name=cstr(b,pos);pos=(pos+Buffer.byteLength(name)+1+3)&~3;stack.push(name)}
  else if(tok===2){fail(stack.length>0,'stack underflow');stack.pop()}
  else if(tok===3){
   const size=u32(b,pos),nameOff=u32(b,pos+4);pos+=8;
   fail(nameOff<strings.length,'bad name offset');const name=cstr(strings,nameOff);
   const value=safeSlice(b,pos,size);pos=(pos+size+3)&~3;
   if(names.includes(name))records.push({name,node:'/'+stack.filter(Boolean).join('/'),length:size,hex:value.toString('hex'),cells32:size%4===0?Array.from({length:size/4},(_,i)=>value.readUInt32BE(i*4)):null});
  }else if(tok===4)continue;
  else if(tok===9){fail(stack.length===0,'unclosed nodes');return records}
  else throw Error('Unknown FDT token '+tok);
 }
 throw Error('No FDT END');
}
fail(stock.readUInt32BE(0)===0xd7b7ab1e,'stock dtbo image magic');
const count=stock.readUInt32BE(16),entrySize=stock.readUInt32BE(12),entryOff=stock.readUInt32BE(20);
fail(count===previous.stockEntries.length&&count>0&&count<100,'stock entry count differs');
const results=[];
for(let i=0;i<count;i++){
 const off=entryOff+i*entrySize;
 const size=stock.readUInt32BE(off),start=stock.readUInt32BE(off+4);
 const blob=safeSlice(stock,start,size),prior=previous.stockEntries[i];
 fail(sha(blob)===prior.sha256,'stock entry sha changed '+i);
 const records=parse(blob);
 results.push({index:i,model:prior.model,boardId:prior.boardId,sha256:sha(blob),chargingPropertyInstances:records.length,records});
}
fail(sha(trial)===previous.built.sha256,'built trial dtbo sha differs');
const trialRecords=parse(trial);
const selected=results.find(x=>x.index===previous.closestStockEntry);
fail(!!selected,'no selected source entry');
const distinct=[...new Set(selected.records.map(x=>x.name))];
const missing=names.filter(n=>!trialRecords.some(x=>x.name===n));
const report={
 status:'M6_READ_ONLY_STOCK_CHARGING_PROPERTY_PROVENANCE_NO_GO',
 scope:'Read-only raw bytes, no firmware writes or charger driver runtime assertions',
 source:{path:stockPath,sha256:sha(stock),entries:count},
 trial:{path:trialPath,sha256:sha(trial),matchingChargingPropertyInstances:trialRecords.length},
 selectedIndex:selected.index,selectedBoardId:selected.boardId,
 expectedChargingNames:names,selectedFoundChargingNames:distinct,
 trialMissingChargingNames:missing,
 stockEntries:results,trialRecords,
 notFlashable:true,runtimeValidated:false,
 releaseDecision:'NO_GO_CHARGER_VALUES_NOT_PORTED_AND_NOT_RUNTIME_VERIFIED'
};
const out='logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json';
fail(!fs.existsSync(file(out)),'refuse overwrite');
fs.writeFileSync(file(out),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({stockEntries:count,selectedIndex:selected.index,selectedChargingInstances:selected.records.length,selectedUniqueChargingNames:distinct.length,trialMissingChargingNames:missing.length,report:out,status:report.status}));
