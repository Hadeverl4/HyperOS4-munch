#!/usr/bin/env node
'use strict';
// Compare 2 strict selinux compiler diagnostics, never modifying source policies.
const fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'..','..');
const log=n=>path.join(root,'logs','compat-lab',n,'selinux','strict.stderr.log');
function read(n){
 const text=fs.readFileSync(log(n),'utf8'),blocks=text.split('neverallow check failed at ').slice(1);
 const ids=new Map();
 for(const b of blocks){
  const lines=b.split('\n').map(s=>s.trim());
  const rule=lines.find(s=>s.startsWith('(neverallow '))||'UNKNOWN';
  const allows=lines.filter(s=>s.startsWith('(allow ')).sort();
  const key=JSON.stringify([rule,allows]);
  ids.set(key,(ids.get(key)||0)+1);
 }
 return {name:n,blocks:blocks.length,ids};
}
const stock=read('stock-munch-mapping-3_11'),ki=read('debian-3_11');
let common=0,onlyStock=0,onlyKi=0;const examples={stock:[],ki:[]};
for(const key of new Set([...stock.ids.keys(),...ki.ids.keys()])){
 const a=stock.ids.get(key)||0,b=ki.ids.get(key)||0;
 common+=Math.min(a,b);
 if(a>b){onlyStock+=a-b;if(examples.stock.length<10)examples.stock.push(JSON.parse(key)[0]);}
 if(b>a){onlyKi+=b-a;if(examples.ki.length<10)examples.ki.push(JSON.parse(key)[0]);}
}
const outcome={
 staticHostLab:'Android17 Xiaomi17 platform + China munch vendor, only mapping30 source changes',
 strictCompiler:'secilc 3.11',stock:{strict:'FAIL',neverallowBlocks:stock.blocks,runtimeLikeNoNeverallow:'PASS'},
 kiProject:{strict:'FAIL',neverallowBlocks:ki.blocks,runtimeLikeNoNeverallow:'PASS'},
 matchingSemanticCompilerDiagnostics:common,onlyStock,onlyKi,examples,
 limits:'No enforcement/neverallow compliance or boot proof; precompiled init/ODM security context and kernel config missing.'
};
const dir=path.join(root,'logs','compat-lab');
fs.writeFileSync(path.join(dir,'mapping30-compiler-comparison.json'),JSON.stringify(outcome,null,2)+'\n');
const md=['# SELinux30 stock munch vs KiProject mappings on Xiaomi17 Android17 platform','',
 'Both use the same donor platform and munch China vendor CIL sources. Only mappings from system/system_ext/product differ.',
 '',
 '| Test | Stock munch 30.0 mappings | KiProject modified 30.0 mappings |',
 '|---|---:|---:|',
 '| Strict secilc3.11 | FAIL | FAIL |',
 '| Number of neverallow diagnostics | '+stock.blocks+' | '+ki.blocks+' |',
 '| Linker with -N (neverallow verification disabled) | PASS | PASS |',
 '',
 '- Common normalized compiler diagnostics: '+common,
 '- Stock-only diagnostics: '+onlyStock,
 '- KiProject-only diagnostics: '+onlyKi,
 '',
 '## Examples unique to stock',
 ...examples.stock.slice(0,7).map(x=>'- '+x),
 '',
 '## Examples unique to KiProject',
 ...examples.ki.slice(0,7).map(x=>'- '+x),
 '',
 '## Interpretation',
 'Neither source resolves strict neverallow failures, and -N only verifies that a binary can be linked without neverallow checks. Different typeattribute mapping declarations can affect both security and functionality; choose mappings only after complete policy review.',
 '',
 'No ROM image/phone changed. This is a nonflashable offline test.'
 ];
fs.writeFileSync(path.join(dir,'mapping30-compiler-comparison.md'),md.join('\n')+'\n');
console.log(JSON.stringify({stock:stock.blocks,kiProject:ki.blocks,common,onlyStock,onlyKi}));
