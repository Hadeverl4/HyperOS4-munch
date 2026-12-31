#!/usr/bin/env node
'use strict';
/**
 * Portable independent, byte-for-byte verifier for existing SELinux mapping v4.
 * Derives the exact Python stage-patchset-selinux-v4.py --verify recipe.
 * Source-only: never recompiles policy, never changes CIL or weakens enforcing.
 */
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..');
const at=p=>path.join(root,p), read=p=>fs.readFileSync(at(p));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const json=p=>JSON.parse(read(p).toString('utf8'));
const requireTrue=(condition,why)=>{if(!condition)throw Error('Portable SELinux V4 verification failed: '+why)};
const v2='work/compat-lab/patchset-v2',v4='work/compat-lab/patchset-v4-selinux';
const donor='work/compat-lab/donor-system-full/system/etc/selinux/mapping/34.0.cil';
const target='system/etc/selinux/mapping/30.0.cil';
const copies=[
 'system/etc/selinux/mapping/30.0.compat.cil',
 'system_ext/etc/selinux/mapping/30.0.cil',
 'system_ext/etc/selinux/mapping/30.0.compat.cil',
 'product/etc/selinux/mapping/30.0.cil'
];
function parsedSets(text,suffix) {
 const result=new Map(),re=/\(typeattributeset\s+(\S+)\s+\(([^()]*)\)\)/g;
 for(const m of text.matchAll(re)) {
  if(!m[1].endsWith(suffix))continue;
  const base=m[1].slice(0,-suffix.length);
  const existing=result.get(base)||new Set();
  for(const tok of m[2].trim().split(/\s+/).filter(Boolean))existing.add(tok);
  result.set(base,existing);
 }
 return result;
}
const manifestV2=json(v2+'/manifest.json'),manifestV4=json(v4+'/manifest.json');
requireTrue(manifestV2.status==='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH'
 &&manifestV4.status==='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH'
 &&manifestV4.doNotDeploy===true
 &&manifestV4.files.length===5,'not-flashable manifest status');
const pin=new Map(manifestV2.files.map(x=>[x.path,x]));
requireTrue(pin.size===manifestV2.files.length,'manifestV2 duplicate names');
const original=read(v2+'/'+target);
requireTrue(sha(original)===pin.get(target)?.sha256,'original KiProject 30.0 mapping SHA');
requireTrue(!original.includes(13)&&original.at(-1)===10,'source mapping line endings');
const donor34=read(donor);
requireTrue(sha(donor34)===manifestV4.donorOfficial34MappingSha256,'donor 34 mapping source checksum');
const ref=parsedSets(donor34.toString('utf8'),'_34_0');
const candidate=parsedSets(original.toString('utf8'),'_30_0');
const additions=new Map();
for(const base of [...ref.keys()].sort()){
 if(!candidate.has(base))continue;
 const missing=[...ref.get(base)].filter(n=>n!==base&&!candidate.get(base).has(n)).sort();
 if(missing.length)additions.set(base,missing);
}
requireTrue(additions.size>0,'no split additions');
const appended=';; munch port: types the donor official 34.0 mapping lists as split from these Android 14 types\n'
 + [...additions].map(([base,values])=>'(typeattributeset '+base+'_30_0 ('+values.join(' ')+'))\n').join('');
const expected=[
 [target,Buffer.concat([original,Buffer.from(appended,'utf8')])],
 ...copies.map(name=>{
  const content=read(v2+'/'+name);
  requireTrue(sha(content)===pin.get(name)?.sha256,'source copy SHA '+name);
  return [name,content];
 })
];
const rows=new Map(manifestV4.files.map(x=>[x.path,x]));
requireTrue(rows.size===5,'duplicate V4 manifest paths');
for(const [name,data] of expected){
 const row=rows.get(name);
 requireTrue(!!row && row.sha256===sha(data)
  &&read(v4+'/'+name).equals(data)
  &&row.bytes===data.length,'derived/manifest/output bytes differ '+name);
}
const result=Object.fromEntries(additions);
requireTrue(JSON.stringify(Object.keys(result).sort())===JSON.stringify(Object.keys(manifestV4.addedSplitTypes).sort()),'added type base sets differ');
for(const [key,values] of additions)
 requireTrue(JSON.stringify(values)===JSON.stringify(manifestV4.addedSplitTypes[key]),'added split values differ '+key);
requireTrue(manifestV4.notVerified.some(x=>x.includes('CTS neverallow')),'neverallow runtime unresolved disclaimer');
console.log('PASS_PORTABLE_SOURCE_ONLY: SELinux 30.0 mapping v4 5 files byte-exact rederived from SHA256-pinned v2 and donor 34, '+additions.size+' split groups; NOT FLASHABLE / NOT CTS.');
