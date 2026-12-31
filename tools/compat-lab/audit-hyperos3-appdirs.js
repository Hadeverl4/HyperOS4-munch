#!/usr/bin/env node
'use strict';
// Read-only APK-container directory audit. This is NOT package-ID/signature validation.
const fs = require('fs');
const path = require('path');
const cp = require('child_process');

const root = path.resolve(__dirname, '../../work/compat-lab/hyperos3-ref');
const reportBase = path.resolve(__dirname, '../../logs/compat-lab/hyperos3-china-eu-appdirs-v2');
const source = (side, p) => path.join(root, side === 'china' ? `china/${p}.img` : `eu/partitions/${p}_a.img`);
for (const side of ['china', 'eu'])
  for (const part of ['system', 'system_ext', 'product'])
    if (!fs.existsSync(source(side, part))) throw Error('Missing source: ' + source(side, part));
if (fs.existsSync(reportBase+'.json') || fs.existsSync(reportBase+'.md'))
  throw Error('Report v2 already exists. Refusing overwrite.');

const sh = `set -eu
for side in china eu; do
  for part in system system_ext product; do
    if [ "$side" = china ]; then img="/ref/china/$part.img"; else img="/ref/eu/partitions/$part"_a.img; fi
    for d in app priv-app data-app; do
      printf 'AUDIT_BEGIN|%s|%s|%s\\n' "$side" "$part" "$d"
      if [ "$part" = system ]; then dpath="/system/$d"; else dpath="/$d"; fi
      if ! dump.erofs --ls --path="$dpath" "$img" 2>/dev/null; then
        echo 'AUDIT_DIRECTORY_MISSING'
      fi
      echo AUDIT_END
    done
  done
done`;
const result = cp.spawnSync('docker', ['run', '--rm', '-v', root+':/ref:ro',
  'hyperos4-erofs:local', 'sh', '-lc', sh], {encoding:'utf8', maxBuffer:16*1024*1024, timeout:180000});
if (result.error || result.status !== 0)
  throw Error('Docker EROFS audit failed: '+(result.error?.message||result.stderr||result.status));
const data = {}, parts = ['system','system_ext','product'], dirs = ['app','priv-app','data-app'];
for (const side of ['china','eu']) { data[side] = {}; for (const part of parts) { data[side][part] = {}; for (const d of dirs) data[side][part][d] = null; } }
let current = null;
for (const line of result.stdout.split(/\r?\n/)) {
  const m = line.match(/^AUDIT_BEGIN\|(china|eu)\|(system|system_ext|product)\|(app|priv-app|data-app)$/);
  if (m) {current = {side:m[1], part:m[2], dir:m[3], entries:[]}; continue;}
  if (line === 'AUDIT_END') {
    if (!current) throw Error('Unbalanced AUDIT_END');
    data[current.side][current.part][current.dir] = current.entries.sort();
    current = null; continue;
  }
  if (!current) continue;
  if (line === 'AUDIT_DIRECTORY_MISSING') continue;
  const row = line.match(/^\s*\d+\s+\d+\s+(.+?)\s*$/);
  if (row && !['.','..'].includes(row[1])) current.entries.push(row[1]);
}
if (current) throw Error('Unclosed section');
for (const side of ['china','eu'])
 for (const part of parts)
  for (const dir of dirs)
   if (data[side][part][dir] === null) throw Error('Missing directory section: '+[side,part,dir]);

const comparisons = [];
for (const part of parts) for (const dir of dirs) {
  const cn=data.china[part][dir], eu=data.eu[part][dir], a=new Set(cn), b=new Set(eu);
  comparisons.push({partition:part, directory:dir, chinaCount:cn.length, euCount:eu.length,
    common:cn.filter(x=>b.has(x)).length,
    chinaOnly:cn.filter(x=>!b.has(x)), euOnly:eu.filter(x=>!a.has(x))});
}
const counts = {china:0, eu:0, chinaOnly:0, euOnly:0};
for (const c of comparisons) {
 counts.china+=c.chinaCount; counts.eu+=c.euCount;
 counts.chinaOnly+=c.chinaOnly.length; counts.euOnly+=c.euOnly.length;
}
const output={status:'OFFLINE_DIRECTORY_COMPARISON_ONLY',note:'Directory names are not APK IDs or proof of safe deletion; no actual APK contents, permissions, signatures, or locale values compared.',source:{china:'hyperos3-ref/china/{system,system_ext,product}.img',eu:'hyperos3-ref/eu/partitions/{system_a,system_ext_a,product_a}.img'},counts,comparisons};
const lines=['# HyperOS3 China versus Xiaomi.eu — APK container directory comparison',
  '', '**Corrected v2:** v1 missed the nested /system/{app,priv-app} path and is superseded by this report.',
  '', '**Read-only, directory-level evidence only.** Entries are directory names, NOT verified Android package identities.',
  'Do not delete or replace apps based on this report. Source images unchanged.',
  '', `Total entries in selected app directories: China **${counts.china}**, EU **${counts.eu}**; China-only **${counts.chinaOnly}**, EU-only **${counts.euOnly}** (directory-name differences, not verified app changes).`,
  '', '| Partition / directory | China | EU | China-only | EU-only |',
  '|---|---:|---:|---:|---:|',
  ...comparisons.map(c=>`| ${c.partition}/${c.directory} | ${c.chinaCount} | ${c.euCount} | ${c.chinaOnly.length} | ${c.euOnly.length} |`),
  '', '## Directory-name differences'];
for (const c of comparisons) {
 lines.push('', `### ${c.partition}/${c.directory}`, 
   'China-only: '+(c.chinaOnly.join(', ')||'(none)'),
   'EU-only: '+(c.euOnly.join(', ')||'(none)'));
}
lines.push('', '## Next validation',
  'Read package manifest identifiers, APK signatures, permission XML, sharedUserId, locale resources and GMS dependencies from the exact matching images before designing any HyperOS4 changes.',
  'No image built, no deletion, no change to phone. Existing ROM QA release blockers remain.', '');
fs.writeFileSync(reportBase+'.json', JSON.stringify(output,null,2)+'\n','utf8');
fs.writeFileSync(reportBase+'.md', lines.join('\n'),'utf8');
console.log(JSON.stringify({counts, comparisons:comparisons.map(c=>({partition:c.partition, dir:c.directory, china:c.chinaCount,eu:c.euCount,chinaOnly:c.chinaOnly.length,euOnly:c.euOnly.length})), reportBase},null,2));
