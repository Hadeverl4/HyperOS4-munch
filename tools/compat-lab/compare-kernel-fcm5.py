#!/usr/bin/env python3
"""Offline CONFIG_IKCONFIG ↔ framework FCM kernel comparison.

Implements basic AOSP-documented XML kernel <condition>/<config> semantics;
NOT a replacement for libvintf/checkvintf. Never alters source firmware.
"""
import argparse
import collections
import hashlib
import json
import pathlib
import re
import xml.etree.ElementTree as ET

def hash_file(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def read_config(p):
    values={}
    for num,line in enumerate(pathlib.Path(p).read_text('utf-8').splitlines(),1):
        match=re.fullmatch(r'(CONFIG_[A-Za-z0-9_]+)=(.*)',line)
        unset=re.fullmatch(r'# (CONFIG_[A-Za-z0-9_]+) is not set',line)
        if match:
            key,raw=match.groups()
            if key in values: raise ValueError(f'Duplicate {key} at line {num}')
            if raw.startswith('"') and raw.endswith('"'):
                try: raw=json.loads(raw)
                except json.JSONDecodeError: raw=raw[1:-1]
            values[key]=str(raw)
        elif unset:
            key=unset.group(1)
            if key in values:raise ValueError(f'Duplicate {key} at line {num}')
            values[key]='n'
    return values

def parse_integer(v):
    if re.fullmatch(r'[+-]?0[xX][0-9a-fA-F]+',v):
        return int(v,16)
    return int(v,10)

def value_matches(tag,actual):
    typ=tag.find('value').get('type')
    expected=(tag.findtext('value') or '').strip()
    if actual is None:actual='n'
    try:
        if typ in ('tristate','string'):return actual==expected
        if typ=='int':return parse_integer(actual)==parse_integer(expected)
        if typ=='range':
            m=re.fullmatch(r'(0[xX][0-9a-fA-F]+|\d+)-(0[xX][0-9a-fA-F]+|\d+)',expected)
            if not m:raise ValueError('Unsupported range syntax')
            return parse_integer(m.group(1))<=parse_integer(actual)<=parse_integer(m.group(2))
    except ValueError:
        return False
    raise ValueError('Unsupported matrix value type '+str(typ))

def compare(tag,config):
    key=tag.findtext('key')
    if not key or not re.fullmatch(r'CONFIG_[A-Za-z0-9_]+',key):
        raise ValueError('Malformed config key in matrix')
    val=tag.find('value')
    if val is None:raise ValueError('Missing matrix config value')
    return {'key':key,'type':val.get('type'),'expected':(val.text or '').strip(),
            'actual':config.get(key,'n'),'match':value_matches(tag,config.get(key))}

p=argparse.ArgumentParser()
p.add_argument('--config',required=True)
p.add_argument('--matrix',required=True)
p.add_argument('--kernel',required=True)
p.add_argument('--out',required=True)
args=p.parse_args()
config=read_config(args.config)
xml=ET.parse(args.matrix).getroot()
if xml.tag!='compatibility-matrix' or xml.get('type')!='framework' or xml.get('level')!='5':
    raise RuntimeError('Expected original framework FCM5')
kernel_version=re.match(r'^(\d+)\.(\d+)\.(\d+)',args.kernel)
if not kernel_version:raise ValueError('Kernel release string cannot be parsed')
kernel_version=tuple(map(int,kernel_version.groups()))
configs=[]
fragments=[]
for index,block in enumerate(xml.findall('kernel')):
    raw=block.get('version','')
    m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)',raw)
    if not m:raise ValueError('Invalid kernel version XML '+raw)
    min_kernel=tuple(map(int,m.groups()))
    if kernel_version[:2]!=min_kernel[:2]:continue
    # AOSP VINTF XML uses plural <conditions> (not <condition>).
    # Treat unknown markup as an error rather than silently treating
    # architecture-specific kernel requirements as unconditional.
    if block.find('condition') is not None:
        raise ValueError('Unexpected singular <condition> tag')
    cond=block.find('conditions')
    if cond is not None and not list(cond.findall('config')):
        raise ValueError('Empty <conditions> group')
    conditions=[compare(el,config) for el in cond.findall('config')] if cond is not None else []
    applicable=all(e['match'] for e in conditions)
    constraints=[compare(el,config) for el in block.findall('config')] if applicable else []
    fragments.append({
        'index':index,'minVersion':raw,'kernelPatchMeetsMinimum':kernel_version[2]>=min_kernel[2],
        'conditionPresent':cond is not None,'conditionMatches':applicable,
        'conditions':conditions,'requiredConfigs':len(constraints),
        'mismatches':[v for v in constraints if not v['match']]})
    if applicable:
        configs.extend(constraints)
