#!/usr/bin/env node
'use strict';
// PC read-only source vendor_boot v3 base DTB + original DTBO external fixup symbols.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=x=>path.join(root,x);
const get=x=>fs.readFileSync(at(x));
const parseJson=x=>JSON.parse(get(x).toString('utf8'));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const insist=(c,msg)=>{if(!c)throw Error('M6 base DTB source audit: '+msg)};
const u32=(b,o)=>{insist(o>=0&&o+4<=b.length,'readBE bounds');return b.readUInt32BE(o)};
const grab=(b,o,n)=>{insist(Number.isSafeInteger(o)&&Number.isSafeInteger(n)&&o>=0&&n>=0&&o+n<=b.length,'read range');return b.subarray(o,o+n)};
const cstring=(b,pos)=>{
 insist(pos>=0&&pos<b.length,'cstring out of bounds');
 const end=b.indexOf(0,pos);insist(end>=pos,'cstring unterminated');
 return b.toString('utf8',pos,end);
};
const strings=b=>b.toString('utf8').split('\0').filter(Boolean);
function parseFdt(b) {
 insist(u32(b,0)===0xd00dfeed&&u32(b,4)===b.length,'FDT header/totalsize');
 const st=u32(b,8),so=u32(b,12),sz=u32(b,32),sl=u32(b,36);
 const pool=grab(b,so,sz),end=st+sl;
 insist(end<=b.length,'FDT struct overrun');
 let cursor=st;const nodeStack=[],nodes=new Map();let terminated=false;
 while(cursor<end) {
  const tok=u32(b,cursor);cursor+=4;
  if(tok===1) {
   const name=cstring(b,cursor);cursor=(cursor+Buffer.byteLength(name)+4)&~3;
   nodeStack.push(name);
   const full='/'+nodeStack.filter(Boolean).join('/');
   insist(!nodes.has(full),'duplicate FDT node');
   nodes.set(full,new Map());
  }else if(tok===2) {
   insist(nodeStack.length>0,'node stack underflow');nodeStack.pop();
  }else if(tok===3) {
   const len=u32(b,cursor),no=u32(b,cursor+4);cursor+=8;
   const key=cstring(pool,no),val=grab(b,cursor,len);
   cursor=(cursor+len+3)&~3;
   const full='/'+nodeStack.filter(Boolean).join('/');
   insist(nodes.has(full),'property outside node');
   insist(!nodes.get(full).has(key),'duplicate node property');
   nodes.get(full).set(key,val);
  }else if(tok===4)continue;
  else if(tok===9){terminated=true;break}
  else throw Error('unknown DTB token '+tok);
 }
 insist(terminated&&nodeStack.length===0,'bad FDT termination');
 return nodes;
}
const stockReport=parseJson('work/compat-lab/bootlab-v1/out/boot-v2-structural-report.json');
const src=stockReport.companionStockPartitions.vendorBoot;
const vendor=get(src.file);
insist(vendor.length===src.bytes&&sha(vendor)===src.sha256,'original vendor_boot SHA/size');
insist(vendor.toString('ascii',0,8)==='VNDRBOOT','vendor_boot magic');
const v=vendor.readUInt32LE(8),page=vendor.readUInt32LE(12),ram=vendor.readUInt32LE(24);
const hlen=vendor.readUInt32LE(2096),dtbLen=vendor.readUInt32LE(2100);
insist(v===3&&page===4096&&hlen===2112&&ram===2347,'original vendor_boot v3 header changed');
const dtbOffset=page+Math.ceil(ram/page)*page;
const images=grab(vendor,dtbOffset,dtbLen);
const m6=parseJson('logs/compat-lab/m6-charging-overlay-binding-v1.json');
insist(m6.status==='M6_SOURCE_FDT_FRAGMENT_LINKS_EXTRACTED_RUNTIME_UNRESOLVED_NO_GO'
 &&m6.fragments.length===3&&m6.fragments.every(f=>f.targetPhandleBE===0xffffffff),'original overlay fixups changed');
