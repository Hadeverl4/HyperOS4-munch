#!/usr/bin/env node
'use strict';
// Source-only reconciliation of stock munch init insmod/modprobe with 4.19.325 trial kernel v2.
// NO APK, kernel, vendor, boot, AVB or phone modifications.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..');
const file=r=>path.join(root,r);
const outJ='logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json';
const outM='logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.md';
const inputs={
 modules:'logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json',
 c1:'work/compat-lab/kernel-build-v1/config',
 c2:'work/compat-lab/kernel-build-v2/config',
 info:'work/compat-lab/kernel-build-v2/build-info.txt',
 image:'work/compat-lab/kernel-build-v2/Image'
};
function check(ok,msg){if(!ok)throw Error(msg);}
for(const x of Object.values(inputs)) check(fs.existsSync(file(x)),'Missing input: '+x);
check(!fs.existsSync(file(outJ))&&!fs.existsSync(file(outM)),'Refuse report overwrite');
const vendor=JSON.parse(fs.readFileSync(file(inputs.modules),'utf8'));
check(vendor.status==='READ_ONLY_VENDOR_KERNEL_MODULE_BOOT_PREFLIGHT_BLOCKED'
 &&vendor.moduleCount===44&&vendor.initCommands.length===28
 &&vendor.allModulesVermagicTrialCompatible===false,'Vendor inventory mismatched');
