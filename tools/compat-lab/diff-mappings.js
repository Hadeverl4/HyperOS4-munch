#!/usr/bin/env node
'use strict';
// READ-ONLY CIL delta between original munch and KiProject modified version.
// Produces research diagnostics, not a patch to apply to the ROM.
const fs=require('fs'),path=require('path'),cp=require('child_process'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const list=[
 {name:'system',a:'logs/vintf/unpacked/munch-system/system/etc/selinux/mapping/30.0.cil',b:'logs/reference-ki/unpacked/ki-system/system/etc/selinux/mapping/30.0.cil'},
 {name:'system_ext',a:'logs/vintf/unpacked/munch-system_ext/etc/selinux/mapping/30.0.cil',b:'logs/reference-ki/unpacked/ki-system_ext/etc/selinux/mapping/30.0.cil'},
 {name:'product',a:'logs/vintf/unpacked/munch-product/etc/selinux/mapping/30.0.cil',b:'logs/reference-ki/unpacked/ki-product/etc/selinux/mapping/30.0.cil'}
];
const reportDir=path.join(root,'logs','compat-lab');
const fmt=p=>p.replaceAll('\\','/');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const combined=[];
const summary=[];
for(const e of list){
 const a=path.join(root,e.a),b=path.join(root,e.b);
 if(!fs.existsSync(a)||!fs.existsSync(b))throw Error('Missing source '+e.name);
 const diff=cp.spawnSync('git',['diff','--no-index','--unified=2','--',a,b],{encoding:'utf8',maxBuffer:2000000});
 if(diff.error||![0,1].includes(diff.status))throw Error('Git diff unexpected: '+e.name);
 const lines=diff.stdout.split(/\r?\n/);
 const adds=lines.filter(x=>x.startsWith('+')&&!x.startsWith('+++')).length;
 const dels=lines.filter(x=>x.startsWith('-')&&!x.startsWith('---')).length;
 summary.push({partition:e.name,stockSHA256:sha(a),referenceSHA256:sha(b),addedLines:adds,removedLines:dels,files:[fmt(e.a),fmt(e.b)]});
 combined.push('### '+e.name+' CIL original munch vs KiProject\n',diff.stdout);
}
const md=[
 '# Munch stock versus KiProject: SELinux 30.0 mapping delta',
 '',
 'Read-only diff of original munch China HyperOS1 (Android14) platform mapping and modified KiProject Android17 reference mappings. This is NOT a deployable security-policy patch.',
 '',
 '| Source | Stock vs KiProject SHA256 same? | Lines added | Lines removed |',
 '|---|---|---:|---:|',
 ...summary.map(x=>'| '+x.partition+' | '+(x.stockSHA256===x.referenceSHA256?'YES':'NO')+' | '+x.addedLines+' | '+x.removedLines+' |'),
 '',
 'The KiProject reference adds public type aliases and compatibility attributes. These differences may help with type resolution, but strict neverallow checks still fail (316 errors) for both vendor variants.',
 'Do not blindly replay this diff against pudding: platform and system_ext/product policy differ. Inspect declarations and run full policy compilation with kernel/ODM context.',
 '',
 'Sources: logs/vintf/unpacked/munch-system*, logs/reference-ki/unpacked/ki-system*.',
 'Patch text is a research comparison only and is not a tool-executable installer.'
];
fs.writeFileSync(path.join(reportDir,'mapping30-delta.md'),md.join('\n')+'\n');
fs.writeFileSync(path.join(reportDir,'mapping30-delta.json'),JSON.stringify(summary,null,2)+'\n');
fs.writeFileSync(path.join(reportDir,'mapping30-delta.diff'),combined.join('\n'));
console.log(JSON.stringify(summary.map(x=>({partition:x.partition,added:x.addedLines,deleted:x.removedLines}))));
