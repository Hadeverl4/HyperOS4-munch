#!/usr/bin/env node
'use strict';
// Parse compiler diagnostics only. No firmware or policy files modified.
const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..','..'),input=path.join(root,'logs','compat-lab','debian-3_11','selinux','strict.stderr.log');
const txt=fs.readFileSync(input,'utf8');
const blocks=txt.split(/(?=^neverallow check failed at )/m).filter(x=>x.startsWith('neverallow check failed at '));
const tallies={byNeverallowOrigin:{},byAllowOrigin:{},byAllowTeSource:{},byNeverallowExpr:{},examples:[]};
const add=(obj,k)=>obj[k]=(obj[k]||0)+1;
for(const b of blocks){
 const origin=(b.match(/^neverallow check failed at ([^:\n]+):\d+/m)||[])[1]||'unknown';
 add(tallies.byNeverallowOrigin,origin.replace('/src/',''));
 const expr=(b.match(/^  \(neverallow ([^ ]+) ([^ ]+) \(([^ ]+)/m)||[]);
 if(expr.length){
  add(tallies.byNeverallowExpr,expr[1]+' -> '+expr[2]+' / '+expr[3]);
 }
 const origins=[...b.matchAll(/^\s+allow at ([^:\n]+):\d+(?: from ([^:\n]+):\d+)?/gm)];
 for(const m of origins){
  add(tallies.byAllowOrigin,m[1].replace('/src/',''));
  if(m[2])add(tallies.byAllowTeSource,m[2]);
 }
 if(tallies.examples.length<12) tallies.examples.push({neverallowOrigin:origin,expression:expr[0]||'',allowExamples:origins.slice(0,2).map(x=>x[2]||x[1])});
}
const sorted=obj=>Object.entries(obj).sort((a,b)=>b[1]-a[1]);
const data={
 source:path.relative(root,input).replaceAll('\\','/'),
 totalNeverallowConflicts:blocks.length,
 uniqueNeverallowExpressions:Object.keys(tallies.byNeverallowExpr).length,
 byNeverallowOrigin:sorted(tallies.byNeverallowOrigin),
 byAllowOrigin:sorted(tallies.byAllowOrigin),
 topAllowPolicySources:sorted(tallies.byAllowTeSource).slice(0,25),
 topNeverallowExpressions:sorted(tallies.byNeverallowExpr).slice(0,25),
 examples:tallies.examples,
 note:'A count of compiler diagnostic blocks, not a count of independently unsafe behaviors. Do not bypass neverallow checks.'
};
const p=path.join(root,'logs','compat-lab','neverallow-triage.json');fs.writeFileSync(p,JSON.stringify(data,null,2)+'\n','utf8');
console.log(JSON.stringify(data,null,2));
