#!/usr/bin/env node
'use strict';
// Experimental VINTF stage V3: add the verified KiProject-style VNDK30 XML declaration.
// This is an offline scratch tree: no EROFS rebuild, APK mutation or flashing.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..');
const from=path.join(root,'work','compat-lab','vintf-staging-v2');
const dest=path.join(root,'work','compat-lab','vintf-staging-v3');
const reportPath=path.join(root,'logs','compat-lab','vintf-staging-v3.json');
const oldReport=path.join(root,'logs','compat-lab','vintf-staging-v2.json');
const reference=path.join(root,'logs','reference-ki','unpacked','ki-system_ext','etc','vintf','manifest.xml');
const rel='system_ext/etc/vintf/manifest.xml';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function fail(s){throw Error('VINTF V3 REFUSED: '+s)}
const prior=JSON.parse(fs.readFileSync(oldReport,'utf8'));
if(prior.filesCount!==84)fail('unexpected V2 file count');
for(const item of prior.files){
 const p=path.join(from,item.path);
 if(!fs.existsSync(p)||sha(fs.readFileSync(p))!==item.sha256)fail('V2 SHA changed '+item.path);
}
const src=fs.readFileSync(path.join(from,rel),'utf8');
const ref=fs.readFileSync(reference,'utf8');
const regex=/<vendor-ndk>\s*<version>30<\/version>\s*<\/vendor-ndk>/;
if(!regex.test(ref)||regex.test(src))fail('reference lacks VNDK30 or donor already has it');
if((src.match(/<vendor-ndk>/g)||[]).length!==1||!src.includes('<version>34</version>'))fail('unexpected Android17 manifest structure');
const needle='    </vendor-ndk>\n</manifest>';
if(src.split(needle).length!==2)fail('unexpected donor XML anchor');
const modified=src.replace(needle,
 '    </vendor-ndk>\n    <vendor-ndk>\n        <version>30</version>\n    </vendor-ndk>\n</manifest>');
if(process.argv.includes('--verify')){
 const metadata=JSON.parse(fs.readFileSync(reportPath,'utf8'));
 if(metadata.status!=='BLOCKED_NOT_FLASHABLE' || metadata.files.length!==84)fail('v3 manifest invalid');
 if(fs.readFileSync(path.join(dest,rel),'utf8')!==modified)fail('V3 manifest body changed');
 for(const item of metadata.files){
  const target=path.join(dest,item.path);
  if(!fs.existsSync(target)||sha(fs.readFileSync(target))!==item.sha256)fail('V3 hash changed '+item.path);
 }
 console.log('PASS VINTF V3 84 staged files SHA256 verified, NOT_FLASHABLE');
}else{
 if(fs.existsSync(dest)||fs.existsSync(reportPath))fail('output exists');
 fs.cpSync(from,dest,{recursive:true,force:false,errorOnExist:true});
 fs.writeFileSync(path.join(dest,rel),modified,'utf8');
 const files=prior.files.map(x=>x.path===rel?{...x,bytes:Buffer.byteLength(modified),sha256:sha(Buffer.from(modified)),from:'V2 manifest + KiProject reference VNDK30 declaration (offline test only)'}:x);
 const output={
  status:'BLOCKED_NOT_FLASHABLE',
  target:'munch vendor FCM5 with pudding Android17 framework (offline diagnostic only)',
  change:'Add separate <vendor-ndk><version>30</version></vendor-ndk> element to experimental system_ext framework manifest, preserving existing 34. Original donor and KI reference unchanged.',
  originalManifestSha256:sha(Buffer.from(src)),
  modifiedManifestSha256:sha(Buffer.from(modified)),
  referenceManifestSha256:sha(Buffer.from(ref)),
  files,filesCount:files.length,
  gates:{vndk30Declaration:'PASS_FILE_ONLY',vndk30ApexSignature:'PASS_CRYPTOGRAPHIC_ONLY',
   hostCheckvintf:'NOT_RUN',android17ApexTrust:'UNKNOWN',
   schedulerserviceRuntime:'UNKNOWN',strictSelinuxNeverallow:'FAIL',flashable:false},
  note:'DO NOT copy this manifest into ROM image or flash; libvintf and Android17 platform trust, HAL runtime, SELinux, linker must be tested first.'
 };
 fs.writeFileSync(reportPath,JSON.stringify(output,null,2)+'\n',{flag:'wx'});
 console.log('VINTF V3 CREATED 84 verified staged files, proposed VNDK30 XML declaration, not flashable');
}
