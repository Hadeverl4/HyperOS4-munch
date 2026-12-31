#!/usr/bin/env node
'use strict';
// Stages original source-provenance-tracked VINTF+kernel inputs for a future
// official AOSP checkvintf host binary. Does NOT run or impersonate checkvintf
// (real runs: tools/compat-lab/checkvintf-a17/run-host.sh).
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const v3=path.join(root,'work','compat-lab','vintf-staging-v3');
const sourceManifest=path.join(root,'logs','compat-lab','vintf-staging-v3.json');
const dest=path.join(root,'work','compat-lab','checkvintf-input-v1');
const reportPath=path.join(root,'logs','compat-lab','checkvintf-input-v1.json');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=p=>fs.readFileSync(p);
const requireThat=(v,m)=>{if(!v)throw Error('OFFICIAL CHECKVINTF INPUT PREP FAILED: '+m);};
const manifest=JSON.parse(read(sourceManifest).toString('utf8'));
requireThat(manifest.status==='BLOCKED_NOT_FLASHABLE'&&manifest.filesCount===84,'Unverified VINTF V3 provenance');
for(const row of manifest.files){
 const p=path.join(v3,row.path);
 requireThat(fs.existsSync(p)&&sha(read(p))===row.sha256&&fs.statSync(p).size===row.bytes,'VINTF V3 changed '+row.path);
}
const originalKernelPath=path.join(root,'logs','compat-lab','munch-kernel-extracted.config');
const originalKernelConfig=read(originalKernelPath);
const ik=JSON.parse(read(path.join(root,'logs','compat-lab','munch-kernel-ikconfig-audit.json')).toString('utf8'));
const kernel=JSON.parse(read(path.join(root,'logs','munch-kernel-audit.json')).toString('utf8'));
requireThat(ik.extracted&&sha(originalKernelConfig)===ik.configSha256&&ik.configCount===5274,'Kernel source config invalid');
requireThat(/^4\.19\.157/.test(kernel.linuxRelease),'Target kernel release unexpected');
const vendorProp=read(path.join(v3,'vendor','build.prop')).toString('utf8');
const api=vendorProp.match(/^ro\.product\.first_api_level=(\d+)$/m);
requireThat(api&&api[1]==='31','Source shipping API property invalid');
const initialFrame=read(path.join(v3,'system','etc','vintf','compatibility_matrix.5.xml'));
const sourceFcm=read(path.join(root,'logs','vintf','unpacked','munch-system','system','etc','vintf','compatibility_matrix.5.xml'));
requireThat(sha(initialFrame)===sha(sourceFcm),'Stock FCM5 source matrix inconsistent');
// Each partition is mapped separately. HostFileSystem::resolve() matches
// prefix + "/", so a root dirmap or --rootdir never resolves a path
// (verified by a real run, CP-0189). /empty/* are existing empty directories.
const CHECKVINTF_CLI=['checkvintf','--check-compat','--dirmap','/system:/stage/root/system','--dirmap','/vendor:/stage/root/vendor','--dirmap','/product:/stage/root/product','--dirmap','/system_ext:/stage/root/system_ext','--dirmap','/odm:/empty/odm','--dirmap','/apex:/empty/apex','--kernel','4.19.157:/stage/kernel/config','--property','ro.product.first_api_level=31'];
function checkResult(){
 const f=path.join(dest,'manifest.json');
 const r=JSON.parse(read(f));
 requireThat(r.status==='OFFLINE_STAGING_ONLY_INCOMPLETE_APEX_NOT_CHECKVINTF','Unexpected claimed official compatibility');
 requireThat(JSON.stringify(r.officialCheckvintfCommandForLinuxSandbox)===JSON.stringify(CHECKVINTF_CLI),'checkvintf CLI must map each partition separately; a root dirmap never resolves');
 for(const item of r.files){
  const p=path.join(dest,item.path);
  requireThat(fs.existsSync(p)&&sha(read(p))===item.sha256,'Staged file mutated '+item.path);
 }
 console.log('PASS: CHECKVINTF INPUT STAGE '+r.files.length+' SHA256 files, status='+r.status);
}
if(process.argv.includes('--verify')){
 checkResult();
 process.exit(0);
}
requireThat(!fs.existsSync(dest)&&!fs.existsSync(reportPath),'Refuse overwrite existing input stage');
fs.mkdirSync(dest,{recursive:true});
const diskRoot=path.join(dest,'root');
fs.cpSync(v3,diskRoot,{recursive:true,force:false,errorOnExist:true});
fs.mkdirSync(path.join(dest,'kernel'),{recursive:true});
fs.writeFileSync(path.join(dest,'kernel','config'),originalKernelConfig,{flag:'wx'});
fs.writeFileSync(path.join(dest,'kernel','release.txt'),kernel.linuxRelease+'\n',{flag:'wx'});
const files=manifest.files.map(x=>({
 path:'root/'+x.path,sha256:x.sha256,bytes:x.bytes,source:'work/compat-lab/vintf-staging-v3/'+x.path
}));
files.push({path:'kernel/config',sha256:sha(originalKernelConfig),bytes:originalKernelConfig.length,source:'logs/compat-lab/munch-kernel-extracted.config'});
const release=Buffer.from(kernel.linuxRelease+'\n');
files.push({path:'kernel/release.txt',sha256:sha(release),bytes:release.length,source:'logs/munch-kernel-audit.json:linuxRelease'});
const output={
 status:'OFFLINE_STAGING_ONLY_INCOMPLETE_APEX_NOT_CHECKVINTF',
 target:'Redmi K40S / munch kernel 4.19.157, vendor shipping API 31, Android17 donor VINTF scratch v3',
 versionedFcm:'5 (original munch, not Xiaomi17 native)',
 missingData:[
  'APEX VINTF fragments not activated by apexd_host or fully extracted from all donor/vendor APEX packages',
  'Original ODM VINTF manifests and vendor SKU-specific manifests not fully audited',
  'Runtime kernel and HAL service state not measured on physical phone',
  'Official checkvintf (android17-release build) was run separately on these inputs: INCOMPATIBLE, see logs/compat-lab/checkvintf-a17-report.md; /odm and /apex were mapped to empty directories'
 ],
 noDeviceMutation:true,noFlashing:true,noRomBuild:true,
 originCommit:'AOSP platform/system/libvintf 9a095008eaf2b4ac7cb6e9d2da6aeca596f04062',
 officialCheckvintfCommandForLinuxSandbox:CHECKVINTF_CLI,
 files
};
fs.writeFileSync(path.join(dest,'manifest.json'),JSON.stringify(output,null,2)+'\n',{flag:'wx'});
const description=[
 '# Staged inputs for the official AOSP checkvintf',
 '',
 'This is a SHA256 verified offline VINTF experiment (v3) + stock munch embedded kernel configuration. It is not a ROM image and cannot be flashed.',
 '',
 'Command (each partition mapped separately; /empty/odm and /empty/apex are existing empty directories):',
 '',
 '    checkvintf --check-compat --dirmap /system:/stage/root/system --dirmap /vendor:/stage/root/vendor --dirmap /product:/stage/root/product --dirmap /system_ext:/stage/root/system_ext --dirmap /odm:/empty/odm --dirmap /apex:/empty/apex --kernel 4.19.157:/stage/kernel/config --property ro.product.first_api_level=31',
 '',
 'A root mapping (--dirmap /:<root> or --rootdir) does NOT work: HostFileSystem::resolve() matches prefix + "/", i.e. "//". Observed: Cannot resolve path, exit 70.',
 '',
 'Real result with the android17-release build (tools/compat-lab/checkvintf-a17/run-host.sh): INCOMPATIBLE, exit 65. See logs/compat-lab/checkvintf-a17-report.md. APEX fragments, ODM/SKU and runtime-specific data are still incomplete.',
 '',
 'Requirements and missing data are recorded in manifest.json. No device access or firmware modification.',
 ''
].join('\n');
fs.writeFileSync(path.join(dest,'README.md'),description,{flag:'wx'});
fs.writeFileSync(reportPath,JSON.stringify({
 status:output.status,sourceInputs:manifest.filesCount+2,
 shippingApiLevel:31,kernelRelease:kernel.linuxRelease,
 sourceAospCommit:output.originCommit,missingData:output.missingData,
 inputDirectory:'work/compat-lab/checkvintf-input-v1',
 recordedCommand:output.officialCheckvintfCommandForLinuxSandbox
},null,2)+'\n',{flag:'wx'});
checkResult();