const configs={};
for(const [tag,source] of [['v1',inputs.c1],['v2',inputs.c2]]){
 const m=new Map();
 for(const line of fs.readFileSync(file(source),'utf8').split(/\r?\n/)){
  let match=line.match(/^(CONFIG_[A-Z0-9_]+)=(.*)$/);
  if(match)m.set(match[1],match[2]);
  match=line.match(/^# (CONFIG_[A-Z0-9_]+) is not set$/);
  if(match)m.set(match[1],'n');
 }
 configs[tag]=m;
}
const hash=crypto.createHash('sha256').update(fs.readFileSync(file(inputs.image))).digest('hex');
const buildInfo=fs.readFileSync(file(inputs.info),'utf8');
check(buildInfo.includes('image_sha256='+hash)&&buildInfo.includes('PC_TRIAL_BUILD_V2_NOT_FOR_FLASHING'),
 'Kernel v2 build provenance mismatch');
check(configs.v1.get('CONFIG_RMNET_PERF')==='m'&&configs.v2.get('CONFIG_RMNET_PERF')==='y'
 &&configs.v1.get('CONFIG_RMNET_SHS')==='m'&&configs.v2.get('CONFIG_RMNET_SHS')==='y',
 'RMNET transition unexpected');
const mapping={
 exfat:'CONFIG_EXFAT_FS', fpc1540:'CONFIG_FINGERPRINT_FPC',
 gf_spi:'CONFIG_FINGERPRINT_GOODIX', qca_cld3_wlan:'CONFIG_QCA_CLD_WLAN',
 qca_cld3_qca6390:'CONFIG_QCA_CLD_WLAN', qca_cld3_qca6490:'CONFIG_QCA_CLD_WLAN',
 rmnet_ctl:'CONFIG_RMNET_CTL', rmnet_core:'CONFIG_RMNET',
 rmnet_perf:'CONFIG_RMNET_PERF', rmnet_shs:'CONFIG_RMNET_SHS',
 rmnet_offload:'CONFIG_RMNET_OFFLOAD'
};
const stockNames=new Set(vendor.modules.map(m=>m.name.slice(0,-3)));
function parse(line){
 const ins=line.match(/\binsmod\s+(\S+\.ko)(?:\s|$)/);
 if(ins)return {method:'insmod',action:'load',modules:[path.posix.basename(ins[1]).replace(/\.ko$/,'')],parameters:[],modulePath:ins[1]};
 const off=line.indexOf('modprobe ');
 check(off>=0,'Unrecognized modprobe line: '+line);
 const args=line.slice(off+'modprobe '.length).match(/"[^"]*"|'[^']*'|\S+/g)||[];
 const rest=[],opts=[];let remove=false,all=false,folder='';
 for(let i=0;i<args.length;i++){
  const x=args[i];
  if(x==='-d'||x==='--dirname'){folder=args[++i]||'';continue;}
  if(x==='-r'||x==='--remove'){remove=true;continue;}
  if(x==='-a'||x==='--all'){all=true;continue;}
  if(x.startsWith('-')){opts.push(x);continue;}
  rest.push(x);
 }
 const modules=(all?rest:rest.slice(0,1)).filter(x=>!x.includes('='));
 return {method:'modprobe',action:remove?'remove':'load',modules,
  parameters:rest.filter(x=>x.includes('=')),modulePath:folder,options:opts};
}
const rows=vendor.initCommands.map(x=>{
 const parsed=parse(x.command);
 const assessments=parsed.modules.map(name=>{
  const k=mapping[name]||null,conf1=k?configs.v1.get(k)||'UNKNOWN':'UNKNOWN',
        conf2=k?configs.v2.get(k)||'UNKNOWN':'UNKNOWN';
  const present=stockNames.has(name);
  const isBuiltin=conf2==='y';
  let risk='UNKNOWN_MODULE_IMPLEMENTATION';
  if(isBuiltin && parsed.action==='remove')risk='CANNOT_UNLOAD_BUILTIN_DRIVER';
  else if(isBuiltin && parsed.parameters.length>0)risk='BUILTIN_MODULE_PARAMETERS_REQUIRE_INIT_REVIEW';
  else if(isBuiltin)risk='MODPROBE_OR_INSMOD_FOR_BUILTIN_REQUIRES_INIT_REVIEW';
  else if(present)risk='ORIGINAL_KO_ABI_MISMATCH';
  else risk='MISSING_FROM_STOCK_VENDOR_KO_OR_UNKNOWN_BUILTIN';
  return {name,existsAsStockKo:present,knownKconfig:k,v1Value:conf1,v2Value:conf2,
   builtInByConfig:isBuiltin,risk};
 });
 return {file:x.file,line:x.line,command:x.command,...parsed,assessments};
});
const flat=rows.flatMap(x=>x.assessments.map(a=>({
 ...a,method:x.method,action:x.action,file:x.file,line:x.line,
 hasParameters:x.parameters.length>0
})));
const rm=flat.filter(x=>['rmnet_perf','rmnet_shs'].includes(x.name));
const stats={
 initCommands:rows.length,moduleReferences:flat.length,
 insmodCommands:rows.filter(x=>x.method==='insmod').length,
 modprobeCommands:rows.filter(x=>x.method==='modprobe').length,
 removeCommands:rows.filter(x=>x.action==='remove').length,
 stockKoMismatchReferences:flat.filter(x=>x.risk==='ORIGINAL_KO_ABI_MISMATCH').length,
 builtinModuleReferences:flat.filter(x=>x.builtInByConfig).length,
 rmnetPerfShsReferences:rm.length,
 rmnetBuiltinUnloadRequests:rm.filter(x=>x.action==='remove').length,
 rmnetBuiltinParamLoadRequests:rm.filter(x=>x.action==='load'&&x.hasParameters).length
};
check(stats.initCommands===28&&stats.rmnetPerfShsReferences>=10,'Unexpected vendor init command inventory');
const result={
 status:'READ_ONLY_INIT_MODULE_COMPATIBILITY_BLOCKED',
 trialKernelImageSha256:hash,stockKernelRelease:'4.19.157-perf',
 trialKernelRelease:'4.19.325-cip136-st20-perf',
 sourceVendorModuleCount:44,stats,rows,
 limitations:[
  'modprobe behavior can depend on runtime properties, service triggers, and vendor scripts not established here',
  'CONFIG_*=y and System.map do not prove functional hardware driver replacement',
  'a module load failure might be optional and does not alone prove a bootloop',
  'no actual boot, telephony, audio, fingerprint or charger testing'
 ],
 next:[
  'Review init action trigger contexts and fstab before any vendor init edit',
  'Preserve SELinux and AVB behavior; do not disable security to hide failures',
  'Audit runtime behavior of builtin RMNET vs modprobe -r and parameter passing',
  'Restore-safe consent required before any device boot/flash'
 ],
 notFlashable:true,phoneModified:false,sourceImagesModified:false
};
fs.mkdirSync(path.dirname(file(outJ)),{recursive:true});
fs.writeFileSync(file(outJ),JSON.stringify(result,null,2)+'\n','utf8');
const lines=[
 '# Vendor init module requests versus experimental kernel v2',
 '',
 '**READ ONLY / NOT FLASHABLE.** No device modified.',
 '',
 'Kernel v2 Image SHA256: '+hash,
 '',
 ...Object.entries(stats).map(([n,v])=>'- '+n+': **'+v+'**'),
 '',
 'RMNET PERF/SHS are now built-in, but original vendor init still requests load/unload and module parameters. These commands are NOT proven compatible.',
 '',
 '| init location | action | module | stock KO? | known Kconfig v2 | preliminary risk |',
 '|---|---|---|---|---|---|',
 ...flat.map(x=>'| '+x.file+':'+x.line+' | '+x.action+' | '+x.name+' | '+x.existsAsStockKo+
 ' | '+(x.knownKconfig||'?')+'='+x.v2Value+' | '+x.risk+' |'),
 '',
 'Review triggering properties, vendor modprobe behavior, HAL consumers and actual driver availability. A Kconfig PASS alone does not clear boot blockers.',
 ''
];
fs.writeFileSync(file(outM),lines.join('\n'),'utf8');
console.log(JSON.stringify({status:result.status,stats,report:outJ,markdown:outM},null,2));
