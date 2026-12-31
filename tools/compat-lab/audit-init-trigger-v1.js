#!/usr/bin/env node
'use strict';
// Read-only source-of-truth trace of original munch vendor init property/boot
// triggers for all previously inventoried insmod/modprobe commands.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..');
const abs=x=>path.join(root,x);
const base=abs('logs/vintf/unpacked/munch-vendor');
const input=abs('logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json');
const reportR='logs/compat-lab/kernel/init-module-trigger-context-v1.json';
const reportM='logs/compat-lab/kernel/init-module-trigger-context-v1.md';
function check(x,msg){if(!x)throw Error(msg);}
check(fs.existsSync(input),'Missing module preflight');
check(!fs.existsSync(abs(reportR))&&!fs.existsSync(abs(reportM)),'Refusing overwrite of report');
const source=JSON.parse(fs.readFileSync(input,'utf8'));
check(source.status==='READ_ONLY_INIT_MODULE_COMPATIBILITY_BLOCKED'&&source.stats.initCommands===28,
 'Wrong module reconciliation provenance');
const rcMap={};
for(const row of source.rows){
 const src=path.resolve(base,row.file);
 check(src.startsWith(base+path.sep)&&fs.existsSync(src),'Missing or out-of-scope init file: '+row.file);
 if(!rcMap[row.file]){
  const raw=fs.readFileSync(src,'utf8');
  rcMap[row.file]={
   raw,lines:raw.split(/\r?\n/),
   sha256:crypto.createHash('sha256').update(raw).digest('hex')
  };
 }
}
const cases=[];
for(const row of source.rows){
 const f=rcMap[row.file],lines=f.lines;
 check(lines[row.line-1]?.trim()===row.command,
  'Source init command differs from prior audit: '+row.file+':'+row.line);
 let head=null,headLine=0;
 for(let i=row.line-2;i>=0;i--){
  const txt=lines[i];
  if(!txt||/^\s*#/.test(txt))continue;
  if(/^\s/.test(txt))continue;
  if(/^(on |service )/.test(txt)){head=txt.trim();headLine=i+1;break;}
  // At top-level, a new unrelated command would make context ambiguous.
 }
 check(head!==null,'No init trigger context: '+row.file+':'+row.line);
 let phase='OTHER';
 if(head.startsWith('on property:'))phase='PROPERTY_CONDITIONAL';
 else if(head==='on early-init')phase='EARLY_INIT';
 else if(head==='on boot')phase='BOOT';
 else if(head.startsWith('on post-fs'))phase='POST_FS';
 else if(head.startsWith('on init'))phase='INIT';
 else if(head.startsWith('on early-fs'))phase='EARLY_FS';
 else if(head.startsWith('on '))phase='OTHER_ACTION';
 else if(head.startsWith('service '))phase='SERVICE';
 const flags=[];
 if(phase==='EARLY_INIT')flags.push('BOOT_PATH_EARLY_HIGH_PRIORITY');
 if(phase==='BOOT')flags.push('BOOT_ACTION');
 if(phase==='POST_FS'||phase==='INIT'||phase==='EARLY_FS')flags.push('BOOT_PHASE_ACTION');
 if(phase==='PROPERTY_CONDITIONAL')flags.push('MAY_FIRE_WHEN_PROPERTY_IS_SET_EVEN_DURING_BOOT');
 if(row.assessments.some(a=>a.risk==='ORIGINAL_KO_ABI_MISMATCH'))flags.push('LEGACY_KO_ABI_MISMATCH');
 if(row.assessments.some(a=>a.risk==='CANNOT_UNLOAD_BUILTIN_DRIVER'))flags.push('BUILTIN_UNLOAD_INCOMPATIBILITY');
 if(row.assessments.some(a=>a.risk==='BUILTIN_MODULE_PARAMETERS_REQUIRE_INIT_REVIEW'))flags.push('BUILTIN_PARAMETERS_INIT_REVIEW');
 cases.push({
  file:row.file,commandLine:row.line,
  triggerLine:headLine,trigger:head,phase,
  modules:row.assessments.map(a=>a.name),
  command:row.command,riskFlags:flags
 });
}
const counts={};
for(const x of cases)counts[x.phase]=(counts[x.phase]||0)+1;
const audit={
 status:'READ_ONLY_VENDOR_INIT_TRIGGER_RECONCILIATION',
 sourceVendorRoot:'logs/vintf/unpacked/munch-vendor',
 originalFileHashes:Object.fromEntries(Object.entries(rcMap).map(([k,v])=>[k,v.sha256])),
 initCommandCount:cases.length,triggerPhaseCounts:counts,cases,
 priorities:[
  'EARLY_INIT audio module chain should be reconciled before focusing only on performance RMNET property toggles.',
  'BOOT rmnet_ctl/core actions may run during boot despite kernel builtin options; check actual vendor modprobe exit behavior.',
  'PROPERTY_CONDITIONAL performance RMNET actions can also fire during startup if trigger properties are set; not safe to classify as late-only.',
  'POST_FS fingerprint and SLA module actions still reference original stock 4.19.157 modules; presence of kernel builtin flags is not runtime proof.'
 ],
 limitations:['Read-only conditional trigger grouping; no full init action dependency or crash inference',
  'No Android17 device boot to validate service timing, module support, or SELinux'],
 sourceOrPhoneModified:false,notFlashable:true
};
check(cases.length===28,'Unexpected trigger count');
fs.writeFileSync(abs(reportR),JSON.stringify(audit,null,2)+'\n','utf8');
const md=[
 '# Vendor module init action trigger contexts',
 '',
 '**READ ONLY. Not proof of successful boot or guaranteed bootloop.**',
 '',
 ...Object.entries(counts).map(([p,n])=>'- '+p+': **'+n+'** commands'),
 '',
 '| File: command line | trigger | modules | risk flag |',
 '|---|---|---|---|',
 ...cases.map(x=>'| '+x.file+':'+x.commandLine+' | '+x.trigger+
 ' | '+x.modules.join(', ')+' | '+x.riskFlags.join(', ')+' |'),
 '',
 '## Boot compatibility implications',
 ...audit.priorities.map(x=>'- '+x),
 '',
 'No init.rc or driver was modified. Source file hashes and exact line numbers are recorded in JSON.'
];
fs.writeFileSync(abs(reportM),md.join('\n')+'\n','utf8');
console.log(JSON.stringify({status:audit.status,counts,report:reportR},null,2));
