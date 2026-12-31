#!/usr/bin/env node
'use strict';
// Read-only classification of all five init-requested names outside the 44
// original vendor .ko inventory. Classification != compatibility or release.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=p=>path.join(root,p);
const need=(x,why)=>{if(!x)throw Error('M6 nonvendor init-name audit fail closed: '+why)};
const read=p=>fs.readFileSync(at(p));
const json=p=>JSON.parse(read(p).toString('utf8'));
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const matrix=json('logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json');
const old=json('logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json');
const vendor=json('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json');
const config=read('work/compat-lab/kernel-build-v2/config').toString('utf8');
const sm=read('work/compat-lab/kernel-build-v2/System.map');
const image=read('work/compat-lab/kernel-build-v2/Image');
const systemMapSHA=hash(sm);
const nameSet=[...matrix.uniqueNonStockExplicitModuleNames].sort();
need(JSON.stringify(nameSet)===JSON.stringify([
 'pronto_wlan.ko','qca_cld3_wlan.ko','rmnet_core.ko','rmnet_ctl.ko','rmnet_offload.ko'
]),'expected five outside vendor inventory');
need(matrix.trialKernelImageSha256===hash(image)&&old.trialKernelImageSha256===hash(image)
 &&vendor.moduleCount===44,'source report/kernel mismatch');
const names=new Set(vendor.modules.map(x=>x.name));
need(nameSet.every(n=>!names.has(n)),'source KO inventory no longer absent');
const lines=sm.toString('utf8').split(/\r?\n/).map(x=>{
 const m=x.match(/^([0-9a-fA-F]+)\s+([a-zA-Z])\s+(\S+)$/);
 return m?{addr:m[1],type:m[2],name:m[3]}:null;
}).filter(Boolean);
need(lines.length>50000,'System.map not fully available');
const symbol=name=>lines.filter(x=>x.name===name);
const configVal=name=>config.match(new RegExp('^'+name+'=(.*)$','m'))?.[1]||
 (config.includes('# '+name+' is not set')?'n':'NOT_DECLARED');
