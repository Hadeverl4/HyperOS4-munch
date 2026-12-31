#!/usr/bin/env node
'use strict';
// Differential diagnostics for prebuilt SELinux CIL files. NOT Android CTS compliance.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const files=[
 ['stock','logs/compat-lab/baseline-stock-munch-3_11/selinux/strict.stderr.log'],
 ['donor-stock','logs/compat-lab/stock-munch-mapping-3_11/selinux/strict.stderr.log'],
 ['donor-ki','logs/compat-lab/debian-3_11/selinux/strict.stderr.log']
];
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function parse([label,file]){
 const input=fs.readFileSync(path.join(root,file));
 const blocks=input.toString('utf8').split(/(?=^neverallow check failed at )/m)
   .filter(b=>b.startsWith('neverallow check failed at '));
 if(blocks.length<50)throw Error('Missing strict neverallow diagnostics in '+label);
 const rules=new Map(),origins={},examples=new Map();
 for(const [i,block] of blocks.entries()){
  const match=block.match(/^\s+(\(neverallow .+\))$/m);
  if(!match)throw Error('Cannot parse rule in block '+i+' '+label);
  const expression=match[1];
  const origin=(block.match(/^neverallow check failed at ([^:\n]+):/m)||[])[1]||'unknown';
  const group=origin.includes('/target_vendor/')?'Legacy vendor versioned public policy':
    origin.includes('/donor_system/')?'Android17 platform':
    origin.includes('/stock_system/')?'Stock Android14 platform':
    origin.includes('/donor_ext/')?'Android17 system_ext':
    origin.includes('/donor_product/')?'Android17 product':
    origin.includes('/stock_ext/')?'Stock system_ext':
    origin.includes('/stock_product/')?'Stock product':origin;
  rules.set(expression,(rules.get(expression)||0)+1);
  origins[group]=(origins[group]||0)+1;
  if(!examples.has(expression))examples.set(expression,{rule:expression,source:group,
     allows:[...block.matchAll(/^\s+(\(allow .+\))$/gm)].map(m=>m[1]).slice(0,3),
     firstSource:(block.match(/from ([^:\n]+):\d+/)||[])[1]||null});
 }
 return {label,file,sha256:sha(input),total:blocks.length,unique:rules.size,origins,rules,examples};
}
function delta(a,b){
 const left=new Set(a.rules.keys()),right=new Set(b.rules.keys());
 const onlyInTest=[...right].filter(x=>!left.has(x));
 const onlyInBaseline=[...left].filter(x=>!right.has(x));
 const shared=[...right].filter(x=>left.has(x));
 const introduced=onlyInTest.map(x=>({
  ...b.examples.get(x),blocks:b.rules.get(x)}))
   .sort((a,b)=>b.blocks-a.blocks);
 const origin={};
 for(const item of introduced)origin[item.source]=(origin[item.source]||0)+item.blocks;
 return {against:a.label,test:b.label,
  sharedUniqueRules:shared.length,
  uniqueRulesOnlyInTest:onlyInTest.length,
  uniqueRulesOnlyInBaseline:onlyInBaseline.length,
  compilerBlocksOnTestOnlyRules:introduced.reduce((s,x)=>s+x.blocks,0),
  compilerBlocksOnBaselineOnlyRules:onlyInBaseline.reduce((s,x)=>s+a.rules.get(x),0),
  originForTestOnlyRules:origin,
  sampleTestOnlyRules:introduced.slice(0,40)};
}
const r=files.map(parse);
if(r[0].total!==203||r[1].total!==314||r[2].total!==316)
 throw Error('Unexpected compiler diagnostic counts; update source analysis');