const targetSymbols=[...new Set(m6.fragments.map(f=>f.fixupReferences[0]?.symbol))];
insist(targetSymbols.length===3&&targetSymbols.includes('soc')
 &&targetSymbols.includes('qupv3_se15_i2c')
 &&targetSymbols.includes('qupv3_se11_i2c'),'source fixup symbol set changed');
const entries=[];
let cursor=0;
while(cursor<images.length) {
 insist(cursor+40<=images.length,'truncated appended FDT');
 const sz=u32(images,cursor+4);
 const data=grab(images,cursor,sz),nodes=parseFdt(data),symbols=nodes.get('/__symbols__')||new Map();
 const bindings=targetSymbols.map(symbol=>{
  const raw=symbols.get(symbol);
  const targetPaths=raw?strings(raw):[];
  const fullPath=targetPaths.length===1?targetPaths[0]:null;
  const targetNode=fullPath?nodes.get(fullPath):null;
  const phandle=targetNode?.get('phandle')||targetNode?.get('linux,phandle')||null;
  return {
   symbol,
   sourceSymbolPresent:!!raw,
   targetPaths,
   targetNodeExists:!!targetNode,
   targetNodePhandle:phandle?.length===4?u32(phandle,0):null,
   targetNodeCompatible:targetNode?.get('compatible')?strings(targetNode.get('compatible')):[],
   sourceResolvedToBaseFdtNode:!!targetNode&&phandle?.length===4,
   actualRuntimeOverlayApplied:false
  };
 });
 const rootNode=nodes.get('/')||new Map();
 entries.push({
  index:entries.length,offsetInVendorBootDtb:cursor,bytes:sz,sha256:sha(data),
  rootModels:rootNode.get('model')?strings(rootNode.get('model')):[],
  rootCompatible:rootNode.get('compatible')?strings(rootNode.get('compatible')):[],
  nodeCount:nodes.size,hasSymbolsNode:symbols.size>0,symbolCount:symbols.size,
  bindingSymbols:bindings, allThreeBindingTargetsExistWithPhandle:bindings.every(x=>x.sourceResolvedToBaseFdtNode)
 });
 cursor+=sz;
 insist(entries.length<=100,'too many appended base DTBs');
}
insist(cursor===images.length&&entries.length===4,'original DTB concatenation differs');
const report={
 status:'M6_STOCK_VENDOR_BOOT_BASE_DTB_SYMBOL_BINDINGS_SOURCE_ONLY_DEVICE_NO_GO',
 originalVendorBoot:{path:src.file,sha256:src.sha256,bytes:src.bytes,headerVersion:v,pageSize:page,ramdiskBytes:ram,dtbOffset,dtbBytes:dtbLen},
 inputOverlayReportSha256:sha(get('logs/compat-lab/m6-charging-overlay-binding-v1.json')),
 requiredExternalSymbols:targetSymbols,
 baseFdtEntries:entries,
 scannedFdtCount:entries.length,scannedTotalBytes:cursor,
 actualSelectedHardwareDtbUnknown:true,
 actualSelectedBatteryProfileUnknown:true,
 sourceFixupToRuntimeDriverVerified:false,
 kernelChargingDriverSourceVerified:false,
 overlayMergedIntoBaseDtb:false,
 noImagesEdited:true,
 phoneTouched:false,
 notFlashable:true,
 releaseDecision:'NO_GO_BASE_DTB_SYMBOLS_ARE_SOURCE_ONLY_NOT_RUNTIME_HARDWARE_VALIDATION'
};
const out='logs/compat-lab/m6-vendorboot-base-dtb-bindings-v1.json';
insist(!fs.existsSync(at(out)),'refuse prior report overwrite');
fs.writeFileSync(at(out),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({
 sourceFdtCount:entries.length,originalVendorBootDtbBytes:dtbLen,
 sourceBindings:entries.map(x=>({index:x.index,nodes:x.nodeCount,model:x.rootModels,
  matches:x.bindingSymbols.filter(b=>b.sourceResolvedToBaseFdtNode).map(b=>({symbol:b.symbol,path:b.targetPaths[0],phandle:b.targetNodePhandle}))})),
 report:out,
 releaseDecision:report.releaseDecision
}));
