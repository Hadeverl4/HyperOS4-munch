#!/usr/bin/env python3
"""Static stock-munch schedulerservice HIDL ELF dependency audit vs donor.
No native Android libraries are executed. Not Android17 ABI/runtime proof.
"""
import hashlib,json,pathlib,re,subprocess
S=pathlib.Path('/stock/system/lib64')
D=pathlib.Path('/donor')
O=pathlib.Path('/out')
LIBS=['android.frameworks.schedulerservice@1.0.so','libschedulerservicehidl.so']
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb') as stream:
  while b:=stream.read(1048576):h.update(b)
 return h.hexdigest()
def call(args):
 p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=60)
 if p.returncode:raise RuntimeError('Command failed '+str(args)+' '+p.stderr[:250])
 return p.stdout
def list_donor(image,folder):
 lines=call(['dump.erofs','--ls','--path='+folder,str(image)])
 names=set()
 for line in lines.splitlines():
  parts=line.split()
  if len(parts)>=3 and parts[0].isdigit() and parts[1].isdigit() and parts[-1].endswith('.so'):
   names.add(parts[-1])
 if len(names)<30:raise ValueError('Incomplete donor ELF directory scan '+str(image)+' '+folder)
 return names
stock=[S/x for x in LIBS]
if not all(x.is_file() for x in stock):raise RuntimeError('Source extraction not complete')
donor_system=list_donor(D/'system.img','/system/lib64')
donor_ext=list_donor(D/'system_ext.img','/lib64')
report={'title':'Offline stock munch schedulerservice HIDL ABI dependency audit, NOT boot or libvintf PASS',
 'stockSources':{},'donorSystemLib64Count':len(donor_system),'donorSystemExtLib64Count':len(donor_ext),
 'directDependencyChecks':{},'missingStockSchedulerLibrariesInDonor':[],
 'limitations':['DT_NEEDED library names do not validate ELF symbol versions, ABI compatibility, Android linker namespaces, SELinux, init/service registration or runtime HAL.',
 'Bionic core libraries may be supplied by other runtime APEXes, not necessarily /system/lib64.',
 'No firmware source, APEX archive or physical device modified.']}
for p in stock:
 header=call(['readelf','-h',str(p)])
 if 'AArch64' not in header or 'ELF64' not in header:raise ValueError('Expected ELF64 AArch64 '+str(p))
 dynamic=call(['readelf','-d',str(p)])
 needed=sorted(set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',dynamic)))
 soname=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',dynamic)
 if not soname or soname[0]!=p.name:raise ValueError('Expected exact SONAME '+p.name)
 checks=[{'name':x,'inDonorSystemLib64':x in donor_system,'inDonorSystemExtLib64':x in donor_ext}
         for x in needed]
 report['stockSources'][p.name]={'bytes':p.stat().st_size,'sha256':sha_file(p),
  'ELF':'ELF64 AArch64','soname':soname[0],'needed':needed}
 report['directDependencyChecks'][p.name]=checks
 if p.name not in donor_system and p.name not in donor_ext:
  report['missingStockSchedulerLibrariesInDonor'].append(p.name)
O.mkdir(parents=True,exist_ok=True)
(O/'schedulerservice-abi-audit.json').write_text(json.dumps(report,indent=2)+'\n')
lines=['# Legacy munch schedulerservice on Xiaomi17 Android17 - ELF dependency audit','',
 '**STATIC ONLY. No ABI-symbol resolution, HAL registration or runtime boot confirmation.**',
 '', '- Original munch has two ARM64 HIDL scheduler libraries not present in donor system/lib64:',
 *['  - '+x for x in report['missingStockSchedulerLibrariesInDonor']],
 '', '| Stock library | Original SHA256 | Direct DT_NEEDED | Missing from donor system/system_ext lib64 by name |',
 '|---|---|---:|---|']
for name,v in report['stockSources'].items():
 missing=[x['name'] for x in report['directDependencyChecks'][name] if not x['inDonorSystemLib64'] and not x['inDonorSystemExtLib64']]
 lines.append('| '+name+' | '+v['sha256']+' | '+str(len(v['needed']))+' | '+(', '.join(missing) if missing else 'none')+' |')
lines+=['','## Interpretation',
 '- Original munch firmware registers android.frameworks.schedulerservice@1.0 in its VINTF framework manifest; donor staging does not.',
 '- Two ELF files provide interface and implementation pieces, but no automatic proof of compatible service startup or dynamic symbols.',
 '- Do not copy original files or add a fake HAL XML declaration to a flashable image until ABI, registration, SELinux and VINTF are tested.',
 '', '## Limits']
lines.extend('- '+x for x in report['limitations'])
(O/'schedulerservice-abi-audit.md').write_text('\n'.join(lines)+'\n')
print('STOCK_HIDL_FILES',len(LIBS),'MISSING_FROM_DONOR',len(report['missingStockSchedulerLibrariesInDonor']),
      'DIRECT_NEEDED',sum(len(v['needed']) for v in report['stockSources'].values()))