const d1=delta(r[0],r[1]),d2=delta(r[0],r[2]),d3=delta(r[1],r[2]);
const out={
 status:'HOST_PREBUILT_SELINUX_DIAGNOSTIC_ONLY',
 testMethod:'secilc 3.11 strict -m -M true -G -c 30 on combined prebuilt partition CIL',
 runs:r.map(({rules,examples,...item})=>item),
 comparisons:[d1,d2,d3],
 importantLimitations:[
  'Original stock munch policy triggers 203 strict diagnostics in this ad hoc compilation, so raw strict diagnostic count is not an authoritative Android security compliance metric.',
  'Exact CIL neverallow expression comparisons cannot account for changed base_typeattr numbering or source-attribute mapping between Android14 and Android17.',
  'AOSP may use -N during certain final Treble combined policy linking workflows, while neverallow compliance requires separate source/build and CTS validation.',
  'Never bypass SELinux enforcing or remove neverallow rules as a product workaround.'
 ],
 aospReferences:[
  'https://android.googlesource.com/platform/system/sepolicy/+/refs/heads/main/Android.bp',
  'https://android.googlesource.com/platform/system/sepolicy/+/refs/heads/main/build/soong/policy.go'
 ]
};
const folder=path.join(root,'logs','compat-lab');
fs.writeFileSync(path.join(folder,'selinux-baseline-differential.json'),JSON.stringify(out,null,2)+'\n');
const md=[
 '# SELinux strict diagnostic comparison against original munch stock',
 '',
 '**A host diagnostic, NOT a build/CTS neverallow security PASS or FAIL.**',
 '',
 '| CIL mixture | Strict diagnostic blocks | Unique exact neverallow expressions |',
 '|---|---:|---:|',
 ...r.map(x=>'| '+x.label+' | '+x.total+' | '+x.unique+' |'),
 '',
 '| Comparison | Shared exact unique rules | Test-only unique rules | Diagnostic blocks on test-only rules |',
 '|---|---:|---:|---:|',
 ...[d1,d2].map(x=>'| '+x.test+' vs '+x.against+' | '+x.sharedUniqueRules+' | '+x.uniqueRulesOnlyInTest+' | '+x.compilerBlocksOnTestOnlyRules+' |'),
 '',
 '## Interpretation',
 '',
 '- Stock munch itself triggers 203 strict diagnostics when its prebuilt CIL is compiled with our ad hoc strict settings.',
 '- The 314/316 totals in Android17 mixed combinations therefore cannot all be labeled as new port-specific vulnerabilities.',
 '- AOSP build policy may select secilc -N when linking cross-version Treble policies, with separate source-policy neverallow checks; the optional -N pass here is not a security or boot PASS.',
 '- The exact-expression difference below is conservative and affected by type attribute renaming across platform levels.',
 '',
 '## Only-in-test neverallow expression origin (vs native munch control)',
 ''];
for(const d of [d1,d2]){
 md.push('### '+d.test);
 for(const [k,v] of Object.entries(d.originForTestOnlyRules))md.push('- '+k+': '+v+' blocks');
 md.push('');
 md.push('| Expression | Blocks | Origin |',
         '|---|---:|---|');
 for(const x of d.sampleTestOnlyRules.slice(0,16))
   md.push('| '+x.rule.replaceAll('|','/')+' | '+x.blocks+' | '+x.source+' |');
 md.push('');
}
md.push('## Next required verification','',
 '- Use full AOSP source-policy checks and CTS neverallow analysis instead of interpreting the prebuilt strict compiler as an official check.',
 '- Keep isolated compiler and original CIL provenance for reproducible research.',
 '- Obtain AOSP checkvintf separately and verify VINTF/HAL/kernel; this is not checked by secilc.',
 '',
 '## Sources',...out.aospReferences.map(s=>'- '+s),'');
fs.writeFileSync(path.join(folder,'selinux-baseline-differential.md'),md.join('\n'));
console.log(JSON.stringify({totals:r.map(x=>[x.label,x.total]),stockDelta:d1.uniqueRulesOnlyInTest,kiDelta:d2.uniqueRulesOnlyInTest,
 stockOnlyDiagnosticBlocks:d1.compilerBlocksOnTestOnlyRules,kiOnlyDiagnosticBlocks:d2.compilerBlocksOnTestOnlyRules}));