const plans=[
 {name:'pronto_wlan.ko',config:null,symbol:null,expectedActions:1,kind:'EXPLICIT_SYSTEM_PATH_NOT_CURRENTLY_STAGED',
  rationale:'FTM property on vendor init calls /system/lib/modules/pronto/pronto_wlan.ko con_mode=5; not in vendor 44, system image path existence and tool behavior are unverified'},
 {name:'qca_cld3_wlan.ko',config:'CONFIG_QCA_CLD_WLAN',symbol:'hdd_wlan_startup',expectedActions:1,kind:'BUILTIN_CANDIDATE_NOT_MODPROBE_EQUIVALENT',
  rationale:'Trial config y and linked HDD WLAN startup, but no qca_cld3_wlan.ko in original 44 and driver probe/firmware path untested'},
 {name:'rmnet_core.ko',config:'CONFIG_RMNET',symbol:'rmnet_vnd_newlink',expectedActions:2,kind:'BUILTIN_CANDIDATE_NOT_MODPROBE_EQUIVALENT',
  rationale:'Trial CONFIG_RMNET=y with linked VND callback; original modprobe actions may need init semantics changes'},
 {name:'rmnet_ctl.ko',config:'CONFIG_RMNET_CTL',symbol:'rmnet_ctl_register_client',expectedActions:2,kind:'BUILTIN_CANDIDATE_NOT_MODPROBE_EQUIVALENT',
  rationale:'Trial CONFIG_RMNET_CTL=y with linked client registration; no full modem control-path runtime'},
 {name:'rmnet_offload.ko',config:'CONFIG_RMNET_OFFLOAD',symbol:'rmnet_offload_init',expectedActions:4,kind:'NO_MATCHING_KERNEL_CONFIG_OR_DIRECT_INIT_SYMBOL',
  rationale:'Original conditional vendor offload module load/remove targets absent from 44 stock KOs; no matching CONFIG_RMNET_OFFLOAD or exact init symbol. Other offload implementations are not automatically equivalent'}
];
const rows=plans.map(p=>{
 const n=p.name.slice(0,-3);
 const requests=matrix.commands.filter(c=>c.parsedModuleNames.includes(n));
 need(requests.length===p.expectedActions,'unexpected number of vendor init references '+n);
 const matched=old.rows.flatMap(r=>r.assessments.filter(a=>a.name===n).map(a=>({r,a})));
 need(matched.length===requests.length,'historical init assessments differ '+n);
 for(const request of requests){
  const sha=matrix.originalInitFileSha256[request.file];
  need(hash(read('logs/vintf/unpacked/munch-vendor/'+request.file))===sha,'init source hash '+request.file);
 }
 const cfg=p.config?configVal(p.config):null;
 const sym=p.symbol?symbol(p.symbol):[];
 if(p.kind==='BUILTIN_CANDIDATE_NOT_MODPROBE_EQUIVALENT')
  need(cfg==='y'&&sym.length===1,'no config y or linked candidate symbol '+n);
 if(p.kind==='NO_MATCHING_KERNEL_CONFIG_OR_DIRECT_INIT_SYMBOL')
  need(cfg==='NOT_DECLARED'&&sym.length===0,'offload status changed');
 const originalPaths=[...new Set(requests.map(r=>r.method==='insmod'?
  (r.command.match(/\binsmod\s+(\S+\.ko)/)?.[1]||'unknown'):r.method+' -d '+(old.rows.find(q=>q.file===r.file&&q.line===r.line)?.modulePath||'unknown')))];
 const params=requests.flatMap(r=>r.parameters);
 return {
  requestedModule:p.name,status:p.kind,
  exactModuleSourcePathOrModprobeSearchRoot:originalPaths,
  configuredOption:p.config,configuredValue:cfg,
  linkedSymbolEvidence:sym.map(s=>({symbol:s.name,address:s.addr,type:s.type})),
  actionReferences:requests.map(r=>({source:r.file,line:r.line,phase:r.phase,trigger:r.trigger,action:r.action,command:r.command})),
  actionCount:requests.length,hasLoadParameterAction:params.length>0,
  sourceClassificationComplete:true,originalStockVendorKoExists:false,
  actualOnDeviceSystemKoExistenceVerified:false,modprobeEquivalentProven:false,
  kernelHardwareRuntimeVerified:false,reason:p.rationale
 };
});
need(rows.length===5&&rows.reduce((n,r)=>n+r.actionCount,0)===10,'five unknown module name counts');
const built=rows.filter(r=>r.status==='BUILTIN_CANDIDATE_NOT_MODPROBE_EQUIVALENT').length;
need(built===3&&rows.every(r=>r.sourceClassificationComplete),'five classifications incomplete');
const result={
 status:'M6_FIVE_NON_VENDOR_KO_INIT_REFERENCES_ALL_TRIAGED_NOT_DEVICE_READY',
 boundedAuditDefinition:'Classify all five names absent from original 44 stock vendor KO list using exact source init rows, config and linked System.map symbols; do not infer compatible module loading',
 sourceListNames:5,classifiedNames:5,classificationCoveragePercent:100,
 linkedConfigAndSymbolCandidates:built,
 unresolvedDirectSupportNames:rows.filter(r=>r.status!=='BUILTIN_CANDIDATE_NOT_MODPROBE_EQUIVALENT').map(r=>r.requestedModule),
 directKernelRuntimeCompatibleNames:0,
 originalVendorKoNameSetSourceSha256:hash(read('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json')),
 sourceMatrixSha256:hash(read('logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json')),
 kernelImageSha256:hash(image),trialSystemMapSha256:systemMapSHA,
 rows,loadActionsRuntimeValidated:0,phoneAccess:false,originalImagesEdited:false,notFlashable:true,
 releaseDecision:'NO_GO_NONSTOCK_MODULE_NAMES_NOT_PROVEN_BOOT_OR_RUNTIME'
};
const out='logs/compat-lab/kernel/m6-nonstock-five-init-module-source-triage-v1.json';
if(process.argv.includes('--verify')){
 need(fs.existsSync(at(out)),'missing prior report');
 need(read(out).equals(Buffer.from(JSON.stringify(result,null,2)+'\n')),
  'source regeneration no longer matches pinned report bytes');
}else{
 need(!fs.existsSync(at(out)),'refuse report overwrite');
 fs.writeFileSync(at(out),JSON.stringify(result,null,2)+'\n');
}
console.log(JSON.stringify({sourceClassificationPercent:100,linkedCandidates:built,
  unknownOrUnsupported:result.unresolvedDirectSupportNames,sourceNames:5,initReferences:10,
  notFlashable:true,report:out}));
