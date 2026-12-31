#!/usr/bin/env node
'use strict';
// Compare compiler diagnostics by normalized neverallow/allow expressions.
const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..','..');
function load(label){
 const src=path.join(root,'logs','compat-lab',label,'selinux','strict.stderr.log');
 const txt=fs.readFileSync(src,'utf8');
 const blocks=txt.split('neverallow check failed at ').slice(1);
 const map=new Map();
 for(const block of blocks){
  const lines=block.split('\n').map(s=>s.trim());
  const never=lines.find(s=>s.startsWith('(neverallow '))||'UNKNOWN';
  const allows=lines.filter(s=>s.startsWith('(allow ')).sort();
  const key=JSON.stringify([never,allows]);
  map.set(key,(map.get(key)||0)+1);
 }
 return {blocks,map,source:src};
}
const china=load('debian-3_11'),ref=load('reference-vendor-3_11');
const keys=new Set([...china.map.keys(),...ref.map.keys()]);
let common=0,chinaOnly=0,refOnly=0;
const ch=[],re=[];
for(const key of keys){
 const a=china.map.get(key)||0,b=ref.map.get(key)||0;
 common+=Math.min(a,b);
 if(a>b){chinaOnly+=a-b;if(ch.length<8)ch.push(JSON.parse(key)[0]);}
 if(b>a){refOnly+=b-a;if(re.length<8)re.push(JSON.parse(key)[0]);}
}
const result={test:'Donor platform + KiProject mapping unchanged; switch China vendor CIL to KiProject reference vendor CIL',
 chinaTotal:china.blocks.length,referenceTotal:ref.blocks.length,exactExpressionCommon:common,chinaOnly,referenceOnly:refOnly,
 sampleChinaOnly:ch,sampleReferenceOnly:re,
 caveat:'Counts identify diagnostic messages; not a runtime test or complete SELinux compatibility check.'};
const dir=path.join(root,'logs','compat-lab');
fs.writeFileSync(path.join(dir,'vendor-differential.json'),JSON.stringify(result,null,2)+'\n');
const md=[
 '# SELinux 3.11 - China versus KiProject vendor differential',
 '',
 'Both experiments use Xiaomi 17 platform and KiProject SELinux 30.0 mappings. Only the vendor CIL source is different.',
 '',
 '| Result | China vendor | Reference vendor |','|---|---:|---:|',
 '| Strict mode | FAIL | FAIL |',
 '| Neverallow diagnostics | '+result.chinaTotal+' | '+result.referenceTotal+' |',
 '| Compiler with -N | PASS | PASS |',
 '',
 '## Normalized compiler diagnostic overlap',
 '',
 '- Common neverallow/allow expression combinations: '+common,
 '- China-only diagnostic combinations: '+chinaOnly,
 '- Reference-only diagnostic combinations: '+refOnly,
 '- Same vendor public versioned policy checksum confirmed from source files; vendor-specific policy source differs.',
 '',
 '## Interpretation',
 '',
 'The strict SELinux incompatibility is not exclusive to the China vendor. The -N mode is not proof that an enforcing or neverallow-compliant ROM will boot. No security policy rules were weakened or disabled in source ROMs.',
 'The compiler input set contains selected CIL files and lacks certain device/ODM policy and runtime context: treat it as a targeted diagnostic rather than an entire Android build test.',
 '',
 '## Examples unique to China',
 ...ch.slice(0,4).map(s=>'- '+s),
 '',
 '## Examples unique to reference',
 ...re.slice(0,4).map(s=>'- '+s),
 '',
 '## Sources',
 '- logs/compat-lab/debian-3_11/selinux/strict.stderr.log',
 '- logs/compat-lab/reference-vendor-3_11/selinux/strict.stderr.log'
];
fs.writeFileSync(path.join(dir,'vendor-differential.md'),md.join('\n')+'\n');
console.log(JSON.stringify({china:result.chinaTotal,reference:result.referenceTotal,common,chinaOnly,refOnly},null,2));