matches=[r for r in configs if r['match']]
mismatches=[r for r in configs if not r['match']]
minvers=sorted(set(f['minVersion'] for f in fragments))
result={
 'title':'Offline stock munch FCM5 kernel config constraints, NOT checkvintf',
 'kernelRelease':args.kernel,'matrixLevel':xml.get('level'),
 'sourceConfigSha256':hash_file(args.config),
 'sourceMatrixSha256':hash_file(args.matrix),
 'readKernelConfigEntries':len(config),
 'kernelVersionsConsidered':minvers,
 'kernelVersionMeetsMin':any(f['kernelPatchMeetsMinimum'] for f in fragments),
 'fragments':fragments,
 'applicableFragmentCount':sum(1 for f in fragments if f['conditionMatches']),
 'totalApplicableRequirements':len(configs),'matchedRequirements':len(matches),
 'mismatchedRequirements':len(mismatches),
 'failures':mismatches,
 'result':'STATIC_CONFIG_PASS' if not mismatches and any(f['kernelPatchMeetsMinimum'] for f in fragments) else 'STATIC_CONFIG_FAIL',
 'limits':[
   'This is a plain XML/Kconfig comparator, not an AOSP libvintf checkvintf implementation.',
   'Additional framework matrix fragments, runtime kernel FCM level, APEX and device manifest requirements are not evaluated here.',
   'Matching an embedded boot config is not proof that the device boots, uses that exact kernel, or meets all HAL requirements.',
   'Kernel version and configs can be modified by downstream vendor patches; verify on actual target before any flash.'
 ]}
output=pathlib.Path(args.out)
output.mkdir(parents=True,exist_ok=True)
(output/'munch-fcm5-kernel-config.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
lines=[
 '# Stock Redmi K40S kernel config vs authentic FCM5 kernel requirements',
 '',
 'Status: **'+result['result']+' (STATIC ONLY, not official checkvintf)**.',
 '',
 f"- Kernel: `{args.kernel}`",
 f"- Embedded Kconfig entries parsed: {len(config)}",
 f"- Same-branch FCM5 kernel fragment count: {len(fragments)}",
 f"- Fragments with matching <condition>: {result['applicableFragmentCount']}",
 f"- Applicable required config constraints: {len(configs)}",
 f"- Matched constraints: {len(matches)}",
 f"- Mismatched constraints: {len(mismatches)}",
 f"- Kernel minimum version: {'met by numeric branch/minor comparison' if result['kernelVersionMeetsMin'] else 'not met'}",
 '',
 '## Per-fragment condition and constraints',
 '',
 '| FCM index | Minimum kernel | Condition | Applies | Required configs | Mismatch count |',
 '|---:|---|---|---|---:|---:|'
]
for f in fragments:
    lines.append(f"| {f['index']} | {f['minVersion']} | {'yes' if f['conditionPresent'] else 'none'} | {'yes' if f['conditionMatches'] else 'no'} | {f['requiredConfigs']} | {len(f['mismatches'])} |")
lines.extend(['','## Failing config constraints'])
if mismatches:
    lines.extend(f"- `{m['key']}`: expected `{m['expected']}` ({m['type']}), actual `{m['actual']}`" for m in mismatches)
else:
    lines.append('- None under the limited static comparator.')
lines.extend(['','## Limitations'])
lines.extend('- '+v for v in result['limits'])
(output/'munch-fcm5-kernel-config.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('RESULT',result['result'],'fragments',len(fragments),'applied',result['applicableFragmentCount'],'required',len(configs),'mismatch',len(mismatches))
for m in mismatches[:12]:
    print('MISMATCH',m['key'], 'expected',m['expected'],'actual',m['actual'])
