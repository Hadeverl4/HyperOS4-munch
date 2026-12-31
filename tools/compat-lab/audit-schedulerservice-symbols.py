#!/usr/bin/env python3
"""Static dynamic-symbol feasibility study: original munch scheduler ELF vs Xiaomi17 libs.
Uses GNU binutils nm; does not execute Android ARM64 libraries or patch images.
"""
import hashlib,json,pathlib,subprocess
STOCK=pathlib.Path('/stock/system/lib64')
DONOR=pathlib.Path('/donor/system/lib64')
DONOR_EXT=pathlib.Path('/donor_ext/lib64')
RUNTIME=pathlib.Path('/runtime/lib64/bionic')
OUT=pathlib.Path('/out')
AUDIT=OUT/'schedulerservice-abi-audit.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def nm(p,undef):
 args=['nm','-D','-P',('--undefined-only' if undef else '--defined-only'),str(p)]
 proc=subprocess.run(args,capture_output=True,text=True,timeout=60)
 if proc.returncode:raise RuntimeError('nm failed '+str(p)+' '+proc.stderr[:120])
 result=set()
 for line in proc.stdout.splitlines():
  tokens=line.split()
  if len(tokens)<2:continue
  symbol,ty=tokens[:2]
  if undef and ty not in {'U','w','v'}:continue
  if not undef and ty.upper()=='U':continue
  result.add(symbol.split('@')[0])
 return result
raw=json.loads(AUDIT.read_text())
sources=raw['stockSources']
names=['android.frameworks.schedulerservice@1.0.so','libschedulerservicehidl.so']
for name in names:
 if name not in sources or sha(STOCK/name)!=sources[name]['sha256']:raise RuntimeError('Stock source changed '+name)
donor_paths={}
for name in sorted({dep for s in sources.values() for dep in s['needed']}):
 candidates=[DONOR/name,DONOR_EXT/name]
 matches=[p for p in candidates if p.is_file() and p.stat().st_size>0]
 if matches:donor_paths[name]=matches[0]
runtime_paths={}
for name in ['libc.so','libm.so','libdl.so']:
 p=RUNTIME/name
 if not p.is_file() or p.stat().st_size<1000:raise RuntimeError('Missing real donor Bionic provider '+name)
 runtime_paths[name]=p
stock_def={name:nm(STOCK/name,False) for name in names}
provider_symbols={}
for dep,p in donor_paths.items():provider_symbols[dep]=nm(p,False)
bionic_symbols={dep:nm(p,False) for dep,p in runtime_paths.items()}
available_without_bionic=set().union(*provider_symbols.values())
available=available_without_bionic | set().union(*bionic_symbols.values())
overlay=set().union(*stock_def.values())
data={
 'status':'STATIC_SYMBOL_NAME_DIAGNOSTIC_NOT_RUNTIME_ABI_PASS',
 'sourceAudit':'logs/compat-lab/schedulerservice-abi-audit.json',
 'providers':{name:{'sha256':sha(p),'path':str(p),'exportedDynamicSymbolCount':len(provider_symbols[name])} for name,p in donor_paths.items()},
 'runtimeBionicProviders':{name:{'sha256':sha(p),'path':str(p),'exportedDynamicSymbolCount':len(bionic_symbols[name])} for name,p in runtime_paths.items()},
 'stockLibraries':{},
 'limits':[
  'Undefined dynamic-symbol comparison by base name ignores symbol versions, relocation types and symbol namespaces.',
  'Only directly DT_NEEDED donor system/system_ext and genuine Android17 Runtime APEX Bionic libraries examined; other APEXes omitted.',
  'Stock HIDL libraries are never loaded or executed and no production port/flash files produced.',
  'Missing from inspected provider pool is not proof of unresolved runtime symbol because other APEXes can supply symbols.'
 ]}
for name in names:
 und=nm(STOCK/name,True)
 unresolved_before_bionic=sorted(und-(available_without_bionic|overlay))
 unresolved_baseline=sorted(und-available)
 unresolved_overlay=sorted(und-(available|overlay))
 data['stockLibraries'][name]={
  'sourceSha256':sources[name]['sha256'],
  'undefinedDynamicSymbols':len(und),
  'missingWithOverlayBeforeBionic':len(unresolved_before_bionic),
  'missingFromInspectedDonorDirectProviders':len(unresolved_baseline),
  'missingAfterTheoreticalStockSchedulerOverlay':len(unresolved_overlay),
  'sampleUnresolvedWithoutOverlay':unresolved_baseline[:30],
  'sampleUnresolvedWithOverlay':unresolved_overlay[:30]}
OUT.joinpath('schedulerservice-symbol-audit.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
lines=['# Legacy scheduler: static dynamic symbol name audit vs Xiaomi17 Android17','',
 'This checks symbol names only; it is NOT an Android linker/ABI/runtime compatibility test.',
 '', '| Original stock ELF | Undefined dynamic symbols | Missing after scheduler overlay BEFORE Bionic | Missing after overlay INCLUDING Bionic |',
 '|---|---:|---:|---:|']
for name,v in data['stockLibraries'].items():
 lines.append('| '+name+' | '+str(v['undefinedDynamicSymbols'])+' | '+str(v['missingWithOverlayBeforeBionic'])+' | '+str(v['missingAfterTheoreticalStockSchedulerOverlay'])+' |')
lines.extend(['','## Inspected donor direct DT_NEEDED providers'])
for dep,v in data['providers'].items():
 lines.append('- '+dep+' => '+str(v['exportedDynamicSymbolCount'])+' names, sha256 '+v['sha256'])
lines.extend(['','## Authentic Android17 Runtime APEX Bionic providers'])
for dep,v in data['runtimeBionicProviders'].items():
 lines.append('- '+dep+' => '+str(v['exportedDynamicSymbolCount'])+' names, sha256 '+v['sha256'])
for name,v in data['stockLibraries'].items():
 lines+=['','## Missing symbols after hypothetical overlay: '+name]
 lines.extend('- '+str(s) for s in v['sampleUnresolvedWithOverlay'])
lines+=['','## Limitations']+['- '+s for s in data['limits']]
OUT.joinpath('schedulerservice-symbol-audit.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
print('DIRECT_PROVIDERS',len(donor_paths),'BIONIC_PROVIDERS',len(runtime_paths))
for name,v in data['stockLibraries'].items():
 print(name,'UND',v['undefinedDynamicSymbols'],'MISSING_BEFORE_BIONIC',v['missingWithOverlayBeforeBionic'],'MISSING_WITH_BIONIC_OVERLAY',v['missingAfterTheoreticalStockSchedulerOverlay'])
