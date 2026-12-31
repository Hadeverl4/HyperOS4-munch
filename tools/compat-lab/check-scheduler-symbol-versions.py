#!/usr/bin/env python3
"""Offline GNU nm versioned symbol resolution for two munch HIDL scheduler ELFs.
Not a dynamic linker, Android17 ABI, runtime/HAL or security-policy PASS.
"""
import hashlib,json,pathlib,subprocess
BASE=pathlib.Path('/stock/system/lib64')
DONOR=pathlib.Path('/donor/system/lib64')
DONOR_EXT=pathlib.Path('/donor_ext/lib64')
RUNTIME=pathlib.Path('/runtime/lib64/bionic')
OUT=pathlib.Path('/out')
SCHED=['android.frameworks.schedulerservice@1.0.so','libschedulerservicehidl.so']
before=json.loads((OUT/'schedulerservice-symbol-audit.json').read_text())
if any(before['stockLibraries'][n]['missingAfterTheoreticalStockSchedulerOverlay'] for n in SCHED):
 raise RuntimeError('Name-only check has unresolved symbols, refuse version check')
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as src:
  while chunk:=src.read(1048576):h.update(chunk)
 return h.hexdigest()
def nm(path,defined):
 p=subprocess.run(['nm','-D','-P',('--defined-only' if defined else '--undefined-only'),str(path)],capture_output=True,text=True,timeout=80)
 if p.returncode:raise RuntimeError('nm '+str(path)+': '+p.stderr[:200])
 records=set()
 for line in p.stdout.splitlines():
  tokens=line.split()
  if len(tokens)<2:continue
  sym,kind=tokens[:2]
  if not defined and kind not in {'U','w','v'}:continue
  if defined and kind.upper()=='U':continue
  if '@@' in sym:base,version=sym.split('@@',1);is_default=True
  elif '@' in sym:base,version=sym.split('@',1);is_default=False
  else:base,version,is_default=sym,None,True
  records.add((base,version,is_default))
 return records
path_by_name={}
for name,obj in before['providers'].items():
 p=pathlib.Path(obj['path'])
 if not p.is_file() or sha(p)!=obj['sha256']:raise RuntimeError('Changed donor provider '+str(p))
 path_by_name[name]=p
for name,obj in before['runtimeBionicProviders'].items():
 p=pathlib.Path(obj['path'])
 if not p.is_file() or sha(p)!=obj['sha256']:raise RuntimeError('Changed runtime provider '+str(p))
 path_by_name[name]=p
for name in SCHED:
 p=BASE/name
 if sha(p)!=before['stockLibraries'][name]['sourceSha256']:raise RuntimeError('Changed stock scheduler source '+name)
 path_by_name[name]=p
providers={name:nm(p,True) for name,p in path_by_name.items()}
bybase={}
for lib,entries in providers.items():
 for base,version,is_default in entries:
  bybase.setdefault(base,set()).add((version,is_default,lib))
def matches(base,required_version):
 providers=bybase.get(base,set())
 if required_version:
  return any(version==required_version for version,_,_ in providers)
 return any(is_default for _,is_default,_ in providers)
result={'scope':'Static GNU nm version-qualified symbol names on donor framework, Bionic and stock scheduler overlay',
 'status':'STATIC_VERSIONED_SYMBOL_DIAGNOSTIC_NOT_ANDROID_LINKER_PASS',
 'providers':{name:sha(path) for name,path in path_by_name.items()},'perLibrary':{},
 'limits':['GNU nm version matching is approximate and not a linker relocation, namespace or RTLD runtime test.',
 'Symbol API may be binary-incompatible even with matching name and GNU version.',
 'Overlay is theoretical, not installed in Android17 donor or tested on a phone.',
 'Original donor firmware, munch images and source ELF files remain untouched.']}
for name in SCHED:
 undef=nm(BASE/name,False)
 mismatches=[{'symbol':base,'requiredVersion':version,'versioned':version is not None}
  for base,version,_ in sorted(undef,key=str) if not matches(base,version)]
 result['perLibrary'][name]={
  'undefinedCount':len(undef),
  'versionedUndefinedCount':sum(1 for _,v,_ in undef if v),
  'unresolvedWithOverlayCount':len(mismatches),
  'missingSamples':mismatches[:45]}
 print(name,'undefined',len(undef),'versioned',result['perLibrary'][name]['versionedUndefinedCount'],
 'not_in_symbol_versioned_providers',len(mismatches),flush=True)
OUT.joinpath('schedulerservice-symbol-versions.json').write_text(json.dumps(result,indent=2)+'\n')
lines=['# Munch schedulerservice: GNU version-aware undefined symbol audit',
 '',
 'Offline-only static comparison of stock scheduler HIDL ELFs against donor Xiaomi17 framework and real Android17 Bionic Runtime APEX symbols plus theoretical two-library overlay.',
 '',
 '| Stock ELF | Undefined dynamic symbols | Version-qualified undefined | Missing with donor + stock scheduler overlay |',
 '|---|---:|---:|---:|']
for name,v in result['perLibrary'].items():
 lines.append('| '+name+' | '+str(v['undefinedCount'])+' | '+str(v['versionedUndefinedCount'])+' | '+str(v['unresolvedWithOverlayCount'])+' |')
 for item in v['missingSamples']:
  lines.append('  - unresolved '+item['symbol']+'@'+str(item['requiredVersion']))
lines+=['','## Limitations']+['- '+x for x in result['limits']]
OUT.joinpath('schedulerservice-symbol-versions.md').write_text('\n'.join(lines)+'\n')
