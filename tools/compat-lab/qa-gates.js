#!/usr/bin/env node
'use strict';
// Audit runner. Verifies actual staged bytes and diagnostic evidence; never flashes.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'..','..'),get=(s)=>path.join(root,s);
const json=s=>JSON.parse(fs.readFileSync(get(s),'utf8').replace(/^\uFEFF/,''));
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const gates=[];
const gate=(name,status,evidence)=>gates.push({name,status,evidence});
function assert(cond,msg){if(!cond)throw Error('INTEGRITY FAILURE: '+msg);}
function verifyList(manifest,base){
 let n=0,bytes=0;
 for(const entry of manifest.files){
  const source=path.join(get(base),entry.path);
  assert(fs.existsSync(source),entry.path+' missing');
  assert(fs.statSync(source).size===entry.bytes,entry.path+' size mismatch');
  assert(sha(source).toLowerCase()===entry.sha256.toLowerCase(),entry.path+' SHA256 mismatch');
  n++;bytes+=entry.bytes;
 }
 return {n,bytes};
}
try {
 const vintfStage=json('logs/compat-lab/vintf-staging-v1.json');
 const staged=verifyList(vintfStage,'work/compat-lab/vintf-staging-v1');
 gate('ORIGINAL VINTF V1 STAGING HASHES','PASS',staged.n+' files, '+staged.bytes+' bytes verified');
 const vintfV2=json('logs/compat-lab/vintf-staging-v2.json');
 const stagedV2=verifyList(vintfV2,'work/compat-lab/vintf-staging-v2');
 assert(stagedV2.n===staged.n+1,'FCM5 stage must add exactly one config file');
 gate('VINTF V2 STAGING HASHES','PASS',stagedV2.n+' files, '+stagedV2.bytes+' bytes verified; stock munch FCM5 added for testing');
 const vintfV3=json('logs/compat-lab/vintf-staging-v3.json');
 assert(vintfV3.status==='BLOCKED_NOT_FLASHABLE'&&vintfV3.gates.flashable===false,'V3 cannot be marked flashable');
 const stagedV3=verifyList(vintfV3,'work/compat-lab/vintf-staging-v3');
 assert(stagedV3.n===stagedV2.n,'V3 must only alter existing system_ext manifest file');
 const changedV3=vintfV3.files.filter(x=>{
  const prior=vintfV2.files.find(v=>v.path===x.path);
  return !prior||prior.sha256!==x.sha256;
 });
 assert(changedV3.length===1&&changedV3[0].path==='system_ext/etc/vintf/manifest.xml','Unexpected V3 staged file changes');
 assert(vintfV3.referenceManifestSha256===sha(get('logs/reference-ki/unpacked/ki-system_ext/etc/vintf/manifest.xml')),'VNDK30 reference manifest hash changed');
 gate('VINTF V3 EXPERIMENT HASHES','PASS',stagedV3.n+' staged files SHA256 match, exactly one system_ext manifest changed, source image untouched; NOT_FLASHABLE');
 const vintfV3Audit=json('logs/compat-lab/vintf-v3/framework-device-matrix-audit.json');
 const declaredVndk30=vintfV3Audit.frameworks['pudding-Android17-donor'];
 assert(declaredVndk30.vndkRequirementDeclared&&declaredVndk30.vndkDeclared.includes('30')&&declaredVndk30.vndkDeclared.includes('34'),'V3 VNDK30 declaration not present');
 assert(declaredVndk30.missingRequiredHalDeclarations.length===1,'V3 scheduler HIDL outstanding count changed');
 gate('VINTF V3 VNDK30 DECLARATION','PASS_FILE_ONLY','V3 has VNDK 30+34 framework declarations for munch device matrix, one scheduler HIDL missing; not AOSP checkvintf/boot proof');
 const officialStage=json('work/compat-lab/checkvintf-input-v1/manifest.json');
 assert(officialStage.status==='OFFLINE_STAGING_ONLY_INCOMPLETE_APEX_NOT_CHECKVINTF','Official stage must not claim compatibility');
 const checkedFiles=verifyList(officialStage,'work/compat-lab/checkvintf-input-v1');
 assert(checkedFiles.n===86&&officialStage.missingData.length>=3,'Checkvintf stage incomplete or unexpected count');
 assert(officialStage.officialCheckvintfCommandForLinuxSandbox.includes('ro.product.first_api_level=31'),'Original munch first API level absent');
 assert(sha(get('work/compat-lab/checkvintf-input-v1/kernel/config'))===sha(get('logs/compat-lab/munch-kernel-extracted.config')),'Kernel config staging changed');
 gate('AOSP CHECKVINTF INPUT PREPARATION','PASS_INPUT_ONLY','86 source SHA256 checked: VINTF V3 configs, original munch kernel 4.19.157, first API 31; APEX/ODM variants and runtime still incomplete');
 const hostFsCpp=fs.readFileSync(get('work/compat-lab/aosp-libvintf-src-9a095008eaf2/HostFileSystem.cpp'),'utf8');
 assert(hostFsCpp.includes('android::base::StartsWith(path, prefix + "/")'),'HostFileSystem::resolve prefix rule changed; reassess CLI');
 const expectedCli=['checkvintf','--check-compat','--dirmap','/system:/stage/root/system','--dirmap','/vendor:/stage/root/vendor','--dirmap','/product:/stage/root/product','--dirmap','/system_ext:/stage/root/system_ext','--dirmap','/odm:/empty/odm','--dirmap','/apex:/empty/apex','--kernel','4.19.157:/stage/kernel/config','--property','ro.product.first_api_level=31'];
 assert(!expectedCli.some(x=>x.startsWith('/:')),'Root dirmap never resolves any path');
 assert(JSON.stringify(officialStage.officialCheckvintfCommandForLinuxSandbox)===JSON.stringify(expectedCli),'Stage command must map each partition separately');
 const cliReport=json('logs/compat-lab/checkvintf-input-v1.json');
 assert(JSON.stringify(cliReport.recordedCommand)===JSON.stringify(expectedCli),'Official CLI report disagrees with stage manifest');
 assert(cliReport.status===officialStage.status,'CLI report status unexpectedly changed');
 gate('AOSP CHECKVINTF CLI CONTRACT','PASS_VERIFIED_BY_RUN','Per-partition --dirmap command recorded; HostFileSystem::resolve matches prefix + "/" so the earlier root mapping /:/stage/root was wrong (real run: Cannot resolve path, exit 70)');
 // Real executions of the android17-release build (see logs/compat-lab/checkvintf-a17-report.md).
 const toolSha='a4a99b7101727cdd3455f8f67d47955915996982e7ba15d5b50ce8272cc4fefe';
 assert(sha(get('work/compat-lab/checkvintf-a17/out/checkvintf'))===toolSha,'checkvintf binary changed');
 assert(fs.readFileSync(get('work/compat-lab/checkvintf-a17/out/build-info.txt'),'utf8').includes('hidl_metadata=genuine:'),'checkvintf must be the genuine HIDL metadata build');
 const runLog=(name,exit,verdict)=>{
  const t=fs.readFileSync(get('logs/compat-lab/checkvintf-a17/'+name),'utf8');
  assert(t.includes('TOOL_SHA256: '+toolSha),name+' not produced by the validated binary');
  assert(new RegExp('^EXIT='+exit+'$','m').test(t),name+' exit code is not '+exit);
  assert(new RegExp('^'+verdict+'$','m').test(t),name+' verdict is not '+verdict);
  return t;
 };
 runLog('run-stock-munch.txt',0,'COMPATIBLE');
 const hybridLog=runLog('run-hybrid-input-v1.txt',65,'INCOMPATIBLE');
 assert(hybridLog.includes('Sepolicy version 30.0'),'Hybrid sepolicy 30.0 finding missing');
 const unusedInstances=(hybridLog.match(/^    [A-Za-z0-9_.]+@[0-9.]+::\S+$/gm)||[]).length;
 assert(unusedInstances===18,'Hybrid unused vendor HAL instance count changed: '+unusedInstances);
 runLog('run-whatif-a-sepolicy30.txt',65,'INCOMPATIBLE');
 runLog('run-whatif-b-sepolicy30-vendorhals.txt',0,'COMPATIBLE');
 runLog('run-whatif-c.txt',65,'INCOMPATIBLE');
 runLog('run-whatif-d.txt',65,'INCOMPATIBLE');
 gate('AOSP CHECKVINTF POSITIVE CONTROL (STOCK MUNCH)','PASS_VERIFIED','android17-release checkvintf (binary SHA256 '+toolSha.slice(0,12)+'..., genuine HIDL metadata) on all-stock munch tree + kernel 4.19.157 config: COMPATIBLE, exit 0');
 gate('AOSP CHECKVINTF WHAT-IF (SCRATCH ONLY)','DIAGNOSTIC','Scratch tree B (+sepolicy-version 30.0, +16 stock munch device-FCM hal blocks): COMPATIBLE exit 0; A/C/D controls INCOMPATIBLE. XML level only, not a ROM patch');
 // Reviewed VINTF overlay V3 (deterministic derivation re-checked by the stage script itself).
 require('child_process').execFileSync(process.execPath,[get('tools/compat-lab/stage-patchset-vintf-v3.js'),'--verify'],{stdio:'pipe'});
 const patchV3=json('work/compat-lab/patchset-v3-vintf/manifest.json');
 const three=verifyList(patchV3,'work/compat-lab/patchset-v3-vintf');
 assert(three.n===3&&patchV3.status==='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH'&&patchV3.doNotDeploy===true,'Patchset v3 VINTF status/count unexpected');
 assert(patchV3.deviceFcmChanges.addedHalBlocks===15&&patchV3.deviceFcmChanges.addedSepolicyVersion==='30.0','Patchset v3 device FCM change set unexpected');
 runLog('run-patchset-v3.txt',0,'COMPATIBLE');
 gate('VINTF OVERLAY PATCHSET V3 (XML ONLY)','PASS_XML_ONLY','3 VINTF files re-derived from 4 SHA256-pinned sources (FCM5, vendor-ndk 30, sepolicy-version 30.0, 15 munch HIDL hal blocks); real checkvintf on composed tree: COMPATIBLE exit 0. Not integrated into any image; SELinux/APEX/runtime unverified');
 // Synthesized host /apex stage (41 modules incl. donor product APEX) + checkvintf run with it.
 const apexStage=json('work/compat-lab/checkvintf-apex-v2/manifest.json');
 verifyApexStage:{
  for(const f of apexStage.files)assert(sha(get('work/compat-lab/checkvintf-apex-v2/'+f.path))===f.sha256,'apex stage file changed '+f.path);
 }
 assert(apexStage.status==='SYNTHESIZED_APEX_INFO_NOT_APEXD_NOT_FLASHABLE'&&apexStage.modules.length===41&&apexStage.fragments.length===1,'apex stage content unexpected');
 const apexLog=runLog('run-patchset-v3-apex-v2.txt',0,'COMPATIBLE');
 assert(apexLog.includes("Fetch '/p/apex/com.android.virt/etc/vintf/virtualizationservice.xml': OK")&&apexLog.includes('Loaded APEX Infos from /apex/apex-info-list.xml'),'checkvintf did not load the staged APEX data');
 gate('CHECKVINTF WITH SYNTHESIZED /apex (PATCHSET V3)','PASS_XML_ONLY','41 preinstalled APEX modules listed (donor system 36, system_ext 3, product 1, munch vndk.v30); only com.android.virt carries a VINTF fragment; checkvintf COMPATIBLE exit 0. apex-info-list is synthesized, apexd NOT run');
 // Init-equivalent split-policy compile with AOSP android17 secilc (see logs/compat-lab/runtime-source-gates.md).
 const secilcSha='30cfd9950ad048b02b86cc1ae13cff1ca221792c369c5788cd3c061b22be50d9';
 assert(sha(get('work/compat-lab/secilc-a17/out/secilc'))===secilcSha,'AOSP secilc binary changed');
 const seLog=(name,exit,strict)=>{
  const t=fs.readFileSync(get('logs/compat-lab/secilc-a17/'+name),'utf8');
  assert(t.includes('TOOL_SHA256: '+secilcSha),name+' not produced by the pinned secilc');
  assert(new RegExp('^INIT_EQUIVALENT_EXIT='+exit+'$','m').test(t),name+' init-equivalent exit is not '+exit);
  if(strict!==undefined)assert(new RegExp('^STRICT_NEVERALLOW_DIAGNOSTIC_BLOCKS='+strict+'$','m').test(t),name+' strict count is not '+strict);
 };
 // PC test images v1 (rebuilt donor system/system_ext + overlays). NOT FOR FLASHING.
 const imgDir='work/compat-lab/test-images-v1/out/';
 const imgExpect={system:['68b5a27a0fb3412eac58009f12745c5e50002223a9982c4d57717537754c90a7',4791],system_ext:['274cf0f5f99ce60bd3858bd46cdcff0a7b078b23ff21bc3f0381829455ce3fd0',3698]};
 for(const [n,[h,inodes]] of Object.entries(imgExpect)){
  const r=json(imgDir+n+'.report.json');
  assert(r.status==='PC_TEST_IMAGE_NOT_FOR_FLASHING'&&r.outputSha256===h&&r.inodesBefore===inodes&&r.inodesAfter===inodes+3,'test image report unexpected: '+n);
  assert(r.unexpectedDifferenceCount===0&&r.overlayNotApplied.length===0&&r.overlay.length===4,'test image integrity diff failed: '+n);
  assert(fs.statSync(get(imgDir+n+'.img')).size===r.outputBytes,'test image size changed: '+n);
  assert(sha(get(imgDir+n+'.img'))===h,'test image bytes changed: '+n);
 }
 runLog('run-test-images-v1.txt',0,'COMPATIBLE');
 seLog('init-test-images-v1.txt',0,316);
 const layout=json('logs/compat-lab/test-images-v1-super-layout.json');
 assert(layout.fits===true&&layout.status==='SIZE_BUDGET_ONLY_NO_SUPER_IMAGE_BUILT'&&layout.totalAlignedBytes<=layout.groupMaximumBytes,'super size budget unexpected');
 gate('PC TEST IMAGES V1 (NOT FOR FLASHING)','PASS_STATIC_ONLY','system.img/system_ext.img rebuilt as EROFS: every original inode identical (4791/3698), 4 overlay files each; checkvintf on files re-extracted from the built images COMPATIBLE exit 0; init-equivalent policy compile exit 0; super size budget fits ('+layout.freeInGroupBytes+' bytes free). Unsigned, no super/vbmeta, never booted');
 const officialGitCommit='9a095008eaf2b4ac7cb6e9d2da6aeca596f04062';
 const officialArchive='work/compat-lab/aosp-libvintf-'+officialGitCommit+'.tar.gz';
 assert(sha(get(officialArchive))==='ac50930d20387f3b1124c0acfde5af7fa891f3fda5d75bbdbbff4bc65eae052e','Original AOSP source archive changed');
 assert(officialStage.originCommit.endsWith(officialGitCommit),'AOSP source provenance changed');
 for(const file of ['Android.bp','check_vintf.cpp','HostFileSystem.cpp']){
  assert(fs.existsSync(get('work/compat-lab/aosp-libvintf-src-9a095008eaf2/'+file)),'Missing genuine AOSP source '+file);
 }
 gate('OFFICIAL AOSP CHECKVINTF SOURCE PROVENANCE','PASS_SOURCE_ONLY','Google system/libvintf source at pinned commit '+officialGitCommit.slice(0,12)+' downloaded and SHA256 verified; host executable not yet built or run');
 const originalApex=json('logs/compat-lab/apex-odm-source-inventory.json');
 const apexVintfV1=json('logs/compat-lab/apex-vintf-payload-audit-v1.json');
 const apexErofs=json('logs/compat-lab/apex-erofs-vintf-audit-v1.json');
 assert(originalApex.totalApexArchives===73,'APEX original source ZIP count changed');
 assert(apexVintfV1.status==='OFFLINE_APEX_PAYLOAD_VINTF_ONLY_NO_ACTIVATION'&&!apexVintfV1.apexdHostExecuted&&!apexVintfV1.checkvintfExecuted,
   'APEX scan cannot claim activation or official VINTF');
 assert(apexVintfV1.totals.archives===73&&apexVintfV1.totals.unscanned===2&&apexVintfV1.totals.xml===0,'Original ext4-scoped APEX scan unexpected');
 assert(apexErofs.status==='DONOR_EROFS_PAYLOAD_SOURCE_ONLY_NOT_ACTIVATED'&&!apexErofs.apexdHostExecuted&&!apexErofs.checkvintfExecuted,
   'EROFS scan cannot claim activation or official checkvintf');
 const sourceRows=new Map();
 for(const [group,items] of Object.entries(originalApex.sources)){
  for(const item of items) sourceRows.set(group+'/'+item.name,item);
 }
 let scopedExt4=0,skippedErofs=0,scopedApk=0;
 for(const [group,entries] of Object.entries(apexVintfV1.groups)){
  for(const item of entries){
   const orig=sourceRows.get(group+'/'+item.package);
   assert(orig&&orig.source===item.source&&orig.sha256===item.sourceSha256,'APEX source provenance mismatch '+item.package);
   assert(sha(get(orig.source))===orig.sha256,'Original APEX source bytes changed '+item.source);
   assert(item.payload.bytes>0&&/^[a-f0-9]{64}$/.test(item.payload.sha256),'APEX payload hash not recorded '+item.package);
   scopedApk++;
   if(item.status==='NO_ETC_VINTF'){
    assert(item.payload.filesystem==='ext4'&&item.vintf.length===0,'Unexpected ext4 VINTF evidence '+item.package);
    scopedExt4++;
   }else{
    assert(item.status==='UNSCANNED_EROFS'&&item.payload.filesystem==='erofs'&&item.vintf.length===0,
      'Cannot treat unscanned non-ext4 payload as VINTF absent');
    skippedErofs++;
   }
  }
 }
 assert(scopedApk===73&&scopedExt4===71&&skippedErofs===2,'Missing original APEX source inventory entries');
 const erofsByName=new Map(apexErofs.archives.map(item=>[item.name,item]));
 assert(erofsByName.size===2,'Expected exactly two supplemental EROFS APEX payloads');
 for(const row of apexVintfV1.groups['donor-system'].filter(x=>x.status==='UNSCANNED_EROFS')){
  const e=erofsByName.get(row.package);
  assert(e&&e.source===row.source&&e.sourceSha256===row.sourceSha256&&e.payloadSha256===row.payload.sha256,
   'Supplemental EROFS APEX provenance mismatch '+row.package);
  assert(e.fsckExtractExit===0&&e.originalErofsMagic===true,'EROFS APEX extraction not verified');
 }
 const virt=erofsByName.get('com.android.virt.apex');
 const runtime=erofsByName.get('com.android.runtime.apex');
 assert(virt&&runtime&&runtime.vintfStatus==='NO_ETC_VINTF'&&runtime.vintf.length===0,
   'Original runtime EROFS APEX status changed');
 assert(virt.vintfStatus==='FOUND_XML'&&virt.vintf.length===1,'Original virtualization EROFS VINTF inventory changed');
 const virtXml=virt.vintf[0];
 assert(virtXml.path==='etc/vintf/virtualizationservice.xml'&&virtXml.validXml&&virtXml.xmlRoot==='manifest'
  &&virtXml.bytes===367&&virtXml.sha256==='24fe8c0384583e2ba1cde204ac9083699650ebcd7199884c81cd1b30ce525d76'
  &&virtXml.schedulerMention===false,'VINTF virtualization XML evidence changed');
 assert(!officialStage.files.some(f=>f.path.includes('virtualizationservice.xml')),
   'Official stage changed; reassess APEX activation injection before claiming consistency');
 gate('SCOPED APEX PAYLOAD VINTF PROVENANCE','PASS_SOURCE_ONLY',
  '73/73 original system+system_ext APEX source SHA256 checked; 71 ext4 no etc/vintf, 2 EROFS fsck verified with one valid virtualization AIDL framework VINTF fragment (not scheduler); NOT apexd activation or checkvintf');
 const patch=json('work/compat-lab/patchset-v1/manifest.json');
 const six=verifyList(patch,'work/compat-lab/patchset-v1');
 assert(patch.status==='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH','patchset unexpectedly marked deployable');
 gate('EXPERIMENTAL PATCHSET HASHES','PASS',six.n+' files, '+six.bytes+' bytes verified, NOT_FLASHABLE');
 const patchV2=json('work/compat-lab/patchset-v2/manifest.json');
 assert(patchV2.status==='BLOCKED_DO_NOT_INTEGRATE_OR_FLASH'&&patchV2.doNotDeploy===true,'Patchset v2 must be blocked');
 const seven=verifyList(patchV2,'work/compat-lab/patchset-v2');
 assert(seven.n===7,'Patchset v2 must contain exactly seven source files');
 for(const e of patchV2.files){
  assert(sha(get(e.source))===e.sha256,'Patchset v2 source changed: '+e.source);
 }
 gate('EXPERIMENTAL NATIVE-SOURCE PATCHSET V2 HASHES','PASS',seven.n+' staged files and original source hashes verified; NOT_FLASHABLE');
 const inv=json('logs/compat-lab/vintf-static-inventory.json');
 assert(inv.matrixAvailable===false,'Unmodified donor unexpectedly has FCM5');
 gate('UNMODIFIED DONOR FCM5 MATRIX','ABSENT','Donor has no level '+inv.deviceTargetLevel+' XML; matches previously verified source');
 const v2=json('logs/compat-lab/vintf-static-inventory-v2.json');
 assert(v2.matrixAvailable===true,'V2 must contain stock munch FCM5');
 assert(v2.deviceTargetLevel===inv.deviceTargetLevel,'Staged vendor target changed');
 const fcm5=v2.frameworkMatrixGaps.find(x=>x.level==='5');
 assert(!!fcm5 && fcm5.optionalPackageNames===64,'Unexpected FCM5 optional HAL inventory');
 gate('MUNCH STOCK FCM5 RESTAGED','PASS_FILE_ONLY','V2 contains level 5 with '+fcm5.optionalPackageNames+' optional package names, '+fcm5.optionalNotDeclaredByDeviceCount+' optional names absent in staged device manifest (not a failure)');
 gate('ANDROID17 + MUNCH FCM5 VALIDATION','UNKNOWN','Stock FCM5 matching level is a file-presence test; official libvintf and actual kernel/HAL matching not done');
 const mappingDelta=json('logs/compat-lab/mapping30-delta.json');
 assert(mappingDelta.length===3,'Missing stock/reference SELinux mapping30 comparison for system/system_ext/product');
 for(const row of mappingDelta){
  const source=get(row.files[0]),reference=get(row.files[1]);
  assert(sha(source)===row.stockSHA256&&sha(reference)===row.referenceSHA256,'Mapping30 input SHA256 changed for '+row.partition);
  assert(row.stockSHA256!==row.referenceSHA256,'Unexpected identical source/reference mapping: '+row.partition);
 }
 gate('MUNCH ORIGINAL SELINUX30 MAPPING PROVENANCE','PASS_FILE_ONLY','All 3 stock mappings and 3 KiProject modified mappings verified against saved SHA256, source files unchanged');
 gate('OFFICIAL LIBVINTF / CHECKVINTF','INCOMPATIBLE','Real android17-release checkvintf on checkvintf-input-v1: INCOMPATIBLE exit 65 (sepolicy 30.0 not accepted by donor device FCM; 18 munch vendor HIDL instances in no framework matrix). /apex mapped empty, SKU properties empty, non-Soong build');
 const selinuxBaseline=json('logs/compat-lab/selinux-baseline-differential.json');
 assert(selinuxBaseline.status==='HOST_PREBUILT_SELINUX_DIAGNOSTIC_ONLY','Baseline not a diagnostic-only report');
 for(const [index,expected] of [203,314,316].entries()){
  const run=selinuxBaseline.runs[index];
  assert(run.total===expected&&run.sha256===sha(get(run.file)),'SELinux baseline compiler evidence changed');
 }
 gate('ORIGINAL MUNCH STRICT CONTROL','FAIL_DIAGNOSTIC_ONLY','Original stock Android14 munch system + vendor + stock mapping also triggers 203 strict compiler diagnostics; ad hoc prebuilt CIL checking is not AOSP source/CTS neverallow compliance');
 const labs=[
  ['munch China','logs/compat-lab/debian-3_11/secilc-run.log'],
  ['KiProject vendor','logs/compat-lab/reference-vendor-3_11/secilc-run.log'],
  ['stock munch mapping','logs/compat-lab/stock-munch-mapping-3_11/secilc-run.log']
 ];
 for(const [label,p] of labs){
  const raw=fs.readFileSync(get(p));
  const text=(raw[0]===0xff&&raw[1]===0xfe)?raw.toString('utf16le'):raw.toString('utf8');
  assert(text.includes('RESULT strict FAIL'),'Missing strict failure '+p);
  assert(text.includes('RESULT runtime_like PASS'),'Missing runtime-like pass '+p);
  gate('SELINUX STRICT - '+label.toUpperCase(),'FAIL_DIAGNOSTIC_ONLY','secilc3.11 ad hoc strict compilation of prebuilt policy fails, but stock munch baseline also fails; not a standalone Android CTS/source neverallow verdict');
  gate('SELINUX -N LINK - '+label.toUpperCase(),'PASS_DIAGNOSTIC_ONLY','secilc3.11 -N links ephemeral policy; this can be the AOSP cross-version Treble linking mode, not source-policy/CTS compliance');
 }
 const diff=json('logs/compat-lab/vendor-differential.json');
 assert(diff.chinaTotal===316&&diff.referenceTotal===316&&diff.exactExpressionCommon===316,'unexpected compiler differential');
 gate('SELINUX VENDOR DIFFERENTIAL','OBSERVED','316/316 normalized neverallow diagnostics identical across both vendors');
 const mappingComparison=json('logs/compat-lab/mapping30-compiler-comparison.json');
 assert(mappingComparison.stock.neverallowBlocks===314&&mappingComparison.kiProject.neverallowBlocks===316,'Unexpected SELinux mapping differential counts');
 assert(mappingComparison.matchingSemanticCompilerDiagnostics===302,'Unexpected semantic mapping diagnostic overlap');
 gate('SELINUX STOCK VERSUS KIPROJECT MAPPING','OBSERVED','Stock314 and KiProject316 strict errors, 302 common, 12 stock-only, 14 KiProject-only; both -N compile');
 assert(selinuxBaseline.comparisons[0].uniqueRulesOnlyInTest===226&&selinuxBaseline.comparisons[1].uniqueRulesOnlyInTest===227,'SELinux stock-vs-donor diagnostic differential changed');
 gate('SELINUX STOCK VS ANDROID17 DIFFERENTIAL','OBSERVED','Stock original 203, donor with stock mapping 314 and KiProject mapping 316 strict diagnostics; exact CIL expressions vary with Android platform attribute versions (226/227 unique test-only expressions), not a count of new vulnerabilities');
 seLog('init-stock-munch.txt',0,203);
 seLog('init-hybrid-no-mapping.txt',255);
 seLog('init-hybrid-patchset-v2.txt',0,316);
 seLog('init-hybrid-patchset-v4.txt',0,316);
 // Independently rederive V4 CIL byte-for-byte on Node even when Python is absent.
 // The original Python verifier runs as a second check when installed.
 const cpPython=require('child_process');
 cpPython.execFileSync(process.execPath,
   [get('tools/compat-lab/verify-selinux-v4-portable.js')],{stdio:'pipe'});
 try {
  cpPython.execFileSync('python',['-I',get('tools/compat-lab/stage-patchset-selinux-v4.py'),'--verify'],{stdio:'pipe'});
 } catch(e) {
  if(e.code!=='ENOENT')throw e;
 }
 const splitCheck=json('logs/compat-lab/secilc-a17/mapping-split-check.json');
 assert(splitCheck.candidates.v4.missingPairs===0&&splitCheck.candidates.kiproject_v2.missingPairs===8&&splitCheck.candidates.stock_munch_a14.missingPairs===16,'Mapping split-type check changed');
 gate('SELINUX INIT-EQUIVALENT POLICY COMPILE (AOSP A17 SECILC)','PASS_COMPILE_ONLY','secilc -m -M true -G -N -c 30 as in pinned init/selinux.cpp: stock 0, hybrid without 30.0 mapping 255, hybrid + patchset-v2 0, hybrid + patchset-v4 0. Compile success only; no runtime denial evidence');
 gate('SELINUX 30.0 MAPPING SPLIT-TYPE COVERAGE (PATCHSET V4)','PASS_STATIC','Types split after Android 14 per donor official 34.0.cil missing from B_30_0: stock mapping 16, KiProject 8, patchset-v4 0');
 gate('SELINUX OFFICIAL SOURCE AND CTS NEVERALLOW COMPLIANCE','UNKNOWN','AOSP android17 has no official 30.0 mapping (compat/prebuilts start at 31.0); init compiles with -N so neverallow is not evaluated at boot; strict diagnostics with the same tool: stock 203, hybrid 316 — not a compliance verdict; treble_sepolicy_tests and CTS not run');
 const elf=json('logs/compat-lab/vndk30-elf-audit.json');
 const a=elf.architectures.lib,b=elf.architectures.lib64;
 assert(a.filesParsed===286&&b.filesParsed===286&&elf.errors.length===0,'VNDK ELF incomplete');
 assert(a.classes.ELF32===286&&b.classes.ELF64===286,'VNDK ELF bitness mismatch');
 gate('VNDK 30 ELF STRUCTURE','PASS_DIAGNOSTIC_ONLY','286 ARM ELF32 + 286 AArch64 ELF64, no parsing errors; dependencies captured');
 const stockVndk=json('logs/compat-lab/munch-stock-vndk30-elf-audit.json');
 assert(stockVndk.architectures.lib.filesParsed===286&&stockVndk.architectures.lib64.filesParsed===286&&stockVndk.errors.length===0,'Stock VNDK ELF incomplete');
 const apexDiff=json('logs/compat-lab/vndk30-stock-vs-kiproject.json');
 assert(apexDiff.sources.stock.apexSHA256===stockVndk.sourceApexSha256,'Stock VNDK APEX source hash mismatch');
 assert(apexDiff.sources.KiProject.apexSHA256===elf.sourceApexSha256,'KiProject VNDK APEX source hash mismatch');
 assert(apexDiff.sources.stock.pubkeySha256===apexDiff.sources.KiProject.pubkeySha256,'APEX public keys unexpectedly different');
 gate('ORIGINAL MUNCH VNDK 30 ELF PROVENANCE','PASS_DIAGNOSTIC_ONLY','Stock APEX 286 ARM32 and 286 ARM64 ELF parsed, ZIP CRC PASS, original source hashes matched');
 const avb=json('logs/compat-lab/avb-signature-and-key-report.json');
 assert(avb.status==='SIGNED_PAYLOAD_AND_PACKAGED_PUBLIC_KEY_MATCH_NOT_ANDROID17_TRUST','AVB report state unexpectedly changed');
 assert(avb.toolSha256===sha(get('tools/compat-lab/aosp-avbtool.py')),'Official AOSP avbtool source changed');
 for(const [name,source] of [
  ['munch-stock',apexDiff.sources.stock],['kiproject',apexDiff.sources.KiProject]]){
  const verified=avb.images[name];
  assert(verified&&verified.pubkeyExactMatch&&verified.officialSignatureVerified&&verified.hashtreeVerified,'AVB verification not PASS for '+name);
  assert(verified.payloadSha256===source.payloadSha256,'Payload hash mismatch in AOSP AVB verification for '+name);
  assert(verified.packagedPubkeySha256===source.pubkeySha256,'Embedded public key hash mismatch for '+name);
 }
 gate('APEX AVB PAYLOAD SIGNATURES AND HASHTREES','PASS_DIAGNOSTIC_ONLY','Official AOSP avbtool RSA4096 signatures and sha256 hashtrees PASS for stock and KiProject VNDK30; embedded keys match packaged apex_pubkey');
 const apk=json('logs/compat-lab/vndk30-apk-signatures.json');
 assert(apk.status==='APK_SIGNATURE_VALID_NO_PLATFORM_TRUST_CLAIM'&&apk.packages.length===2,'Unexpected outer APK signing report');
 const outerFingerprints=new Set();
 for(const pkg of apk.packages){
  const expected=pkg.label==='munch-stock'?apexDiff.sources.stock.apexSHA256:
   pkg.label==='kiproject'?apexDiff.sources.KiProject.apexSHA256:null;
  assert(expected&&pkg.sha256===expected,'Outer APK verified source mismatch '+pkg.label);
  for(const [i,sdk] of [30,37].entries()){
   const result=pkg.results[i];
   assert(result&&result.minimumSdkVersion===sdk&&result.verified&&result.v3Scheme,'Outer APK verify scheme FAILED '+pkg.label+' API'+sdk);
   outerFingerprints.add(result.certificateSha256);
  }
 }
 assert(outerFingerprints.size===1,'Stock and KiProject signing certificates unexpectedly differ');
 gate('VNDK30 OUTER APK SIGNATURE VALIDITY','PASS_DIAGNOSTIC_ONLY','Official SDK apksigner verified v3 at API30 and API37 for both APEXs, matching Xiaomi signing certificate SHA256');
 const donorVndk34=json('logs/compat-lab/donor-vndk34-apk-signer.json');
 assert(donorVndk34.status==='SIGNED_APK_CERTIFICATE_MATCH_ONLY_NOT_ANDROID17_APEX_TRUST','Unexpected donor VNDK34 signer audit state');
 assert(donorVndk34.sourceApexSha256===sha(get('work/compat-lab/donor-system_ext-full/apex/com.android.vndk.v34.apex')),'Donor VNDK34 source SHA changed');
 assert(donorVndk34.apkVerifiedAtApi37&&donorVndk34.v3SignatureVerified,'Donor VNDK34 APK signature verification missing');
 assert(outerFingerprints.has(donorVndk34.signerCertificateSha256),'Donor Xiaomi17 VNDK34 APK signer differs from munch VNDK30');
 gate('ANDROID17 DONOR VNDK34 MATCHES VNDK30 APK CERTIFICATE','PASS_DIAGNOSTIC_ONLY','Original Xiaomi17 Android17 VNDK34 APK v3 signer certificate SHA256 equals munch and KiProject VNDK30; runtime APEX trust not established');
 const donorAvb=json('logs/compat-lab/donor-vndk34-avb-key-comparison.json');
 assert(donorAvb.sourceApexSha256===donorVndk34.sourceApexSha256,'AVB and APK donor source SHA differs');
 assert(donorAvb.aospToolSha256===avb.toolSha256,'Donor AOSP tool SHA differs');
 assert(donorAvb.officialAospVbmetaSignaturePass&&donorAvb.officialAospHashtreePass&&donorAvb.packagedMatchesVbmeta,'Donor VNDK34 AVB payload verification missing');
 assert(donorAvb.priorMunchStockVndk30AvbPublicKeySha256===avb.images['munch-stock'].packagedPubkeySha256,'AVB donor vs stock source baseline differs');
 assert(donorAvb.matchesMunchStockVndk30AvbPublicKey===false,'Unexpected equal donor VNDK34 / stock VNDK30 AVB keys');
 gate('DONOR VNDK34 APEX AVB PAYLOAD','PASS_DIAGNOSTIC_ONLY','AOSP avbtool VNDK34 RSA signature, sha256 hashtree and packaged-to-embedded pubkey all PASS');
 gate('DONOR VNDK34 VS STOCK VNDK30 AVB KEYS','OBSERVED','Different signed AVB public keys despite identical outer APK signer; Android17 trust of VNDK30 key still UNKNOWN');
 const apexdSrc=fs.readFileSync(get('work/compat-lab/aosp-a17-evidence/system_apex__apexd_apexd.cpp'),'utf8');
 assert(apexdSrc.includes('ret.push_back("com.android.vndk.v" + vendor_vndk_ver);')&&apexdSrc.includes('apex_file.VerifyApexVerity(apex_file.GetBundledPublicKey())'),'apexd evidence file content unexpected');
 assert(/^ro\.vndk\.version=30$/m.test(fs.readFileSync(get('logs/vintf/unpacked/munch-vendor/default.prop'),'utf8')),'munch vendor ro.vndk.version is not 30');
 gate('APEX APK PLATFORM TRUST AND ANDROID17 LINKER','SOURCE_LEVEL_ONLY','Pinned android17 apexd source bootstrap-activates com.android.vndk.v<ro.vndk.version> (munch vendor: 30) and verifies a preinstalled APEX against its own bundled key; apexd not executed, linkerconfig/namespaces and library ABI untested');
 const deviceMatrix=json('logs/compat-lab/framework-device-matrix-audit.json');
 const donorFramework=deviceMatrix.frameworks['pudding-Android17-donor'];
 const stockFramework=deviceMatrix.frameworks['munch-Android14-stock'];
 assert(deviceMatrix.vndkRequested.includes('30')&&stockFramework.vndkRequirementDeclared===true,'Original munch device VNDK30 source unexpectedly absent');
 assert(donorFramework.vndkRequirementDeclared===false&&donorFramework.vndkDeclared.includes('34'),'Unexpected Android17 VNDK declarations');
 assert(donorFramework.missingRequiredHalDeclarations.length===1,'Unexpected fragment-aware donor HIDL manifest inventory');
 assert(stockFramework.missingRequiredHalDeclarations.length===0,'Unexpected fragment-aware original stock HIDL inventory');
 assert(stockFramework.unparseableFragments.length===2,'Unexpected original stock XML fragment anomaly count');
 for(const fragment of stockFramework.unparseableFragments){
  assert(fragment.source.startsWith('/stock/'),'Invalid fragment source prefix');
  assert(sha(get('logs/vintf/unpacked/'+fragment.source.slice('/stock/'.length)))===fragment.sha256,'Malformed source changed '+fragment.source);
 }
 gate('DONOR FRAMEWORK VNDK30 DECLARATION','ABSENT','Munch device requires VNDK30; donor system_ext declares 34 only, stock munch and KiProject declare 30');
 gate('DONOR LEGACY FRAMEWORK HAL DECLARATIONS','OBSERVED','Including 19 framework XML fragments resolves hidl.allocator; 1 missing HIDL declaration remains (schedulerservice); APEX fragments still untested');
 const scheduler=json('logs/compat-lab/schedulerservice-abi-audit.json');
 const schedulerNames=['android.frameworks.schedulerservice@1.0.so','libschedulerservicehidl.so'];
 assert(scheduler.missingStockSchedulerLibrariesInDonor.length===2,'Scheduler library absence inventory changed');
 assert(schedulerNames.every(x=>scheduler.missingStockSchedulerLibrariesInDonor.includes(x)),'Missing required scheduler stock libs');
 let schedulerNeeded=0;
 for(const x of schedulerNames){
  const source=scheduler.stockSources[x];
  assert(source&&source.ELF==='ELF64 AArch64','Stock scheduler ELF source missing '+x);
  assert(sha(get('work/compat-lab/stock-system-full/system/lib64/'+x))===source.sha256,'Stock scheduler source changed '+x);
  schedulerNeeded+=source.needed.length;
 }
 assert(schedulerNeeded===17,'Unexpected scheduler DT_NEEDED count');
 gate('ORIGINAL MUNCH SCHEDULERSERVICE ELF STRUCTURE','PASS_DIAGNOSTIC_ONLY','2 original stock ARM64 HIDL files verified by SHA256 and SONAME, 17 DT_NEEDED entries inventoried against donor lib64 lists');
 const symbols=json('logs/compat-lab/schedulerservice-symbol-audit.json');
 const versions=json('logs/compat-lab/schedulerservice-symbol-versions.json');
 assert(symbols.status==='STATIC_SYMBOL_NAME_DIAGNOSTIC_NOT_RUNTIME_ABI_PASS','Unexpected scheduler symbol audit status');
 assert(versions.status==='STATIC_VERSIONED_SYMBOL_DIAGNOSTIC_NOT_ANDROID_LINKER_PASS','Unexpected GNU symbol-version audit status');
 for(const [lib,expectedUndefined,expectedVersioned] of [
  ['android.frameworks.schedulerservice@1.0.so',146,7],
  ['libschedulerservicehidl.so',31,1]]){
  assert(symbols.stockLibraries[lib].sourceSha256===scheduler.stockSources[lib].sha256,'Stock scheduler source mismatch in symbol audit');
  assert(symbols.stockLibraries[lib].undefinedDynamicSymbols===expectedUndefined,'Unexpected scheduler name count');
  assert(symbols.stockLibraries[lib].missingAfterTheoreticalStockSchedulerOverlay===0,'Missing GNU symbol names');
  assert(versions.perLibrary[lib].undefinedCount===expectedUndefined&&versions.perLibrary[lib].versionedUndefinedCount===expectedVersioned,'GNU symbol version count differs');
  assert(versions.perLibrary[lib].unresolvedWithOverlayCount===0,'Missing GNU version-qualified symbol names');
 }
 const runtimeSource=json('logs/compat-lab/donor-runtime-apex-source.json');
 assert(runtimeSource.format==='EROFS'&&runtimeSource.files['apex_payload.img'].bytes===12853248,'Runtime APEX payload provenance changed');
 assert(runtimeSource.sourceSha256===sha(get('work/compat-lab/donor-system-full/system/apex/com.android.runtime.apex')),'Runtime APEX original source SHA changed');
 for(const lib of ['libc.so','libm.so','libdl.so']){
  const provider=get('work/compat-lab/donor-runtime-root/lib64/bionic/'+lib);
  assert(symbols.runtimeBionicProviders[lib].sha256===sha(provider),'Bionic source SHA changed '+lib);
  assert(versions.providers[lib]===sha(provider),'Version-qualified Bionic provenance differs '+lib);
 }
 gate('SCHEDULER GNU SYMBOL NAME PROVENANCE','PASS_DIAGNOSTIC_ONLY','177 stock scheduler HIDL undefined dynamic symbols found across donor framework + real Android17 Runtime APEX Bionic with theoretical stock overlay (0 missing names)');
 gate('SCHEDULER GNU VERSION-QUALIFIED SYMBOLS','PASS_DIAGNOSTIC_ONLY','8 @LIBC version-qualified scheduler symbols matched donor Android17 Bionic @@LIBC exports, 0 unresolved GNU version-qualified names; no dynamic-linker proof');
 const schedRefs=fs.readFileSync(get('logs/compat-lab/runtime/munch-vendor-schedulerservice-refs.txt'),'utf8').trim().split(/\r?\n/);
 assert(schedRefs.length===1&&schedRefs[0]==='./etc/vintf/compatibility_matrix.xml','munch vendor schedulerservice reference list changed');
 gate('DONOR SCHEDULERSERVICE RUNTIME/ABI','LOW_RISK_STATIC_ONLY','AOSP android17 no longer ships schedulerservice (no frameworks/native/services/schedulerservice; startHidlServices only configures a thread pool). In the extracted munch vendor (3631 files) the only file mentioning it is etc/vintf/compatibility_matrix.xml; android17 checkvintf does not require it. Runtime untested');
 gate('STOCK VINTF MALFORMED XML FRAGMENTS','OBSERVED','Two Qualcomm stock system_ext files contain C-style header comments rather than valid XML, logged with SHA256 without patching');
 gate('COMPLETE APEX AND DEVICE MATRIX RUNTIME MATCH','UNKNOWN','Partial HIDL name/version inventory is not official libvintf matching; APEX/ODM runtime fragments and services still unknown');
 const kernel=json('logs/munch-kernel-audit.json');
 const ik=json('logs/compat-lab/munch-kernel-ikconfig-audit.json');
 const kc=json('logs/compat-lab/munch-fcm5-kernel-config.json');
 assert(ik.extracted===true&&ik.configCount===5274,'Embedded IKCONFIG extraction incomplete');
 assert(ik.kernelSha256===kernel.sha256,'Embedded IKCONFIG boot kernel SHA changed');
 assert(sha(get('logs/compat-lab/munch-kernel-extracted.config'))===ik.configSha256,'Extracted kernel config SHA changed');
 assert(kc.sourceConfigSha256===ik.configSha256,'FCM5 Kconfig source SHA mismatch');
 assert(kc.sourceMatrixSha256===sha(get('work/compat-lab/vintf-staging-v2/system/etc/vintf/compatibility_matrix.5.xml')),'FCM5 matrix SHA mismatch');
 assert(kc.kernelRelease===kernel.linuxRelease,'Kernel version source mismatch');
 gate('KERNEL EMBEDDED IKCONFIG PROVENANCE','PASS','Extracted '+ik.configCount+' real Kconfig entries from verified stock boot kernel, SHA256 checked');
 assert(kc.result==='STATIC_CONFIG_PASS'&&kc.totalApplicableRequirements===262&&kc.mismatchedRequirements===0&&kc.applicableFragmentCount===5,'Unexpected FCM5 static kernel config result');
 gate('MUNCH STOCK FCM5 KERNEL REQUIREMENTS','PASS_DIAGNOSTIC_ONLY','Stock Linux 4.19.157 >= 4.19.110; 262 applicable FCM5 config conditions matched, 0 mismatches; not official libvintf');
 gate('ACTUAL DEVICE RUNTIME KERNEL CONFIG','UNKNOWN','Stock boot embedded config verified; no connected device to confirm runtime kernel/loaded modules/HALs');
 gate('TARGET KERNEL BUILD STRING','OBSERVED',kernel.linuxRelease+' in verified stock boot image');
 // Android 17 netbpfload kernel minimum versus the stock munch kernel (logs/compat-lab/kernel-a17-report.md).
 const nbl=json('logs/compat-lab/kernel/donor-netbpfload-strings.json');
 assert(nbl.netbpfloadSha256==='c6b2fdb0f68a8678899bbd395546b77f6595c13109f50ccf380d1842f28db5f5'&&nbl.kernelRequirementStrings.includes('Android 25Q4 requires kernel 5.10.'),'donor netbpfload evidence changed');
 const nblSrc=fs.readFileSync(get('work/compat-lab/aosp-a17-evidence/packages_modules_Connectivity__bpf_loader_NetBpfLoad.cpp'),'utf8');
 assert(/isAtLeast25Q4 && !isAtLeastKernelVersion\(5, 10\)\) \{\s+ALOGE\("Android 25Q4 requires kernel 5\.10\."\);\s+return 7;/.test(nblSrc),'AOSP NetBpfLoad kernel gate not found');
 assert(/^4\.19\.157/.test(fs.readFileSync(get('work/compat-lab/checkvintf-input-v1/kernel/release.txt'),'utf8')),'stock kernel release unexpected');
 gate('ANDROID17 NETBPFLOAD KERNEL MINIMUM (STOCK 4.19.157)','FAIL','Donor com.android.tethering netbpfload contains the AOSP gates: kernel < 5.10 => exit 7 for 25Q4+ platforms; netbpfload.rc then waits forever for bpf.progs_loaded / reboots. Stock munch kernel is 4.19.157. Static evidence, not executed');
 const eroLayout=json('logs/compat-lab/kernel/munch-4.19-vs-a17-fcm7-5.10.json');
 assert(eroLayout.status==='DIAGNOSTIC_ONLY_CROSS_VERSION'&&eroLayout.notSatisfied.length===14,'kernel config gap diagnostic changed');
 gate('KERNEL CONFIG GAP VS ANDROID17 FCM7 5.10 (DIAGNOSTIC)','DIAGNOSTIC','253/267 unconditional 5.10 requirements met by the 4.19.157 config; 14 not (e.g. NET_ACT_BPF, NET_CLS_MATCHALL, NET_SCH_TBF). Cross-version comparison, not a libvintf verdict');
 // Kernel trial build v1 (LineageOS lineage-24.0 + opt-in uname override). NOT FOR FLASHING.
 const kb=fs.readFileSync(get('work/compat-lab/kernel-build-v1/build-info.txt'),'utf8');
 const kImg='e2000f338360093cbad68533c1787c5fe78b22709fb977851387314ba23b9553';
 assert(kb.includes('image_sha256='+kImg)&&kb.includes('kernelrelease=4.19.325')&&kb.includes('PC_TRIAL_BUILD_NOT_FOR_FLASHING'),'kernel build info unexpected');
 assert(sha(get('work/compat-lab/kernel-build-v1/Image'))===kImg,'kernel Image changed');
 const kCfg=fs.readFileSync(get('work/compat-lab/kernel-build-v1/config'),'utf8');
 assert(/^CONFIG_BPFLOADER_UNAME_OVERRIDE=y$/m.test(kCfg)&&/^CONFIG_BPFLOADER_UNAME_RELEASE="5\.10\.199"$/m.test(kCfg)&&/^CONFIG_NET_ACT_BPF=y$/m.test(kCfg),'kernel config lacks project options');
 const kGap=json('logs/compat-lab/kernel/kernel-build-v1-vs-a17-fcm7-5.10.json');
 assert(kGap.notSatisfied.length===0&&kGap.satisfied===267,'trial kernel config no longer meets FCM7 5.10 list');
 runLog('run-test-images-v1-kernel-v1.txt',0,'COMPATIBLE');
 gate('KERNEL TRIAL BUILD V1 (NOT FOR FLASHING)','PASS_BUILD_ONLY','LineageOS lineage-24.0 sm8250 kernel 4.19.325 for munch + opt-in uname override (5.10.199 for root netbpfload/bpfloader/uprobestats): builds with clang 16; 267/267 unconditional FCM7 5.10 config requirements; checkvintf with this config COMPATIBLE. Image only: no boot.img/dtbo, vendor .ko incompatible by version, display variant unverified, never booted');
 const vendorKmod=json('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json');
 assert(vendorKmod.status==='READ_ONLY_VENDOR_KERNEL_MODULE_BOOT_PREFLIGHT_BLOCKED'
   &&vendorKmod.moduleCount===44&&vendorKmod.initCommands.length===28
   &&vendorKmod.allModulesVermagicTrialCompatible===false
   &&vendorKmod.modules.every(x=>x.vermagic.startsWith('4.19.157-perf')),
   'Original munch module ABI audit provenance changed');
 gate('STOCK VENDOR MODULE ABI VERSUS TRIAL KERNEL','INCOMPATIBLE_STATIC',
   '44 stock vendor modules have 4.19.157-perf modversions, zero directly match trial 4.19.325; 28 init insmod/modprobe lines. Built-in driver substitution and runtime still unverified');
 const k2CfgRel='work/compat-lab/kernel-build-v2/config';
 if(fs.existsSync(get(k2CfgRel))){
   const k2Cfg=fs.readFileSync(get(k2CfgRel),'utf8');
   const v1Lines=new Set(kCfg.trim().split(/\r?\n/)),v2Lines=new Set(k2Cfg.trim().split(/\r?\n/));
   const removed=[...v1Lines].filter(x=>!v2Lines.has(x)).sort();
   const added=[...v2Lines].filter(x=>!v1Lines.has(x)).sort();
   assert(JSON.stringify(removed)===JSON.stringify(['CONFIG_RMNET_PERF=m','CONFIG_RMNET_SHS=m'])
     &&JSON.stringify(added)===JSON.stringify(['CONFIG_RMNET_PERF=y','CONFIG_RMNET_SHS=y']),
     'Kernel v2 changed more than the two intended RMNET module options');
   const k2InfoRel='work/compat-lab/kernel-build-v2/build-info.txt';
   if(fs.existsSync(get(k2InfoRel))){
     const k2Info=fs.readFileSync(get(k2InfoRel),'utf8');
     const k2Hash=k2Info.match(/^image_sha256=([a-f0-9]{64})$/m);
     const k2ConfHash=k2Info.match(/^config_sha256=([a-f0-9]{64})$/m);
     assert(k2Hash&&k2ConfHash&&k2Info.includes('kernelrelease=4.19.325')
       &&k2Info.includes('PC_TRIAL_BUILD_V2_NOT_FOR_FLASHING')
       &&k2Info.includes('config_rmnet_perf=CONFIG_RMNET_PERF=y')
       &&k2Info.includes('config_rmnet_shs=CONFIG_RMNET_SHS=y'),
       'Kernel v2 build-info incomplete or unsafe status');
     assert(sha(get('work/compat-lab/kernel-build-v2/Image'))===k2Hash[1]
       &&sha(get(k2CfgRel))===k2ConfHash[1]
       &&fs.statSync(get('work/compat-lab/kernel-build-v2/System.map')).size>0,
       'Kernel v2 Image/config/System.map outputs do not match build-info');
     gate('KERNEL V2 RMNET BUILTIN IMAGE (NO FLASH)','PASS_BUILD_ONLY',
       '4.19.325 kernel Image rebuilt with only CONFIG_RMNET_PERF and CONFIG_RMNET_SHS changed from m to y; Image/config SHA256 and System.map verified; no actual phone boot, BPF/ABI or mobile-data proof');
   } else {
     gate('KERNEL V2 RMNET BUILTIN IMAGE (NO FLASH)','BUILD_IN_PROGRESS',
       'Verified exactly two intended RMNET config changes, but no completed v2 Image/build-info; do not assume kernel compiled or modem supported');
   }
 } else {
   gate('KERNEL V2 RMNET BUILTIN IMAGE (NO FLASH)','NOT_STARTED',
     'No v2 kernel config yet. No Image/boot/flash readiness');
 }
 const modInit=json('logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json');
 assert(modInit.status==='READ_ONLY_INIT_MODULE_COMPATIBILITY_BLOCKED'
   &&modInit.trialKernelImageSha256==='3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5'
   &&modInit.stats.initCommands===28&&modInit.stats.moduleReferences===54
   &&modInit.stats.rmnetPerfShsReferences===12
   &&modInit.stats.rmnetBuiltinUnloadRequests===4
   &&modInit.stats.rmnetBuiltinParamLoadRequests===4
   &&modInit.notFlashable===true&&modInit.phoneModified===false,
   'Vendor init module semantics audit missing, incomplete or unexpectedly marked safe');
 gate('ORIGINAL VENDOR INIT MODPROBE VS KERNEL V2 BUILTIN','INCOMPATIBLE_STATIC',
   'Original vendor init still has 12 RMNET PERF/SHS module references, including 4 unload and 4 modprobe parameter commands, while v2 drivers are built-in. Audio/fingerprint legacy KO and init triggers also unverified; source-only, not a boot failure proof');
 const initTriggers=json('logs/compat-lab/kernel/init-module-trigger-context-v1.json');
 assert(initTriggers.status==='READ_ONLY_VENDOR_INIT_TRIGGER_RECONCILIATION'
   &&initTriggers.initCommandCount===28&&initTriggers.triggerPhaseCounts.EARLY_INIT===1
   &&initTriggers.triggerPhaseCounts.BOOT===6&&initTriggers.triggerPhaseCounts.POST_FS===4
   &&initTriggers.triggerPhaseCounts.PROPERTY_CONDITIONAL===17
   &&initTriggers.cases.some(x=>x.phase==='EARLY_INIT'&&x.modules.includes('audio_q6_pdr'))
   &&initTriggers.cases.some(x=>x.phase==='BOOT'&&x.modules.includes('rmnet_ctl'))
   &&initTriggers.sourceOrPhoneModified===false&&initTriggers.notFlashable===true,
   'Vendor init trigger provenance changed or incorrectly claims boot-readiness');
 gate('VENDOR INIT EARLY AUDIO AND BOOT RMNET TRIGGERS','INCOMPATIBLE_STATIC',
   'Exact stock vendor rc sources show early-init requesting 26 audio modules, boot triggering RMNET core/WLAN, and property-driven PERF/SHS module actions. 4.19.157 KO cannot be reused on trial 4.19.325 without compatibility work; runtime failures not yet measured');
 const m6mod=json('logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json');
 const m6sum=m6mod.summary;
 assert(m6mod.status==='M6_ORIGINAL_44_KO_DEPENDENCY_AND_28_INIT_TRIGGER_SOURCE_RECONCILED_BOOT_BLOCKED'
   &&m6mod.trialKernelImageSha256===modInit.trialKernelImageSha256
   &&m6mod.sourceReportSha256.inventory===sha(get('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json'))
   &&m6mod.sourceReportSha256.init===sha(get('logs/compat-lab/kernel/init-kmod-vs-kernel-v2-v1.json'))
   &&m6mod.sourceReportSha256.triggers===sha(get('logs/compat-lab/kernel/init-module-trigger-context-v1.json'))
   &&m6mod.sourceReportSha256.audio===sha(get('logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json'))
   &&Object.entries(m6mod.originalInitFileSha256).length===7
   &&Object.entries(m6mod.originalInitFileSha256).every(([p,h])=>sha(get('logs/vintf/unpacked/munch-vendor/'+p))===h)
   &&m6sum.stockModuleCount===44&&m6sum.sourceModulesDepRows===44
   &&m6sum.sourceModulesLoadRows===44&&m6sum.sourceDependencyEdges===131
   &&m6sum.sourceDependencyCycles===0&&m6sum.loadBeforeDependenciesCount===23
   &&m6sum.initCommandCount===28&&m6sum.initModuleReferences===54
   &&m6sum.earlyInitAudioModules===26&&m6sum.earlyInitDependencyClosureCount===29
   &&m6sum.earlyInitExtraDependencies===3
   &&m6sum.stockOriginalVermagicIncompatibleCount===44
   &&m6sum.builtInCandidateAudioModules===26
   &&m6sum.rmnetBuiltInUnloadCommands===4&&m6sum.rmnetBuiltInParameterCommands===4
   &&m6sum.explicitInitReferencedStockKoCount===34
   &&m6sum.uniqueNonStockModuleNameCount===5
   &&m6sum.phases.EARLY_INIT===1&&m6sum.phases.BOOT===6
   &&m6sum.phases.POST_FS===4&&m6sum.phases.PROPERTY_CONDITIONAL===17
   &&m6mod.commands.length===28&&m6mod.modules.length===44
   &&m6mod.sourceModulesDepPreviewOnly===true
   &&m6mod.sourceModulesLoadPreviewOnly===true
   &&m6mod.modulesLoadActuallyExecutedOnDevice===false
   &&m6mod.noInitOrKernelModified===true&&m6mod.phoneAccess===false
   &&m6mod.notFlashable===true,
   'M6 dependency/trigger provenance or fail-closed source inventory changed');
 gate('M6 STOCK 44 MODULE DEPENDENCY DAG AND INIT TRIGGER PROVENANCE','PASS_SOURCE_ONLY',
   'Audited modules.dep/load source has 44 KOs, 131 dependency edges and 23 load-before-dependency list observations; exact seven source rc SHA and 28 commands/54 references verified. Module loader execution unproven');
 assert(JSON.stringify([...m6mod.earlyInitAudio.extraDependencies].sort())===
     JSON.stringify(['audio_mbhc.ko','audio_swr_ctrl.ko','audio_wcd9xxx.ko'])
   &&m6mod.earlyInitAudio.runtimeReplacementVerified===false
   &&m6mod.modules.every(x=>x.trial4_19_325VermagicCompatible===false
     &&x.driverAbiOrRuntimeEquivalentProven===false)
   &&m6mod.commands.every(x=>x.driverBehaviorVerified===false
     &&x.bootFailureConfirmed===false&&x.safeToDeleteOrRewriteInitCommand===false)
   &&m6mod.hardwareRuntimeValidated===false
   &&m6mod.releaseDecision==='NO_GO_44_KO_ABI_AND_INIT_BUILTIN_SEMANTICS_UNVERIFIED',
   'M6 early audio / original 44 KO ABI status falsely promoted or source dependency changed');
 gate('M6 EARLY AUDIO 29-DEPENDENCY AND RMNET MODULE LOAD SAFETY VETO','HARDWARE_NO_GO',
   'Original 26 early-init audio requests expand to 29 source dependencies, including audio_mbhc, audio_swr_ctrl, audio_wcd9xxx. Builtin RMNET unload4 and parameter-load4 require init review; 44 stock KOs remain incompatible with 4.19.325. Source-only, no hardware boot or init removal approval');
 // Two bounded source audits must re-derive from original bytes on every QA run.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m6-three-audio-extras.js'),'--verify'],{stdio:'pipe'});
 const m6audio3=json('logs/compat-lab/kernel/m6-three-audio-extra-source-symbol-v2.json');
 assert(m6audio3.status==='M6_EARLY_AUDIO_THREE_TRANSITIVE_DEPENDENCY_SOURCE_BINDINGS_VERIFIED_NOT_RUNTIME'
   &&m6audio3.totalTransitiveExtras===3&&m6audio3.sourceBoundExtraCount===3
   &&m6audio3.sourceCoveragePercent===100&&m6audio3.deviceRuntimeCoveragePercent===0
   &&m6audio3.deviceRuntimeVerifiedCount===0
   &&m6audio3.pinnedGitBundleSha256===sha(get('research/kernel-m6-audio-pinned-v1.json'))
   &&m6audio3.trialKernelImageSha256===modInit.trialKernelImageSha256
   &&m6audio3.sourceRows.length===3
   &&m6audio3.sourceRows.every(x=>x.sourceCodeAndLinkerSymbolPathsFound===true
     &&x.originalModuleLoadSemanticsEquivalent===false&&x.codecProbeOnMunchValidated===false)
   &&m6audio3.legacyModule44AbiFixed===false&&m6audio3.earlyAudio29RuntimeResolved===false
   &&m6audio3.noImageBuilt===true&&m6audio3.phoneTouched===false&&m6audio3.notFlashable===true,
   'M6 pinned 3/3 audio source coverage wrongly marked runtime compatible');
 gate('M6 THREE EXTRA AUDIO DEPENDENCIES PINNED KBUILD + LINKED SYMBOLS','PASS_SOURCE_ONLY',
   '3/3 original transitive SoundWire, MBHC, WCD9xxx audio dependencies have pinned exact sm8250 commit Kbuild/Kona config plus linked kernel v2 symbols. Bounded source-only 100% for these three, device audio runtime 0%, legacy 44 KOs incompatible');
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m6-five-nonstock-init-names.js'),'--verify'],{stdio:'pipe'});
 const m6nonstock5=json('logs/compat-lab/kernel/m6-nonstock-five-init-module-source-triage-v1.json');
 assert(m6nonstock5.status==='M6_FIVE_NON_VENDOR_KO_INIT_REFERENCES_ALL_TRIAGED_NOT_DEVICE_READY'
   &&m6nonstock5.sourceListNames===5&&m6nonstock5.classifiedNames===5
   &&m6nonstock5.classificationCoveragePercent===100
   &&m6nonstock5.linkedConfigAndSymbolCandidates===3
   &&JSON.stringify([...m6nonstock5.unresolvedDirectSupportNames].sort())===
     JSON.stringify(['pronto_wlan.ko','rmnet_offload.ko'])
   &&m6nonstock5.rows.length===5&&m6nonstock5.rows.reduce((n,x)=>n+x.actionCount,0)===10
   &&m6nonstock5.rows.every(x=>x.sourceClassificationComplete===true
     &&x.modprobeEquivalentProven===false&&x.kernelHardwareRuntimeVerified===false)
   &&m6nonstock5.directKernelRuntimeCompatibleNames===0
   &&m6nonstock5.loadActionsRuntimeValidated===0
   &&m6nonstock5.phoneAccess===false&&m6nonstock5.originalImagesEdited===false&&m6nonstock5.notFlashable===true,
   'M6 5/5 unknown init module source classification missing or falsely runtime validated');
 gate('M6 FIVE NONSTOCK VENDOR INIT MODULE NAMES SOURCE TRIAGE','PASS_SOURCE_ONLY',
   '5/5 init names outside the 44 stock KO list classified. Three built-in config+linked symbol candidates qca_cld3_wlan/rmnet_core/rmnet_ctl; pronto_wlan system KO and rmnet_offload direct support unresolved. Ten init references, none runtime-validated or boot-ready');
 // M9: all 44 original KO and 28 original init command decisions must be
 // independently reconstructed from exact original bytes, not a stale report.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m9-ko-init-migration.js'),'--verify'],{stdio:'pipe'});
 const m9=json('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json');
 const m9s=m9.summary;
 assert(m9.status==='M9_44_STOCK_KO_AND_28_VENDOR_INIT_SOURCE_DECISION_MATRIX_NOT_RUNTIME_READY'
   &&m9.sourceReportSha256.matrix===sha(get('logs/compat-lab/kernel/m6-module-init-dependency-matrix-v1.json'))
   &&m9.sourceReportSha256.inventory===sha(get('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json'))
   &&m9.sourceReportSha256.nonstock===sha(get('logs/compat-lab/kernel/m6-nonstock-five-init-module-source-triage-v1.json'))
   &&m9.trialImageSha256===m6mod.trialKernelImageSha256
   &&m9.trialSystemMapSha256===m6audio3.trialSystemMapSha256
   &&m9s.stockKoCount===44&&m9s.legacyKoAbiCompatible===0
   &&m9s.sourceClassifiedStockKo===44&&m9s.sourceCandidate29AudioPlus3Builtin===32
   &&m9s.stockKoExactSourceUnresolved===12
   &&m9s.sourceClassifiedInitActions===28&&m9s.moduleInitReferences===54
   &&m9s.explicitlyReferencedStockKoNames===34
   &&m9s.nonVendorKoInitNames===5
   &&m9.modules.length===44&&m9.initActions.length===28
   &&m9.modules.filter(x=>x.sourceCategory==='PINNED_AUDIO_EARLY_SOURCE_ONLY').length===26
   &&m9.modules.filter(x=>x.sourceCategory==='PINNED_AUDIO_TRANSITIVE_SOURCE_ONLY').length===3
   &&m9.modules.filter(x=>x.sourceCategory==='TRIAL_BUILTIN_CONFIG_AND_SYMBOL_SOURCE_ONLY').length===3
   &&m9.modules.filter(x=>x.sourceCategory==='EXACT_BUILTIN_EQUIVALENCE_NOT_PROVEN').length===12
   &&m9.boundedSourceTriagePercent===100
   &&m9.hardwareRuntimeValidatedPercent===0
   &&m9.sourceOnly===true
   &&m9.modules.every(x=>x.originalKoAbiCompatible===false&&x.trialRuntimeEquivalent===false)
   &&m9.initActions.every(x=>x.sourceVerified===true&&x.safeToRemoveOrEdit===false),
   'M9 source 44 KO / 28 init 100% bounded inventory triage diverged or promoted to runtime');
 gate('M9 44 STOCK KO AND 28 ORIGINAL INIT COMMAND SOURCE-MIGRATION INVENTORY','PASS_SOURCE_ONLY',
   'Re-verified every SHA-pinned old stock KO and seven original init RC files: 44/44 source-triaged (29 audio Kbuild/symbol candidates plus 3 other config+linked builtin candidates, 12 not directly pinned); 28/28 exact init commands and 54 references. This is 100% within inventory scope only, not driver compatibility or ROM readiness');
 assert(m9s.phases.EARLY_INIT===1&&m9s.phases.BOOT===6
   &&m9s.phases.POST_FS===4&&m9s.phases.PROPERTY_CONDITIONAL===17
   &&m9s.insmod===5&&m9s.modprobe===23
   &&m9s.remove===6&&m9s.builtinRmnetRemove===4
   &&m9s.rmnetPerfParamLoads===4&&m9s.prontoFactoryParamLoads===1
   &&m9s.legacy54GkiRootRequests===10
   &&m9s.runtimeReadyActions===0
   &&m9.original44KoDirectlyAbiCompatible===false
   &&m9.originalInitSemanticsMigratedAndTested===false
   &&m9.legacyGkiPathExistenceVerified===false
   &&m9.systemProntoPathExistenceVerified===false
   &&m9.noChangesToInit===true&&m9.noKernelOrImagesModified===true
   &&m9.phoneAccess===false&&m9.noFlashApproval===true&&m9.notFlashable===true
   &&m9.releaseDecision==='NO_GO_44_LEGACY_KO_ABI_AND_28_ORIGINAL_INIT_SEMANTICS_UNVERIFIED',
   'M9 original legacy KO ABI / 10 5.4-gki paths / RMNET unload or params wrongly marked safe');
 gate('M9 LEGACY 44 KO ABI AND RMNET / WLAN INIT ACTION LIFECYCLE VETO','HARDWARE_NO_GO',
   'All 44 OEM KO have kernel 4.19.157 vermagic incompatible with trial 4.19.325; no direct KO replacement/boot validation. Ten original commands point into 5.4-gki search directory of unverified existence. RMNET builtins cannot emulate four modprobe unload and four insertion parameter requests; original audio 26-call closure 29, WLAN variants and system pronto factory path need hardware tests. Do NOT delete original init actions');
 // M10: each of the twelve previously unproven OEM KO name decisions must
 // regenerate from immutable Git source blob SHAs, config and linked symbols.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m10-twelve-ko-sources.js'),'--verify'],{stdio:'pipe'});
 const m10=json('logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.json');
 const m10c=m10.classificationCounts;
 assert(m10.status==='M10_12_ORIGINAL_STOCK_KO_PINNED_BUILD_AND_LINKER_AUDITED_NOT_RUNTIME_EQUIVALENT'
   &&m10.pinnedKernelCommit==='6b34d24765327d746074c8e53b5ad0d24a51acc7'
   &&m10.pinnedGitBlobCount===17
   &&m10.sourceBundleSha256===sha(get('research/kernel-m10-twelve-ko-source-pinned-v2.json'))
   &&m10.previousM9ReportSha256===sha(get('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json'))
   &&m10.trialKernelImageSha256===m9.trialImageSha256
   &&m10.trialSystemMapSha256===m9.trialSystemMapSha256
   &&m10.originalTwelveNameSourceTriageCount===12
   &&m10.rows.length===12
   &&m10c.EXACT_FAMILY_BUILTIN_KBUILD_AND_PROBE_SOURCE_ONLY===2
   &&m10c.SOURCE_KBUILD_CONFIG_M_NOT_BUILTIN===1
   &&m10c.PINNED_KBUILD_DISABLED===3
   &&m10c.PINNED_KBUILD_CONFIG_NOT_DECLARED===1
   &&m10c.GENERIC_QCA_BUILTIN_VARIANT_NOT_EQUIVALENT===2
   &&m10c.NO_EXACT_MATCH_IN_PINNED_SOURCE_SET===3
   &&m10.rows.every(x=>x.originalKoAbiCompatible===false
     &&x.driverRuntimeEquivalentProven===false
     &&x.initActionSafeToRewrite===false),
   'M10 17 pinned blob trial Kbuild, module/disabled config, or exact 12 KO source classifications changed');
 gate('M10 TWELVE UNCERTAIN STOCK KO EXACT KBUILD AND TRIAL LINKER TRIAGE','PASS_SOURCE_ONLY',
   'Previously unclassified 12 stock KOs now distinguished with 17 pinned Git blob hashes and real trial config: FPC and Goodix 2 built-in probe candidates, GSPCA one module=m only, 3 disabled+1 undeclared source targets, 2 generic-only QCA WLAN variants, 3 no exact evidence in selected sources. All read-only, not runtime equivalent');
 assert(m10.originalTwelveRuntimeValidatedCount===0
   &&m10.trialGspcaBuiltAndStagedModuleVerified===false
   &&m10.fullDeviceFingerprintProbeAndHALVerified===false
   &&m10.wlanBothVariantFirmwareVerified===false
   &&m10.original44KOsDirectlyCompatible===false
   &&m10.original28InitActionsMigrated===false
   &&m10.noKernelOrOriginalInitOrFirmwareChanges===true
   &&m10.noPhoneActions===true&&m10.notFlashable===true
   &&m10.releaseDecision==='NO_GO_12_KO_SOURCES_NOT_DRIVER_RUNTIME_OR_INIT_MODULE_EQUIVALENCE',
   'M10 FPC/Goodix source probe mistaken for functional sensor, GSPCA m mistaken for built-in or WLAN variants falsely cleared');
 gate('M10 FINGERPRINT WLAN VARIANT AND GSPCA MODULE RUNTIME VETO','HARDWARE_NO_GO',
   'FPC1020/Goodix kernel source and linked probe symbols do not validate OEM FPC1540 sensor nor biometric HAL; GSPCA m requires a rebuilt trial .ko not found/approved by this audit; 2 distinct QCA WLAN stock modules remain generic-only despite config y; disabled MPQ/LLCC/RDBG sources and unproven fragmentize/lcd/sla remain. Original 44 KO ABI and 28 init semantics still BLOCKED');
 // M11: fingerprint/firmware probe provenance must be re-parsed from OEM and
 // trial raw FDT bytes and seven original vendor HAL/init manifest files.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m11-fingerprint-wlan-vendor-chain.js'),'--verify'],{stdio:'pipe'});
 const m11=json('logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json');
 const m11board=json('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json');
 const m11pin=(row,family,fragment)=>
   row.family===family&&row.path.includes(fragment)
   &&JSON.stringify(row.status)==='["ok"]'
   &&JSON.stringify((family==='FPC'?row.fpcResetGpioCells:row.goodixResetGpioCells))==='[4294967295,24,0]'
   &&JSON.stringify((family==='FPC'?row.fpcIrqGpioCells:row.goodixIrqGpioCells))==='[4294967295,23,0]';
 assert(m11.status==='M11_FINGERPRINT_WLAN_OEM_VS_TRIAL_FDT_VENDOR_HIDL_SOURCE_CHAIN_AUDITED_RUNTIME_NO_GO'
   &&m11.pinnedKernelCommit===m10.pinnedKernelCommit
   &&m11.pinnedM10GitBundleSha256===m10.sourceBundleSha256
   &&m11.m10SourceReportSha256===sha(get('logs/compat-lab/kernel/m10-twelve-ko-source-build-triage-v1.json'))
   &&m11.m9InitReportSha256===sha(get('logs/compat-lab/kernel/m9-module-init-migration-decision-v1.json'))
   &&m11.stockOriginalDtboSha256===m11board.inputOriginalSha256
   &&m11.trialDtboSha256===m11board.inputTrialSha256
   &&m11.stockMunchEntry16FdtSha256===m11board.originalMunchDtbSha256
   &&m11.stockEntry16FingerprintNodes.length===2
   &&m11.trialOverlayFingerprintNodes.length===2
   &&JSON.stringify(m11.stockEntry16FingerprintFamilies)==='["FPC","GOODIX"]'
   &&JSON.stringify(m11.trialOverlayFingerprintFamilies)==='["FPC","GOODIX"]'
   &&m11.stockEntry16FingerprintNodes.every(r=>m11pin(r,r.family,'/fragment@118/'))
   &&m11.trialOverlayFingerprintNodes.every(r=>m11pin(r,r.family,'/fragment@242/'))
   &&Object.entries(m11.originalVendorFiles).length===7
   &&Object.entries(m11.originalVendorFiles).every(([k,v])=>
     sha(get(v.path))===v.sha256)
   &&m11.originalVendorFiles['etc/init/init.fpc1540_ko.rc'].sha256===
     m9.originalInitFileSha256['etc/init/init.fpc1540_ko.rc']
   &&m11.originalVendorFiles['etc/init/init.gf_spi_ko.rc'].sha256===
     m9.originalInitFileSha256['etc/init/init.gf_spi_ko.rc']
   &&m11.originalVendorFingerprintHidl.includes('@2.1')
   &&m11.originalVendorWifiHidl.includes('@1.4')
   &&m11.originalVendorFingerprintServiceClass==='late_start',
   'M11 OEM-vs-trial fingerprint GPIO FDT, pinned DTS/driver or vendor HIDL config provenance changed');
 gate('M11 OEM AND TRIAL DTBO TWO FINGERPRINT NODES AND VENDOR HIDL PROVENANCE','PASS_SOURCE_ONLY',
   'Authenticated OEM Munch DTBO board-id50 entry16 and trial FDT both contain FPC and Goodix nodes with status ok, shared source TLMM reset pin24 and IRQ23 (unresolved overlay phandle 0xffffffff). Original vendor fingerprint HIDL2.1 and extension3.0, wifi IWifi1.4 and late_start service/init SHA verified. No bootloader overlay merge or selected sensor proof');
 assert(m11.kernelSourceMunchDtsiFingerprint.sameResetAndIrqPinsInSource===true
   &&m11.kernelSourceMunchDtsiFingerprint.sourceDoesNotProveWhichVariantPresent===true
   &&m11.kernelSourceMunchDtsiFingerprint.fpcAndGoodixCompiledBuiltIn===true
   &&m11.trialSourceFingerprintLinkedProbes.length===2
   &&m11.trialSourceWlanRails.length===2
   &&m11.actualActiveFingerprintSensorUnknown===true
   &&m11.hardwareSelectedOverlayUnknown===true
   &&m11.fingerprintProbeRuntimeVerified===false
   &&m11.biometricHalRuntimeVerified===false
   &&m11.wifiQca6390Or6490SelectedRuntimeVerified===false
   &&m11.wlanFirmwareAndCalibrationMatched===false
   &&m11.sourceCompatibilityOnAndroid17Verified===false
   &&m11.partialVendorMetadataExtractionDoesNotProveBinaryAbsentFromOriginalVendorImage===true
   &&m11.notFlashable===true&&m11.noInitKernelImagesOrPhoneChanges===true
   &&m11.releaseDecision==='NO_GO_FINGERPRINT_VARIANT_WLAN_FIRMWARE_AND_HIDL_RUNTIME_UNVERIFIED',
   'M11 2x2 fingerprint DT nodes / linked probes incorrectly promoted to actual sensor, HAL or A17/WLAN release');
 gate('M11 SELECTED FINGERPRINT SENSOR HAL AND QCA WLAN FIRMWARE HARDWARE VETO','HARDWARE_NO_GO',
   'Both FPC and Goodix status=ok source overlays request identical reset/IRQ GPIOs, so dual presence cannot select real sensor or prove probe. Original HIDL fingerprint2.1, FPC extension3.0 and Wi-Fi1.4 source metadata do not establish Android17 vendor HAL runtime. QCA6390/6490 firmware, calibration and original 4.19.157 insmod semantics remain unverified; NO GO');
 // M12 full OEM vendor_a binary source: independently rederive image SHA and
 // EROFS source inode/dirent metadata; then inspect six original symlinks.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m12-stock-vendor-erofs-hals.js'),'--verify'],{stdio:'pipe'});
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m12-real-wlan-symlink-targets.js'),'--verify'],{stdio:'pipe'});
 const m12=json('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json');
 const m12q=json('logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.json');
 const m12prev=json('logs/compat-lab/stock-vendor-apk-audit-v1.json');
 const m12Files=new Map(m12.exactOriginalVendorHalAndRcPaths.map(x=>[x.path,x.entry]));
 const m12Wifi=m12.subtreeSearch.find(x=>x.root==='etc/wifi');
 const m12Firmware=m12.subtreeSearch.find(x=>x.root==='firmware');
 assert(m12.status==='M12_STOCK_VENDOR_EROFS_FULL_BINARY_PATHS_AND_WIFI_FIRMWARE_INDEX_SOURCE_ONLY'
   &&m12.originalStockVendorAPartitionSha256===m12prev.sourceImageSha256
   &&m12.independentFromSuperVendorCopySha256===m12.originalStockVendorAPartitionSha256
   &&m12.originalStockVendorAPartitionBytes===1127686144
   &&m12.fsMetadata.magic==='0xe0f5e1e2'&&m12.fsMetadata.blockBytes===4096
   &&m12.rootEntries.some(x=>x.path==='firmware'&&x.kind==='directory')
   &&m12Files.size===6&&[...m12Files.values()].every(x=>x&&x.kind==='file')
   &&m12Files.get('bin/hw/android.hardware.biometrics.fingerprint@2.1-service').size===35016
   &&m12Files.get('bin/hw/android.hardware.wifi@1.0-service').size===463576
   &&m12Files.get('bin/hw/android.hardware.biometrics.fingerprint@2.1-service').layout===3
   &&m12Files.get('bin/hw/android.hardware.wifi@1.0-service').layout===3
   &&m12.subtreeSearch.find(x=>x.root==='lib64/hw').items.some(x=>
     x.path==='lib64/hw/fingerprint.fpc.so'&&x.kind==='file')
   &&m12.subtreeSearch.find(x=>x.root==='lib64/hw').items.some(x=>
     x.path==='lib64/hw/fingerprint.goodix.so'&&x.kind==='file')
   &&m12Wifi.count===10&&m12Wifi.items.length===10&&m12Firmware.count===571,
   'M12 genuine vendor EROFS binary paths, ELF inode layout or source SHA changed');
 assert(m12q.status==='M12_AUTHENTIC_VENDOR_WLAN_QCA6390_6490_EROFS_SYMLINK_TARGETS_RECONCILED_SOURCE_ONLY'
   &&m12q.originalVendorSha256===m12.originalStockVendorAPartitionSha256
   &&m12q.completeVendorIndexReportSha256===sha(get('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json'))
   &&m12q.vendorEtcWifiSourceDirectoryFiles===10
   &&m12q.resolvedSourceSymlinks.length===6
   &&m12q.sourceTargetCounts.vendorSourceValid===1
   &&m12q.sourceTargetCounts.vendorSourceMissing===2
   &&m12q.sourceTargetCounts.externalRuntimePaths===3
   &&m12q.originalWlanVariantSymlinks.length===2
   &&m12q.originalWlanVariantSymlinks.find(x=>x.variant==='qca6390').targetInOriginalVendorImage===true
   &&m12q.originalWlanVariantSymlinks.find(x=>x.variant==='qca6490').targetInOriginalVendorImage===false,
   'M12 original QCA6390/6490 or shared WCNSS firmware symlink source verdict changed');
 gate('M12 AUTHENTIC STOCK VENDOR EROFS FINGERPRINT WIFI HAL BINARIES AND QCA LINK TARGETS','PASS_SOURCE_ONLY',
   'Verified two independent SHA-identical original vendor_a EROFS 1.13 GB images, original fingerprint HIDL 2.1 and Wi-Fi HAL executable inode entries (compressed ELF not decompressed), both fingerprint.fpc.so and fingerprint.goodix.so, complete vendor etc/wifi index and 6 real inline source symlinks: qca6390 config target exists, qca6490 and generic WCNSS config targets absent within original vendor only; 3 external runtime paths uninspected');
 assert(m12.originalVendorHalExecutableELFNeededDependenciesVerified===false
   &&m12.originalVendorWlanFirmwareCalibrationFileContentsVerified===false
   &&m12.actualLiveHalBootedOrLoaded===false
   &&m12.actualSelectedHardwareVariantUnknown===true
   &&m12.originalImageReadOnly===true&&m12.originalVendorHalBinaryMetadataChecked===true
   &&m12.originalOrTrialFirmwareImageModified===false&&m12.deviceTouched===false
   &&m12.notFlashable===true
   &&m12q.compressedVendorServiceELFNeededDependenciesExtracted===false
   &&m12q.qca6490ExactConfigTargetMissingInOriginalVendorImage===true
   &&m12q.genericWcnssExactConfigTargetMissingInOriginalVendorImage===true
   &&m12q.absenceInStockVendorDoesNotProveRuntimePathUnavailable===true
   &&m12q.selectedWlanChipsetVariantUnknown===true
   &&m12q.userPersistWlanMacContentAccessed===false
   &&m12q.deviceRuntimeWifiFirmwareSelectedAndVerified===false
   &&m12q.noFirmwareBinaryOrKernelOrInitAltered===true
   &&m12q.noDeviceAccess===true&&m12q.notFlashable===true
   &&m12q.releaseDecision==='NO_GO_WLAN_QCA_VARIANT_VENDOR_LINK_TARGET_ABSENCE_AND_RUNTIME_NOT_VERIFIED',
   'M12 source image binary presence incorrectly promoted to HAL runtime or WLAN 6490 broken/present; no hardware/firmware bypass');
 gate('M12 COMPRESSED HAL ELF ABI QCA6490 CONFIG SOURCE GAP AND PERSIST HARDWARE VETO','HARDWARE_NO_GO',
   'Original vendor HIDL and FPC/Goodix binaries exist but compressed EROFS source names do not prove DT_NEEDED/Android17 HIDL runtime. QCA6490 and generic WCNSS config symlink targets missing from source vendor may be SKU/runtime populated; do not infer Wi-Fi failure or active chip. wlan_mac links point to private /persist not read; 44 original KO ABI, charging safety and AVB still block boot');
 // M13: decode exact original 11 EROFS HAL ELF copies. Source-only ELF header
 // and dynamic loader tags must never be treated as on-device compatibility.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m13-original-hal-elf.js'),'--verify'],{stdio:'pipe'});
 const m13=json('logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.json');
 const m13fpc=m13.files.find(x=>x.path==='lib64/hw/fingerprint.fpc.so');
 const m13goodix=m13.files.find(x=>x.path==='lib64/hw/fingerprint.goodix.so');
 const m13finger=m13.files.find(x=>x.path==='bin/hw/android.hardware.biometrics.fingerprint@2.1-service');
 const m13wifi=m13.files.find(x=>x.path==='bin/hw/android.hardware.wifi@1.0-service');
 assert(m13.status==='M13_AUTHENTIC_STOCK_11_VENDOR_HAL_ELF_INTERPRETER_NEEDED_SOURCE_VALIDATED_NO_RUNTIME'
   &&m13.originalVendorImageSha256===m12.originalStockVendorAPartitionSha256
   &&m13.originalVendorM12ReportSha256===sha(get('logs/compat-lab/kernel/m12-stock-vendor-erofs-hal-firmware-source-index-v1.json'))
   &&m13.originalVendorM12WlanLinkReportSha256===sha(get('logs/compat-lab/kernel/m12-real-vendor-wlan-qca-symlink-source-v1.json'))
   &&m13.originalM11ReportSha256===sha(get('logs/compat-lab/kernel/m11-fingerprint-wlan-fdt-hidl-source-chain-v1.json'))
   &&m13.selectedOriginalELFCount===11&&m13.files.length===11
   &&m13.originalElf64Count===9&&m13.originalElf32Count===2
   &&m13.sourceImageExactDecodedFileSizeAndSha256AllMatch===true
   &&m13.files.every(x=>x.sourceErofsLayout===3&&x.neededCount===x.dynamicNeeded.length
     &&x.dynamicNeeded.length>0&&x.eType==='ET_DYN'
     &&x.executabilityOnAndroid17Proven===false)
   &&m13.originalExecutableFingerprintHidl2_1NeededCount===12
   &&m13.originalExecutableWifiHidl1_4NeededCount===18
   &&m13.allOriginalDirectNeededUniqueCount===34
   &&m13finger.interpreter==='/system/bin/linker64'
   &&m13wifi.interpreter==='/system/bin/linker64'
   &&m13fpc.dynamicNeeded.includes('libQSEEComAPI.so')
   &&m13fpc.dynamicNeeded.includes('libion.so')
   &&m13goodix.dynamicNeeded.includes('libgf_hal.so')
   &&m13goodix.dynamicNeeded.includes('vendor.xiaomi.hardware.fx.tunnel@1.0.so')
   &&m13wifi.dynamicNeeded.includes('libwifi-system-iface.so')
   &&m13wifi.dynamicNeeded.includes('android.hardware.wifi@1.4.so')
   &&m13wifi.dynamicNeeded.includes('libhwbinder.so'),
   'M13 source ELF all-11 SHA/ABI and original fingerprint/WLAN DT_NEEDED provenance changed');
 gate('M13 ORIGINAL OEM ELEVEN HAL ELFS AND DYNAMIC NEEDED SOURCE VERIFIED','PASS_SOURCE_ONLY',
   'Offline fsck.erofs extracted exactly 11 SHA-pinned real OEM vendor ELF (9 AArch64/2 ARM32). Node bounded PT_DYNAMIC/DT_NEEDED/PT_INTERP parse and independent Linux binutils readelf 11/11 matched; original fingerprint HIDL2.1 needs 12 shared objects incl vendor Xiaomi extension, Wi-Fi HAL needs 18 incl HIDL1.0-1.4 and libwifi-system-iface, FPC depends QSEEComAPI/ion and Goodix proprietary gf_hal/FX tunnel. Source-only, no ELF was executed');
 assert(m13.fpcNeedsLegacyQseeComApiAndIon===true
   &&m13.goodixNeedsVendorGfHalAndFxTunnel===true
   &&m13.wifiNeedsLegacyHwbinderAndHidl14===true
   &&m13.dependenciesInStockA14SystemButAbsentFromExaminedDonorA17SystemRoots.length===1
   &&m13.dependenciesInStockA14SystemButAbsentFromExaminedDonorA17SystemRoots[0]==='libwifi-system-iface.so'
   &&m13.missingCandidatesAreNotProofOfAbsenceFromRealCompleteSystemOrApexOrVendor===true
   &&m13.androidLinkerNamespacesAndDlOpenNotValidated===true
   &&m13.actualHalExecutableStarted===false
   &&m13.originalVendorKoAbiFixed===false
   &&m13.android17RuntimeLinkerCompatibilityValidated===false
   &&m13.physicalFingerprintOrWlanFirmwareVerified===false
   &&m13.noOriginalImageOrKernelOrInitModified===true
   &&m13.deviceTouched===false&&m13.notFlashable===true
   &&m13.releaseDecision==='NO_GO_ORIGINAL_VENDOR_HAL_ELF_NEEDED_LINKER_NAMESPACE_AND_ANDROID17_RUNTIME_UNPROVEN',
   'M13 original ELF direct NEEDED mislabeled as Android17 namespace/dl/ABI compatibility or physical sensor runtime');
 gate('M13 ORIGINAL HAL ELF AND ANDROID17 LINKER NAMESPACE RELEASE VETO','HARDWARE_NO_GO',
   'Eleven original ELF dynamic dependencies parsed, not resolved at runtime. Source-only stock libwifi-system-iface.so visible in A14 staged system but not examined A17 donor system/system_ext roots; this is a candidate path gap, not proof of total absence or runtime load failure. FPC libQSEEComAPI/ION, Goodix vendor libs and WLAN HIDL1.4 require actual linker namespace/VINTF/SELinux/firmware validation. NO FLASH');
 // M14: SHA-locked Android14 original vs Android17 donor dynamic export/import
 // symbols, ABI names and source linker.config.pb hashes, never runtime linkage.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m14-linker-symbol-source.js'),'--verify'],{stdio:'pipe'});
 const m14=json('logs/compat-lab/kernel/m14-a14-a17-fingerprint-wifi-dynamic-symbol-linker-source-v1.json');
 const m14ext=m14.fingerprintExtension;
 const m14wifi=m14.wifiSystemIface;
 const m14sources=new Map(m14.sources.map(s=>[s.id,s]));
 assert(m14.status==='M14_ORIGINAL_A14_VS_DONOR_A17_ELF_DYNAMIC_SYMBOL_AND_LINKER_SOURCE_TRIAGE_NOT_RUNTIME'
   &&m14.sourceM13ReportSha256===sha(get('logs/compat-lab/kernel/m13-stock-original-hal-elf-needed-v1.json'))
   &&m14.sourceM12OriginalVendorSha256===m12.originalStockVendorAPartitionSha256
   &&m14sources.size===7&&m14sources.size===m14.sources.length
   &&m14sources.get('stockA14WifiIface').bytes===19568
   &&m14sources.get('stockA14WifiIface').exportedCount===11
   &&m14sources.get('stockA14FingerprintExtension').exportedCount===78
   &&m14sources.get('donorA17FingerprintExtension').exportedCount===67
   &&m14ext.stockA14Exported===78&&m14ext.donorA17Exported===67
   &&m14ext.commonExports===67&&m14ext.stockOnlyExports.length===11
   &&m14ext.donorOnlyExports.length===0
   &&m14ext.originalFingerprintServiceUndefinedSymbolsExportedByStockExtension.length===11
   &&m14ext.thoseOriginalServiceImportsMissingFromExaminedDonorExtensionExports.length===0
   &&m14wifi.sourceSoname==='libwifi-system-iface.so'
   &&m14wifi.stockExportedSymbolCount===11
   &&m14wifi.originalImportSymbolMatches.length===3
   &&m14wifi.originalImportSymbolMatches.find(x=>x.requestor==='originalWifiService')
     .originalSourceWifiInterfaceExportSymbolImportMatches
     .includes('_ZTVN7android11wifi_system13InterfaceToolE')
   &&m14wifi.sourceNameAbsentFromExaminedDonorA17SystemAndSystemExtLib64===true
   &&m14.linkerConfigSources.length===2&&m14.linkerConfigShaDiffer===true
   &&m14.linkerConfigSources.every(x=>sha(get(x.file))===x.sha),
   'M14 original stock/donor fingerprint extension or libwifi-system-iface dynamic symbols, SHA or linker.pb provenance changed');
 gate('M14 AUTHENTIC A14 VERSUS A17 FINGERPRINT AND WIFI DYNAMIC SYMBOL SOURCE','PASS_SOURCE_ONLY',
   'Seven SHA-pinned ELF64 AArch64 files inspected and GNU binutils independent check confirmed: original fingerprint extension 78 exported dynsyms vs donor A17 67 (all donor names in stock), 11 original fingerprint HAL imports of old extension remain name-matched on donor; original libwifi-system-iface.so is real 19,568-byte ELF and original Wi-Fi service imports its InterfaceTool vtable. Both linker.config.pb input hashes verified but namespace semantic protobuf not parsed');
 assert(m14ext.matchingMangledSymbolsNotCxxAbiOrVtableEquivalence===true
   &&m14wifi.missingFilenameDoesNotEstablishFullDonorAPEXVendorOrAndroidNamespaceAbsence===true
   &&m14.stagedLibraryFilePresence.find(x=>x.name==='libwifi-system-iface.so')
      .stagedVisible.stockA14System.lib64===true
   &&m14.stagedLibraryFilePresence.find(x=>x.name==='libwifi-system-iface.so')
      .stagedVisible.donorA17System.lib64===false
   &&m14.stagedLibraryFilePresence.find(x=>x.name==='libwifi-system-iface.so')
      .stagedVisible.donorA17SystemExt.lib64===false
   &&m14.originalA14DynamicLinkerConfigSemanticDiffAnalyzed===false
   &&m14.donorA17LinkerNamespaceRuntimeResolutionProven===false
   &&m14.sourceAbiExportedSymbolComparisonOnly===true
   &&m14.originalFingerprintHalRegistrationProven===false
   &&m14.originalWifiHalRegistrationProven===false
   &&m14.originalDeviceSelectedSensorOrQcaFirmwareProven===false
   &&m14.noProprietaryElfExecuted===true&&m14.noPrivatePersistRead===true
   &&m14.noSourceRomImagesChanged===true&&m14.deviceTouched===false
   &&m14.notFlashable===true
   &&m14.releaseDecision==='NO_GO_M14_FINGERPRINT_EXTENSION_EXPORTS_AND_WIFI_IFACE_A17_LINKER_NAMESPACE_UNVERIFIED',
   'M14 source exported symbols confused with C++ ABI or Android17 linker namespace runtime compatibility');
 gate('M14 DONOR A17 LINKER CONFIG ABI AND ORIGINAL WIFI IFACE HARDWARE VETO','HARDWARE_NO_GO',
   'Eleven matching original HAL-to-extension symbol names on donor A17 do not prove C++ ABI, vtable layout or HIDL service runtime. Wi-Fi service imports original InterfaceTool vtable but examined A17 donor system/system_ext lack libwifi-system-iface.so filename; unknown vendor/APEX namespaces and linker.config.pb semantics, do not transplant stock A14 system libs. Hardware WLAN/FPC and release blockers remain NO GO');
 // Boot-chain milestone: source-only evidence, NEVER promote to boot, AVB or hardware PASS.
 const bootlab=json('work/compat-lab/bootlab-v1/out/boot-v2-structural-report.json');
 const bootIndependent=json('logs/compat-lab/bootlab-independent-kernel-v2.json');
 const bootSha='eefb1bc57fdedf1a8eff17d1065ccf4157eb1ff2baf00523d18fc512a5cbe204';
 assert(bootlab.status==='NON_FLASHABLE_ANDROID_BOOT_V3_KERNEL_SWAP_PC_LAB'
   &&bootlab.trialImageSha256===bootSha&&bootlab.trialImageBytes===72216576
   &&bootlab.trialKernelSha256==='3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5'
   &&bootlab.originalRamdiskSha256===bootlab.copiedRamdiskSha256
   &&bootlab.originalRamdiskBytes===18670984
   &&JSON.stringify(bootlab.headerBytesModified)===JSON.stringify([9,10])
   &&bootlab.stockAVBSignaturesPreserved===false
   &&bootlab.hasAVBFooter===false&&bootlab.flashable===false
   &&bootlab.phoneModified===false&&bootlab.sourcePartitionsUnchanged===true,
   'Boot lab payload improperly marked trusted, modified source ramdisk or changed bytes');
 assert(sha(get('work/compat-lab/bootlab-v1/out/boot-kernel-v2-PC-LAB-NOT-FLASH.img'))===bootSha
   &&bootIndependent.bootHeaderVersion===3&&bootIndependent.kernelBytes===53534736
   &&bootIndependent.ramdiskBytes===18670984
   &&bootIndependent.sha256===bootlab.trialKernelSha256,
   'Independent boot v3 parser or research payload SHA changed');
 gate('PC-ONLY KERNEL V2 BOOT V3 STRUCTURAL PAYLOAD','PASS_STATIC_ONLY',
   'Unsigned 72,216,576-byte research boot payload has exact source ramdisk and Android boot v3 header; only kernel_size header bytes differ; independent kernel parser SHA matches 4.19.325 Image. No AVB, init/runtime or device validation; DO NOT FLASH');
 const stockBootAvb=json('logs/compat-lab/bootlab-avb-validation-v1.json');
 assert(stockBootAvb.status==='STOCK_AVB_AUTHENTIC_LAB_BOOT_MISMATCH_NOT_FLASHABLE'
   &&stockBootAvb.originalStockBootDescriptorMatches===true
   &&stockBootAvb.originalStockBootSaltedDigestExpected===stockBootAvb.originalStockBootSaltedDigestActual
   &&stockBootAvb.stockVbmetaFlags===0
   &&stockBootAvb.trialBootSha256===bootSha
   &&stockBootAvb.originalVbmetaWouldAuthenticateTrialBoot===false
   &&stockBootAvb.noVerificationDisablingPerformed===true
   &&stockBootAvb.noKeysOrVbmetaWritten===true&&stockBootAvb.notFlashable===true,
   'Original AVB boot trust comparison changed or falsely claims trial trust');
 gate('ORIGINAL AVB TRUST VS UNSIGNED PC BOOT LAB','EXPECTED_AVB_MISMATCH',
   'Original munch OEM vbmeta salted SHA256 authenticates original boot exactly, but altered kernel payload length/digest differs and is NOT trusted under original Flags=0. No OEM key or bypass; no flashable boot chain exists');
 const audioBuiltins=json('logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json');
 assert(audioBuiltins.status==='KERNEL_V2_EARLY_AUDIO_BUILTIN_CANDIDATES_SOURCE_ONLY'
   &&audioBuiltins.trialImageSha256===bootlab.trialKernelSha256
   &&audioBuiltins.originalAudioModuleCount===26
   &&audioBuiltins.verifiedArchiveCount===15
   &&audioBuiltins.candidateStatuses.OBJECT_IN_BUILTIN_ARCHIVE===24
   &&audioBuiltins.candidateStatuses.INDIRECT_KONA_SYMBOL_AND_OBJECT_PRESENT===2
   &&audioBuiltins.candidateObjectOrSymbolMissing.length===0
   &&audioBuiltins.stockModuleAbiStillIncompatible===true
   &&audioBuiltins.sourceCodeRuntimeEquivalent===false
   &&audioBuiltins.stockVendorInitLoadCommandsCompatible===false
   &&audioBuiltins.kernelBootedOnMunch===false&&audioBuiltins.notFlashable===true,
   'Audio source-candidate evidence incomplete or incorrectly asserts driver compatibility');
 gate('KERNEL V2 EARLY AUDIO CANDIDATE OBJECT COVERAGE','PASS_SOURCE_ONLY',
   '26/26 original early-init audio module names have compiled Kona source candidates (24 direct built-in.a members, 2 indirect Kona symbols), but legacy modules are ABI-incompatible and original modprobe actions/HAL runtime have NOT been reconciled');
 // M2 first-stage boot v3+v4 study. These are source/structure QA only, not device/runtime readiness.
 const m2src=json('logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json');
 assert(m2src.status==='READ_ONLY_M2_FIRST_STAGE_BOOT_LAYOUT_AUDIT_BLOCKED'
   &&m2src.imageDetails.stock_boot.bootHeaderVersion===3
   &&m2src.imageDetails.stock_vendor_boot.bootHeaderVersion===3
   &&m2src.imageDetails.stock_boot.ramdisks[0].entryCount===842
   &&m2src.imageDetails.stock_vendor_boot.ramdisks[0].entryCount===2
   &&m2src.imageDetails.donor_boot.bootHeaderVersion===4
   &&m2src.imageDetails.donor_boot.ramdiskBytes===0
   &&m2src.imageDetails.donor_init_boot.bootHeaderVersion===4
   &&m2src.imageDetails.donor_init_boot.ramdisks[0].entryCount===24
   &&m2src.imageDetails.donor_vendor_boot.bootHeaderVersion===4
   &&m2src.imageDetails.donor_vendor_boot.ramdisks[0].entryCount===476
   &&m2src.stockFirstStageMountCount===13&&m2src.stockAvbMountCount===12
   &&m2src.sourceImagesModified===false&&m2src.deviceBootVerified===false,
   'Android17 first-stage source boot topology missing or improperly marked compatible');
 gate('M2 STOCK BOOT V3 VS A17 INIT_BOOT V4 SOURCE LAYOUT','PASS_SOURCE_ONLY',
   'Original munch boot/vendor_boot v3 842+2 CPIO entries vs donor Android17 boot/init_boot/vendor_boot v4 0+24+476; donor source images SHA pinned; stock first-stage 13 mounts with 12 AVB rows. Source-only differences are real, no runtime assumption');
 const m2mount=json('logs/compat-lab/m2-firststage-mount-compat-v1.json');
 assert(m2mount.status==='READ_ONLY_FIRST_STAGE_FSTAB_INCOMPATIBLE_NO_TRANSPLANT'
   &&m2mount.stockFirstStageRows===13&&m2mount.donorFirstStageExcerptRows===22
   &&m2mount.donorOnlyMounts.length===7
   &&['/init_boot','/vendor_dlkm','/system_dlkm'].every(x=>m2mount.donorOnlyMounts.includes(x))
   &&m2mount.commonMountAVBPolicyDifferences.length===2
   &&m2mount.noRamdiskOrFstabModified===true&&m2mount.notFlashable===true,
   'M2 first-stage fstab was improperly replaced or incompatibility hidden');
 gate('M2 DONOR FIRST-STAGE FSTAB NOT PORTABLE','INCOMPATIBLE_STATIC',
   'Original pudding Android17 first-stage table has 7 donor-only mountpoints and differs in /vendor and /odm AVB policy; stock munch 13 mount rows must be preserved until partition/layout and AVB trust design proven. Do not copy pudding hardware fstab or DTB');
 const m2lab=json('work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-lab-report.json');
 const m2ind=json('logs/compat-lab/m2-boot-independent-v3.json');
 const m2hash='2ef6deef13f0ce67a2a21173b3901c5081938beef866c058ad47fed8e582436e';
 const m2rel='work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img';
 assert(m2lab.status==='M2_PC_ONLY_A17_GENERIC_INIT_IN_MUNCH_BOOT_V3_NOT_FLASHABLE'
   &&m2lab.outputBytes===55799808&&m2lab.outputSha256===m2hash
   &&m2lab.headerVersion===3&&m2lab.donorCpioEntries===24
   &&m2lab.donorInitBootSha256===m2src.imageDetails.donor_init_boot.sourceSha256
   &&m2lab.retainedMunchVendorBootUnchanged===true
   &&m2lab.retainedMunchFstabUnchanged===true
   &&m2lab.donorRamdiskBuildPropRequiresMunchAdaptation===true
   &&m2lab.stockAvbTrust===false&&m2lab.notFlashable===true
   &&m2ind.bootHeaderVersion===3&&m2ind.ramdiskBytes===m2lab.newRamdiskCompressedBytes
   &&m2ind.sha256===m2lab.trialKernelSha256&&sha(get(m2rel))===m2hash,
   'M2 A17 init v3 research boot SHA, parser or no-flash flags mismatched');
 gate('M2 A17 GENERIC INIT CPIO IN MUNCH BOOT V3 LAB','PASS_STATIC_ONLY',
   'Unsigned 55,799,808-byte PC research image with munch boot header v3, trial kernel v2 and exact 24-entry Android17 generic init CPIO LZ4-to-gzip. Munch vendor_boot/fstab unchanged, donor build.prop unadapted, no AVB signature and never booted');
 const m2verify=json('logs/compat-lab/m2-hybrid-ramdisk-avb-independent-v1.json');
 assert(m2verify.status==='READ_ONLY_M2_BOOT_V3_A17_RAMDISK_INDEPENDENTLY_VERIFIED_NOT_FLASHABLE'
   &&m2verify.bootlabSha256===m2hash&&m2verify.verifiedCpioFiles===24
   &&m2verify.verifiedUncompressedCpioSha256===m2lab.donorCpioSha256
   &&m2verify.verifiedA17InitAArch64Elf===true
   &&m2verify.stockOriginalOEMAVBDigestValid===true
   &&m2verify.labOMAVBDigestValid===false
   &&m2verify.donorBuildPropRequiresReview===true
   &&m2verify.bootTested===false&&m2verify.avbDisabled===false&&m2verify.flashable===false,
   'M2 independent CPIO/ELF/AVB trust verification failed or falsely claims device boot');
 gate('M2 INDEPENDENT A17 INIT ELF AND OEM AVB TRUST','EXPECTED_AVB_MISMATCH',
   'Independent CPIO SHA + ARM64 ELF init checks pass for source-only lab; original signed munch boot authenticates against OEM vbmeta, but shorter M2 lab is not trusted. No keys/verification bypass, cannot flash');
 // M3 first-stage policy mapping and target public-key resource restoration.
 const m3policy=json('logs/compat-lab/m3-firststage-selinux-resource-audit-v1.json');
 assert(m3policy.status==='M3_FIRST_STAGE_POLICY_MAPPING_AND_AVB_RESOURCES_BLOCKED'
   &&m3policy.originalVendorSepolicyVersion==='30.0'
   &&m3policy.requiredLegacyMappingInDonorSystemExists===false
   &&m3policy.requiredLegacyMappingInOriginalSystemExists===true
   &&m3policy.stockBootSelinuxAndContextFilesMissingFromM2.length===12
   &&m3policy.stockFstabReferencedGsiPublicKeysMissingFromM2.length===3
   &&m3policy.incompatiblePuddingVendorBootModuleCount===466
   &&m3policy.safeToCopyOldBinaryPolicyIntoA17===false
   &&m3policy.AVBOrSelinuxDisabled===false
   &&m3policy.notFlashable===true&&m3policy.phoneModified===false,
   'M3 legacy-vendor SELinux mapping/resource preflight unexpectedly marked safe');
 gate('M3 A17 PLATFORM SELINUX MAPPING FOR MUNCH VENDOR 30.0','INCOMPATIBLE_STATIC',
   'Munch vendor plat_sepolicy_vers=30.0; original Android14 system has mapping/30.0.cil but extracted donor A17 platform does NOT. 12 old root policy resources and original e2fsck missing from generic A17 ramdisk; split policy may assemble elsewhere, NOT a confirmed bootloop. No blind old-policy transplant');
 const m3lab=json('work/compat-lab/firststage-m3/out/m3-gsi-public-key-boot-research-v1.json');
 const m3parser=json('logs/compat-lab/m3-boot-independent-v3.json');
 const m3sha='92b3844968fa26c26714c32d34f04eb1e937429d71add37b775092a66b1f8963';
 const m3image='work/compat-lab/firststage-m3/out/boot-v3-A17-with-munch-GSI-PUBKEYS-PC-NOT-FLASH.img';
 assert(m3lab.status==='M3_PC_ONLY_RESTORE_MUNCH_ORIGINAL_GSI_AVB_PUBLIC_KEYS_IN_A17_INIT_CPIO_NOT_FLASHABLE'
   &&m3lab.outputSha256===m3sha&&m3lab.outputBytes===55803904
   &&m3lab.originalAndroid17CpioEntryCount===24&&m3lab.newCpioEntries===29
   &&m3lab.addedOriginalStockRecords.length===5
   &&m3lab.onlyAddedTwoDirsAndThreeGsiPublicKeyFiles===true
   &&m3lab.originalA17CpioRawRecordsPreserved===true
   &&m3lab.unapprovedLegacySepolicyOrFsckNotCopied===true
   &&m3lab.targetStockVendorBootPreserved===true&&m3lab.stockFstabUnmodified===true
   &&m3lab.oemSigned===false&&m3lab.avbTrustedByOem===false
   &&m3lab.selinuxDisabled===false&&m3lab.avbVerificationDisabled===false
   &&m3lab.bootTested===false&&m3lab.flashable===false
   &&m3parser.bootHeaderVersion===3&&m3parser.kernelBytes===53534736
   &&m3parser.ramdiskBytes===m3lab.newRamdiskGzipBytes
   &&m3parser.sha256===m3lab.kernelV2Sha256&&sha(get(m3image))===m3sha,
   'M3 target GSI public key lab source SHA/header/ABI or no-flash flags invalid');
 gate('M3 TARGET GSI AVB PUBLIC KEY RESOURCE REPACK (PC ONLY)','PASS_STATIC_ONLY',
   'Research-only 55,803,904-byte boot v3 preserves all 24 A17 generic CPIO entries, adds exactly original munch two AVB dirs and three 1032-byte GSI PUBLIC key files; no old sepolicy, fsck or donor vendor modules transplanted. NOT signed or flashable');
 const m3checked=json('logs/compat-lab/m3-independent-cpio-publickeys-avb-v1.json');
 assert(m3checked.status==='M3_INDEPENDENT_AVB_PUBLIC_KEY_CPIO_AND_OEM_TRUST_VALIDATED_NOT_FLASHABLE'
   &&m3checked.m3BootSha256===m3sha&&m3checked.m3BootBytes===55803904
   &&m3checked.m2OriginalAndroid17Entries===24&&m3checked.m3Entries===29
   &&m3checked.allOriginal24EntriesMetadataAndPayloadUnchanged===true
   &&m3checked.threeGsiPublicKeysExactlyMatchStockMunch===true
   &&m3checked.oldBinarySelinuxAndE2fsckNotCopied===true
   &&m3checked.stockOemAvbDigestValidated===true
   &&m3checked.m3LabMatchesStockOemAvb===false
   &&m3checked.noAvbOrSelinuxDisabling===true
   &&m3checked.deviceBooted===false&&m3checked.flashable===false,
   'M3 independent CPIO and OEM AVB verifier lost source integrity or falsely cleared trust');
 gate('M3 INDEPENDENT OEM AVB REJECTION OF PUBLIC KEY LAB','EXPECTED_AVB_MISMATCH',
   'Independent verification confirms exact three public keys and 24 untouched A17 CPIO entries; stock vbmeta authenticates only original boot, NOT unsigned M3 trial, even padded. No AVB/SELinux bypass, no device boot, no release readiness');
 // M4 exact replay of already-existing mapping v4 with pinned AOSP secilc.
 const m4Policy=json('logs/compat-lab/m4-init-selinux-replay-v1.json');
 assert(m4Policy.status==='M4_A17_INIT_SEPOLICY_LINK_REPRODUCED_STRICT_NEVERALLOW_BLOCKED'
   &&m4Policy.toolSha256==='30cfd9950ad048b02b86cc1ae13cff1ca221792c369c5788cd3c061b22be50d9'
   &&m4Policy.originalVendorPlatformSelinuxVersion==='30.0'
   &&m4Policy.cases.length===4&&m4Policy.cases.every(x=>x.allInputHashesVerified===true)
   &&JSON.stringify(m4Policy.cases.map(x=>x.case))===JSON.stringify(['stock-original','a17-stock30','a17-reference30','a17-patch-v4'])
   &&m4Policy.cases.every(x=>x.initEquivalent.exitCode===0&&x.strictDiagnostics.exitCode!==0)
   &&JSON.stringify(m4Policy.cases.map(x=>x.strictDiagnostics.strictNeverallowDiagnosticBlocks))===JSON.stringify([203,314,316,316])
   &&m4Policy.cases[3].initEquivalent.policySha256==='68fc5a11c6030aa9c94c6366c840fe5ebccfc4ca7cce0daca3ea6055ad1dd805'
   &&m4Policy.stockControlInitLinkPassed===true&&m4Policy.hybridV4InitLinkPassed===true
   &&m4Policy.hybridV4NeverallowStrictFailed===true
   &&m4Policy.secilcOutputOnlyEphemeralTmpfs===true
   &&m4Policy.noSecurityPolicyBypassedOnDevice===true
   &&m4Policy.notFlashable===true&&m4Policy.noActualInitRuntime===true,
   'M4 exact init/sepolicy split-policy replay failed or mislabeled security readiness');
 gate('M4 A17 SELINUX30 PATCHSET V4 REPRODUCIBLE INIT LINK','PASS_BUILD_ONLY',
   'Pinned AOSP secilc reproducibly links stock and three hybrid policies with init-style -N to same historical SHA; v4 policy SHA 68fc5a11..., strict diagnostic counts stock 203, donor-stock 314, donor-reference/v4 316. Link is NOT security CTS, enforcing runtime or boot success');
 gate('M4 STRICT NEVERALLOW / SOURCE POLICY RELEASE','INCOMPATIBLE_STATIC',
   'All four host strict CIL replays fail diagnostics, including native stock 203 (hybrid v4 316). These counts alone cannot rank exploitability or prove runtime failure; source neverallow/treble tests and on-device AVC remain unverified. No permissive SELinux or neverallow-removal performed');
 const m4Fsck=json('logs/compat-lab/m4-firststage-fsck-provenance-v1.json');
 assert(m4Fsck.status==='M4_FIRST_STAGE_METADATA_EXT4_FSCK_RUNTIME_PATH_UNKNOWN'
   &&m4Fsck.vendorBootAndPartitionFstabsIdentical===true
   &&m4Fsck.metadataFirstStageCheck.mount==='/metadata'
   &&m4Fsck.metadataFirstStageCheck.fs==='ext4'
   &&m4Fsck.metadataFirstStageCheck.firstStage===true
   &&m4Fsck.metadataFirstStageCheck.check===true
   &&m4Fsck.stockBootE2fsckBytes===1102712
   &&m4Fsck.stockBootE2fsckELF.neededCount===0
   &&m4Fsck.donorAndroid17SystemE2fsckELF.neededCount===9
   &&m4Fsck.m3A17GenericInitE2fsckPresent===false
   &&m4Fsck.donorAndroid17InitBootE2fsckPresent===false
   &&m4Fsck.actualFirstStageFsckToolResolutionAndOrderUnknown===true
   &&m4Fsck.originalStockBootE2fsckExecuted===false
   &&m4Fsck.donorAndroid17E2fsckExecuted===false
   &&m4Fsck.notFlashable===true,
   'M4 original first-stage /metadata fsck or ELF loader audit invalid');
 gate('M4 FIRST-STAGE METADATA FSCK TOOL PATH / A17 ABI','INCOMPATIBLE_STATIC',
   'Actual K40S vendor_boot fstab has /metadata ext4 first_stage_mount,check. Stock ramdisk embeds 1,102,712-byte standalone AArch64 e2fsck (no DT_NEEDED); M3 generic A17 init ramdisk lacks it; A17 /system/bin/e2fsck needs 9 shared libraries. First-stage tool availability depends on mount/linker order and has NOT been verified; no fsck was run');
 // M5 verified AOSP Android17.0.0_r1 source and original EROFS inode link audit.
 const m5src=json('logs/compat-lab/m5-firststage-source-and-hardware-safety-v1.json');
 const m5links=json('logs/compat-lab/m5-system-elf-symlink-v1.json');
 assert(m5src.status==='M5_FIRST_STAGE_SOURCE_TRACED_BOOT_GO_NO_GO_BLOCKED'
   &&m5src.sourceTag==='android-17.0.0_r1'
   &&m5src.verifiedAospGitSources.length===2
   &&m5src.verifiedAospGitSources[0].commit==='545d2487e38192a2ce25040897ced877cf6b4f53'
   &&m5src.verifiedAospGitSources[1].commit==='157112fcbaa00b6e84c63146cfde249c56cd652c'
   &&m5src.sourceSha256[2].sha256==='8d90479395d43fac3023ad049123b98cdabb6e490254015506e9825d0bc92420'
   &&m5src.aospCallChain.length===6
   &&m5src.systemMountBeforeOtherFirstStageByAospSource===true
   &&m5src.targetSystemErOFSFirstStageFstabEntries===2
   &&m5src.targetMetadataExt4FirstStageCheck===true
   &&m5src.missingFirstStageE2fsckNotAutomaticallyFatalInAospSource===true
   &&m5src.noE2fsckExecuted===true&&m5src.notFlashable===true,
   'M5 source-proven first-stage mount/fsck ordering mismatched');
 gate('M5 PINNED ANDROID17 AOSP FS_MGR INIT FIRST-STAGE TRACE','PASS_SOURCE_ONLY',
   'Exact AOSP 17.0.0_r1 source commits and fs_mgr.cpp SHA pinned, 6 call sites verified: /system first-stage mounted+SwitchRoot before /metadata ext4 check, /system/bin/e2fsck accessed with skip-on-unavailable branch, __mount still attempted. AOSP reference source only, NOT Xiaomi runtime proof');
 assert(m5links.status==='M5_A17_SYSTEM_SOURCE_INLINE_APEX_RUNTIME_LINKS_CONFIRMED'
   &&m5links.inlineSymlinkRecords.length===3
   &&m5links.allThreeCriticalLinksTargetRuntimeApex===true
   &&m5links.actualFirstStageRuntimeApexAvailabilityProven===false
   &&m5links.sourceSystemImageSha256HostVerified==='68b5a27a0fb3412eac58009f12745c5e50002223a9982c4d57717537754c90a7'
   &&m5src.a17E2fsckRequiredDirectLibs===9
   &&m5src.runtimeApexAvailableBeforeMetadataProven===false
   &&m5src.firstStageE2fsckReliablyRunsBeforeMetadataProven===false
   &&m5links.deviceBootTested===false
   &&m5links.sourceImagesModified===false
   &&m5links.executableLaunched===false&&m5links.notFlashable===true,
   'M5 source EROFS/runtime APEX ELF evidence falsely claims early loader available');
 gate('M5 E2FSCK RUNTIME APEX LINKER AVAILABILITY','RUNTIME_UNVERIFIED',
   'Direct inode reads in verified Android17 system EROFS show libc/libdl/linker64 symlink to /apex/com.android.runtime, donor e2fsck has 9 shared dependencies; mounting /system before /metadata is not enough to certify APEX boot-stage linker availability. fsck tool may be skipped or fail exec. No filesystem was checked');
 assert(m5src.safety.targetDtboStockOnlyPropertyCount===24
   &&m5src.safety.chargerJeitaBqStockOnlyPropertyCount===15
   &&m5src.safety.stockVendorKoCount===44
   &&m5src.safety.stockVendorModulesCompatibleWithTrialKernel===false
   &&m5src.safety.audioEarlyInitSourceCandidates===26
   &&m5src.safety.audioEarlyInitRuntimeVerified===false
   &&m5src.safety.chargeAndThermalSafeForDeviceBoot===false
   &&m5src.safety.originalOemAvbTrustForResearchBoot===false
   &&m5src.releaseDecision==='NO_GO_HARDWARE_BOOT_WITH_PRESENT_TRIAL_IMAGES'
   &&m5src.remainingReleaseBlockers===8&&m5src.notFlashable===true,
   'M5 battery JEITA/DTBO kernel module or OEM AVB hardware gate incorrectly cleared');
 gate('M5 K40S CHARGING JEITA BQ2597X AND 44 KO DEVICE BOOT VETO','HARDWARE_NO_GO',
   'Trial DTBO lacks 15 original K40S charging/JEITA/BQ2597x property names; 44 stock vendor modules require 4.19.157 and are not compatible with 4.19.325, despite 26 audio source candidates. No battery/thermal validation, no OEM AVB signature. Explicit NO GO for device boot/flash');
 // M6 read-only original DTBO FDT property and overlay-target provenance.
 const m6raw=json('logs/compat-lab/m6-charging-dtbo-raw-provenance-v1.json');
 const m6bind=json('logs/compat-lab/m6-charging-overlay-binding-v1.json');
 assert(m6raw.status==='M6_READ_ONLY_STOCK_CHARGING_PROPERTY_PROVENANCE_NO_GO'
   &&m6raw.source.entries===27&&m6raw.selectedIndex===16
   &&m6raw.stockEntries.length===27&&m6raw.stockEntries[16].records.length===18
   &&new Set(m6raw.stockEntries[16].records.map(x=>x.name)).size===15
   &&m6raw.stockEntries[16].records.filter(x=>x.name.startsWith('ti,bq')).length===6
   &&m6raw.stockEntries[16].records.filter(x=>x.name.startsWith('ti,bq')).every(x=>x.length===0)
   &&m6raw.trialMissingChargingNames.length===15
   &&m6raw.notFlashable===true&&m6raw.runtimeValidated===false
   &&sha(get(m6raw.source.path))===m6raw.source.sha256
   &&sha(get(m6raw.trial.path))===m6raw.trial.sha256,
   'M6 stock charging raw values/source hash changed or boot safety mislabeled');
 gate('M6 27 STOCK DTBO CHARGING DATA SOURCE INTEGRITY','PASS_SOURCE_ONLY',
   'All 27 original K40S DTBO entries source-checked; entry16 retains 18 raw charging instances (12 battery tables, 6 zero-length BQ2597x boolean flags) over 15 names; all 15 absent from trial DTBO. Only offline evidence, no safe battery variant established');
 const m6symbols={'/fragment@113':'qupv3_se15_i2c','/fragment@116':'qupv3_se11_i2c','/fragment@118':'soc'};
 assert(m6bind.status==='M6_SOURCE_FDT_FRAGMENT_LINKS_EXTRACTED_RUNTIME_UNRESOLVED_NO_GO'
   &&m6bind.source.sha256===m6raw.source.sha256
   &&m6bind.trial.sha256===m6raw.trial.sha256
   &&m6bind.source.selectedIndex===m6raw.selectedIndex
   &&m6bind.source.selectedEntrySha256===m6raw.stockEntries[16].sha256
   &&m6bind.sourceFixupsSymbolCount===133&&m6bind.chargerFragmentCount===3
   &&m6bind.sourceBatteryTableInstances===12&&m6bind.sourceZeroByteBooleanFlags===6
   &&m6bind.sourceChargingPropertyInstances===18&&m6bind.sourceUniqueChargingPropertyNames===15
   &&m6bind.fragments.every(x=>x.targetPhandleBE===0xffffffff
     &&x.targetResolvedAgainstLiveBaseDtb===false
     &&x.fixupReferences.length===1
     &&x.fixupReferences[0].symbol===m6symbols[x.fragment])
   &&m6bind.driverBindingSourceMatched===false
   &&m6bind.baseDtbAndOverlayMerged===false
   &&m6bind.selectedRealDeviceBatteryProfile===false
   &&m6bind.deviceRuntimeValidated===false&&m6bind.notFlashable===true
   &&m6bind.releaseDecision==='NO_GO_FDT_TARGET_REQUIRES_BASE_DTB_BINDING_AND_BATTERY_VARIANT_PROOF',
   'M6 charger fragment fixups/driver/variant gate incorrectly cleared');
 gate('M6 CHARGER FDT FIXUPS / BASE DTB / BATTERY PROFILE VETO','HARDWARE_NO_GO',
   'Original entry16 battery/BQ fragments 113/116/118 have unresolved 0xffffffff target phandles and __fixups__ symbols qupv3_se15_i2c, qupv3_se11_i2c, soc. Stock base DTB symbols are now independently located, but actual device selector, charger driver behavior, selected battery profile and runtime remain unproven; do NOT transplant thresholds or flash trial DTBO');
 const m6base=json('logs/compat-lab/m6-vendorboot-base-dtb-bindings-v1.json');
 const m6expectedTargets={
  qupv3_se15_i2c:['/soc/i2c@884000',1504],
  qupv3_se11_i2c:['/soc/i2c@a8c000',1492],
  soc:['/soc',854]
 };
 assert(m6base.status==='M6_STOCK_VENDOR_BOOT_BASE_DTB_SYMBOL_BINDINGS_SOURCE_ONLY_DEVICE_NO_GO'
   &&m6base.originalVendorBoot.headerVersion===3
   &&m6base.originalVendorBoot.dtbBytes===1613352
   &&m6base.scannedFdtCount===4&&m6base.scannedTotalBytes===1613352
   &&sha(get(m6base.originalVendorBoot.path))===m6base.originalVendorBoot.sha256
   &&m6base.inputOverlayReportSha256===sha(get('logs/compat-lab/m6-charging-overlay-binding-v1.json'))
   &&m6base.baseFdtEntries.length===4
   &&m6base.baseFdtEntries.slice(0,3).every(e=>
     e.allThreeBindingTargetsExistWithPhandle===true
     &&e.bindingSymbols.length===3
     &&e.bindingSymbols.every(b=>
       b.sourceResolvedToBaseFdtNode===true
       &&b.targetPaths.length===1
       &&b.targetPaths[0]===m6expectedTargets[b.symbol]?.[0]
       &&b.targetNodePhandle===m6expectedTargets[b.symbol]?.[1]))
   &&m6base.baseFdtEntries[3].hasSymbolsNode===false
   &&m6base.actualSelectedHardwareDtbUnknown===true
   &&m6base.actualSelectedBatteryProfileUnknown===true
   &&m6base.sourceFixupToRuntimeDriverVerified===false
   &&m6base.overlayMergedIntoBaseDtb===false
   &&m6base.noImagesEdited===true&&m6base.phoneTouched===false&&m6base.notFlashable===true,
   'M6 stock vendor_boot base DTB external fixup symbol provenance changed');
 gate('M6 OEM VENDOR_BOOT BASE DTB CHARGER FIXUP SYMBOL RESOLUTION','PASS_SOURCE_ONLY',
   'Authentic stock vendor_boot SHA confirms three Kona SoC base FDTs (v1/v2/v2.1) all map qupv3_se15_i2c -> /soc/i2c@884000 phandle 1504, qupv3_se11_i2c -> /soc/i2c@a8c000 phandle 1492 and soc -> /soc phandle 854; fourth tiny FDT has no symbols. This proves source symbol/node presence only, not chosen device DTB, charge driver operation, safe battery profiles or AVB boot readiness');
 // M7: source-only 27-entry identity and exact munch charger binding.
 // Re-run both read-only parsers so historical JSON alone cannot mark safety PASS.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m7-stock-board-and-battery.js'),'--verify'],{stdio:'pipe'});
 const m7board=json('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json');
 assert(m7board.status==='M7_AUTHENTIC_STOCK_MUNCH_DTBO_BOARD_ID_UNIQUE_BATTERY_SELECTION_UNRESOLVED'
   &&m7board.uniquelyNamedMunchIndex===16&&m7board.uniquelyRootBoardId50Index===16
   &&m7board.allStockEntries.length===27
   &&m7board.originalMunchDtbSha256===m6raw.stockEntries[16].sha256
   &&m7board.inputOriginalSha256===m6raw.source.sha256
   &&m7board.inputTrialSha256===m6raw.trial.sha256
   &&JSON.stringify(m7board.originalMunchEntry.rootBoardId)==='[[50,0]]'
   &&JSON.stringify(m7board.trialRoot.boardId)==='[[50,0]]'
   &&m7board.batteryProfileNodeCount===5
   &&m7board.suffixedRangePropertyCount===12
   &&m7board.unsuffixedStandardRangePropertyCount===4
   &&m7board.booleanBQ2597xSourceFlags.length===6
   &&m7board.sourceOverlayDedicatedToMunch===true
   &&m7board.sourceOverlayRuntimeSelectedByBootloaderVerified===false
   &&m7board.active6008001000BatteryVariantKnown===false
   &&m7board.noChargingSafetyValuesPorted===true
   &&m7board.noImageChanged===true&&m7board.noDeviceAction===true&&m7board.notFlashable===true,
   'M7 OEM munch DTBO board identity/profile provenance incomplete or falsely runtime-cleared');
 gate('M7 OEM EXACT MUNCH BOARD-ID 50 AND 27 DTBO PROFILE SOURCE','PASS_SOURCE_ONLY',
   'All 27 original DTBO entry hashes/model/board IDs checked: unique Xiaomi munch model AND qcom,board-id [50,0] both index 16, trial root also munch [50,0]. Source identity proven, physical bootloader selection not; five battery-data nodes, 12 suffixed and four unsuffixed psyche charging ranges, runtime battery ID unknown');
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m7-munch-charger-source-compat.js'),'--verify'],{stdio:'pipe'});
 const m7driver=json('logs/compat-lab/m7-munch-charger-profile-source-compat-v2.json');
 assert(m7driver.status==='M7_MUNCH_CHARGER_SOURCE_SELECTED_AND_STOCK_TRIAL_PROFILE_BYTES_AUDITED_NO_RUNTIME_GO'
   &&m7driver.sourceBoardIdentityUniqueMunchBoard50===true
   &&m7driver.originalMunchEntryIndex===16
   &&m7driver.pinnedKernelCommit==='6b34d24765327d746074c8e53b5ad0d24a51acc7'
   &&m7driver.pinnedSourceGitBlobCount===7
   &&m7driver.trialKernelImageSha256===modInit.trialKernelImageSha256
   &&m7driver.trialProfileCount===1
   &&m7driver.directStandardChargingTableReaders.length===4
   &&m7driver.directStandardChargingTableReaders.every(x=>x.directReaderFound===true)
   &&m7driver.kernelMunchChargerConfigY.length===2
   &&m7driver.trialLinkedKernelChargerSymbols.length===3
   &&m7driver.trialLinkedKernelChargerSymbols.every(x=>x.present===true)
   &&m7driver.directlyDeclaredPinnedMunchBatteryDtsiPropertyCount===5
   &&m7driver.pinnedSourceMatchedTrialProfilePropertyCount===5
   &&m7driver.noBatteryValuePorted===true
   &&m7driver.noChargerFlagsChanged===true
   &&m7driver.noFirmwareModified===true&&m7driver.phoneTouched===false&&m7driver.notFlashable===true,
   'M7 exact Munch charger source/config/linked symbol provenance changed');
 gate('M7 MUNCH CHARGER SPECIFIC DRIVER CONFIG AND SOURCE MATCH','PASS_SOURCE_ONLY',
   'Pinned exact kernel commit contains munch step-chg-jeita and TI BQ2597x drivers; CONFIG_QPNP_SMB5_MUNCH=y and CONFIG_BQ2597X_CHARGE_PUMP_STANDALONE_MUNCH=y, linked smb5_probe/bq2597x_charger_probe/read_range_data_from_node. Five trial profile numeric properties byte-match exact pinned Munch battery DTS; this proves source provenance, NOT OEM-equivalent charging or runtime safety');
 assert(m7driver.identicalTrackedCount===3
   &&m7driver.fourStandardChargingTableByteMatches===0
   &&m7driver.standardBatteryTableAndMaxVoltage32bitDrift.length===5
   &&m7driver.standardBatteryTableAndMaxVoltage32bitDrift.every(x=>x.byteIdentical===false&&x.changedCellsCount>0)
   &&m7driver.stockSuffixedPropertyCount===12&&m7driver.suffixNamesPresentInTrialProfile===0
   &&m7driver.exactSuffixNamedReadersInExaminedMunchStepJeitaDriver.length===0
   &&m7driver.examinedMunchDriverOnlyNotAllPossibleReaderPaths===true
   &&m7driver.bqBooleanFlagPresence.original.length===2
   &&m7driver.bqBooleanFlagPresence.original.every(x=>x.props.length===3&&x.props.every(y=>y.present===true&&y.bytes===0))
   &&m7driver.bqBooleanFlagPresence.trial.length===2
   &&m7driver.bqBooleanFlagPresence.trial.every(x=>x.props.length===3&&x.props.every(y=>y.present===false))
   &&m7driver.activeBatteryProfileVerified===false
   &&m7driver.physicalBatteryIdMeasured===false
   &&m7driver.batteryChargeSafetyRuntimeValidated===false
   &&m7driver.originalAndTrialProfileEquivalentAtRuntime===false
   &&m7driver.releaseDecision==='NO_GO_CHARGER_DRIVER_SOURCE_PROVEN_PROFILE_RUNTIME_AND_SAFETY_NOT_PROVEN',
   'M7 direct OEM/trial battery JEITA/max-voltage safety mismatch or battery profile incorrectly cleared');
 gate('M7 OEM VERSUS TRIAL DIRECT CHARGING PROFILE AND BQ SAFETY','HARDWARE_NO_GO',
   'Exact qcom,psyche stock and trial battery ID/type/fast-charge metadata largely agree, but all FOUR standard JEITA/step-charge ranges directly read by trial driver and max-voltage value differ from OEM; 12 suffix-only tables lack direct readers in examined source, NOT proof unused everywhere. Stock BQ master/slave have 6 flag presences disabling bus safety alarms/OCP that trial source omits; do not copy/enable flags blindly. Battery actual ID/probe/thermal/AVB runtime NO GO');
 // M8: independently regenerate C-type signed threshold/unsigned value
 // triple arrays from original + trial FDT bytes. A syntax PASS is never safety PASS.
 require('child_process').execFileSync(process.execPath,
   [get('tools/compat-lab/audit-m8-jeita-tuple-safety.js'),'--verify'],{stdio:'pipe'});
 const m8chg=json('logs/compat-lab/m8-charging-jeita-tuple-and-battery-selector-v1.json');
 assert(m8chg.status==='M8_FOUR_CHARGER_TUPLE_RANGES_AND_BATTERY_SELECTOR_SOURCE_AUDITED_RUNTIME_NO_GO'
   &&m8chg.sourceM7BoardIdSha256===sha(get('logs/compat-lab/m7-stock-munch-board-id-and-battery-profile-v1.json'))
   &&m8chg.sourceM7ChargerSha256===sha(get('logs/compat-lab/m7-munch-charger-profile-source-compat-v2.json'))
   &&m8chg.sourceGitBundleSha256===sha(get('research/kernel-m8-jeita-reader-pinned-v1.json'))
   &&m8chg.sourceOriginalDtboSha256===m6raw.source.sha256
   &&m8chg.sourceTrialDtboSha256===m6raw.trial.sha256
   &&m8chg.pinnedKernelCommit===m7driver.pinnedKernelCommit
   &&m8chg.namedDirectReaderCount===4&&m8chg.decodedOriginalAndTrialTables.length===4
   &&JSON.stringify(m8chg.decodedOriginalAndTrialTables.map(x=>x.originalTuples.length))==='[6,6,5,2]'
   &&JSON.stringify(m8chg.decodedOriginalAndTrialTables.map(x=>x.trialTuples.length))==='[6,6,5,2]'
   &&m8chg.decodedOriginalAndTrialTables.every(x=>x.bothConfigsSourceCheckPass===true)
   &&m8chg.staticRangeValidationPassedForBoth===true
   &&m8chg.sourceClampSimulationOnly===true
   &&m8chg.batterySelection.originalKohm===100
   &&m8chg.batterySelection.trialKohm===100
   &&JSON.stringify(m8chg.batterySelection.originalCandidateKohmInclusive)==='[85,115]'
   &&JSON.stringify(m8chg.batterySelection.trialCandidateKohmInclusive)==='[85,115]'
   &&m8chg.batterySelection.actualMeasuredBmsResistanceUnknown===true
   &&m8chg.batterySelection.realSelectedProfileUnknown===true
   &&m8chg.noParameterApplied===true
   &&m8chg.noBatterySafetySettingsChanged===true
   &&m8chg.noImagesModified===true&&m8chg.noPhoneActions===true&&m8chg.notFlashable===true,
   'M8 JEITA source-driven tuple reader or BMS selection provenance changed');
 gate('M8 FOUR CHARGING TABLES THREE-CELL DRIVER FORMAT AND SOURCE BMS SELECTOR','PASS_SOURCE_ONLY',
   'Original and trial Munch qcom,psyche direct JEITA/step tuples decode to 6/6/5/2 triples: pinned signed range threshold + unsigned value C header, max 6 entries, max 2 cold, bounds/order source check passed. Source BMS candidate battery 100 kohm within profile 85–115 kohm with 15% tolerance; physical battery unknown. Driver clamp simulation does not imply thermal safety');
 assert(m8chg.originalMaxVoltageUv===4440000
   &&m8chg.trialMaxVoltageUv===4490000
   &&m8chg.deltaTrialMinusOriginalVoltageUv===50000
   &&m8chg.totalDifferingCells===21
   &&JSON.stringify(m8chg.decodedOriginalAndTrialTables.map(x=>x.changedCellCount))==='[2,8,10,1]'
   &&m8chg.decodedOriginalAndTrialTables.every(x=>x.changedCellCount>0)
   &&m8chg.chargerHardwareSafetyValidated===false
   &&m8chg.physicalBatteryProfileSelected===false
   &&m8chg.releaseDecision==='NO_GO_OEM_VS_TRIAL_JEITA_TUPLE_DRIFT_PHYSICAL_BATTERY_NOT_VERIFIED',
   'M8 voltage and thermal charging profile difference safety veto was wrongly lifted');
 gate('M8 +50 MILLIVOLT OEM MAX-VOLTAGE AND 21 JEITA CELLS HARDWARE VETO','HARDWARE_NO_GO',
   'Authentic OEM battery-profile qcom,max-voltage-uv is 4.440V versus trial 4.490V (+50mV); 21 of 57 directly-used JEITA/step table cells differ. All tables parse within pinned driver source count/bounds, which does NOT establish safe charging, real battery ID or runtime control. No battery table or BQ safety flags may be blindly transplanted; ROM NOT FLASHABLE');
 // Trial kernel versus stock vendor (static): logs/compat-lab/kernel-vendor-compat-report.md
 const ifc=json('logs/compat-lab/kernel/stock-vs-trial-interfaces.json');
 for(const n of ['disp_param','panel_info','doze_brightness','brightness_clone'])assert(ifc.names[n].stock&&ifc.names[n].trial,'display sysfs name missing in a kernel: '+n);
 const dtc=json('logs/compat-lab/kernel/dtbo-stock-vs-built.json');
 assert(dtc.closestStockEntry===16&&JSON.stringify(dtc.built.boardId)==='[[50,0]]'&&dtc.built.panels.includes('qcom,mdss_dsi_l11r_38_08_0a_dsc_cmd'),'dtbo comparison changed');
 gate('TRIAL KERNEL VS STOCK VENDOR INTERFACES (STATIC)','DIAGNOSTIC','Display sysfs names used by stock vendor binaries exist in both kernels; built munch overlay has board-id <50 0> and the l11r panel like stock dtbo entry 16, but stock has '+dtc.propNamesOnlyInStock.length+' property names the build lacks (charging step/jeita tables, bq2597x flags); 44 stock .ko cannot load on 4.19.325. String/DT comparison only');
 // PC test images v2 (product, mi_ext with munch properties). NOT FOR FLASHING.
 const img2={product:['6603ee12ff1ca30bc46ced05fc8aa7be9ec633a7711ad85e780313d1fdc7feb4',2277,1,2],mi_ext:['afbecc0b5c41ca4cd86fa5b3f10df5bbdb68d13698487fe237b558a949037124',190,0,1]};
 for(const [n,[h,inodes,added,ov]] of Object.entries(img2)){
  const r=json('work/compat-lab/test-images-v2/out/'+n+'.report.json');
  assert(r.status==='PC_TEST_IMAGE_NOT_FOR_FLASHING'&&r.outputSha256===h&&r.inodesBefore===inodes&&r.inodesAfter===inodes+added&&r.overlay.length===ov,'test image v2 report unexpected: '+n);
  assert(r.unexpectedDifferenceCount===0&&r.overlayNotApplied.length===0,'test image v2 integrity diff failed: '+n);
  assert(fs.statSync(get('work/compat-lab/test-images-v2/out/'+n+'.img')).size===r.outputBytes,'test image v2 size changed: '+n);
 }
 const prop2=fs.readFileSync(get('work/compat-lab/test-images-v2/overlay-product/etc/build.prop'),'utf8');
 assert(/^ro\.sf\.lcd_density=440$/m.test(prop2)&&/^persist\.miui\.density_v2=440$/m.test(prop2)&&!/density(_v2)?=520/.test(prop2),'product density overlay unexpected');
 assert(/^ro\.product\.mod_device=munch$/m.test(fs.readFileSync(get('work/compat-lab/test-images-v2/overlay-mi_ext/etc/build.prop'),'utf8')),'mi_ext mod_device overlay unexpected');
 const layout2=json('logs/compat-lab/test-images-v2-super-layout.json');
 assert(layout2.fits===true&&layout2.variant==='v2','super size budget v2 unexpected');
 gate('PC TEST IMAGES V2 PRODUCT/MI_EXT (NOT FOR FLASHING)','PASS_STATIC_ONLY','product.img (+munch device_features, density 440) and mi_ext.img (mod_device munch) rebuilt; every original inode identical (2277/190); super budget with v1 system/system_ext fits ('+layout2.freeInGroupBytes+' bytes free). Image SHA256 recorded in reports (4.3 GB product not re-hashed by QA). Device overlays, locale/region, camera, CN apps NOT adapted; never booted');
 // Munch device overlays v1 + product v3. NOT FOR FLASHING.
 const ovl=json('work/compat-lab/overlays-munch-v1/out/report.json');
 assert(ovl.status==='PC_TEST_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE'&&ovl.overlays.length===3,'munch overlay report unexpected');
 for(const o of ovl.overlays){
  assert(o.valueMismatches.length===0&&o.priority===3000&&o.isStatic===true,'munch overlay invalid: '+o.file);
  assert(sha(get('work/compat-lab/overlays-munch-v1/out/'+o.file))===o.sha256,'munch overlay bytes changed: '+o.file);
  assert(sha(get('work/compat-lab/test-images-v3/overlay-product/overlay/'+o.file))===o.sha256,'product v3 overlay input differs: '+o.file);
 }
 const p3=json('work/compat-lab/test-images-v3/out/product.report.json');
 assert(p3.outputSha256==='c2ed0cc716f5d77cf02d5aa46fdd56589335479b2e355024fac821332dd2313e'&&p3.inodesBefore===2277&&p3.inodesAfter===2281&&p3.overlay.length===5&&p3.unexpectedDifferenceCount===0&&p3.overlayNotApplied.length===0,'product v3 report unexpected');
 assert(fs.statSync(get('work/compat-lab/test-images-v3/out/product.img')).size===p3.outputBytes,'product v3 size changed');
 const layout3=json('logs/compat-lab/test-images-v3-super-layout.json');
 assert(layout3.fits===true&&layout3.variant==='v3','super size budget v3 unexpected');
 gate('MUNCH DEVICE OVERLAYS V1 + PRODUCT V3 (NOT FOR FLASHING)','PASS_STATIC_ONLY','3 new static RROs (priority 3000, test key) carry '+ovl.overlays.reduce((n,o)=>n+o.resources.length,0)+' munch hardware values (corner radius, status bar height, cutout, brightness tables, backlight bits); values equal the stock munch overlays; product v3 rebuilt with them, every original inode identical; super budget fits. Runtime effect (idmap, key semantics on Android 17) unverified');
 // Gboard Xiaomi.eu -> CNXM Android17 staging, independently verified with modern APK signer.
 // Never let a still-growing image or missing result report count as a passed EROFS build.
 const v4Product=json('work/compat-lab/globalization-v4/out/product.report.json');
 const v4Sha='5e3549df531115de6c08ad9ca70be0f8d4d93223fb8a0dee77f99963ef2cf1e1';
 assert(v4Product.status==='NON_FLASHABLE_V4_PRODUCT_IMAGE_PC_ONLY'&&v4Product.outputSha256===v4Sha
   &&v4Product.unexpectedDifferenceCount===0&&v4Product.notFlashable===true,
   'Product v4 prior source image status unexpectedly changed');
 assert(fs.statSync(get('work/compat-lab/globalization-v4/out/product.img')).size===v4Product.outputBytes,
   'Product v4 source size unexpectedly changed');
 const gboardStage=json('work/compat-lab/globalization-v5/gboard-stage-v1.json');
 const gboardSigner=json('logs/compat-lab/hyperos3-targeted-apk-sdk36-v2.json');
 const gboardSha='3099262121a201dcb2ae7e185bee6b2057287a5aeffae4be0e30f537e505e5b3';
 const gboardCert='7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053';
 const gboardRel='work/compat-lab/globalization-v5/overlay-product/app/LatinImeGoogle/LatinImeGoogle.apk';
 assert(gboardStage.status==='NON_FLASHABLE_GBOARD_ONLY_STAGED_PC_RESEARCH'
   &&gboardStage.packageName==='com.google.android.inputmethod.latin'
   &&gboardStage.stagedSha256===gboardSha&&gboardStage.sourceSha256===gboardSha
   &&gboardStage.signerForSdk37===gboardCert&&gboardStage.noImagesModified===true
   &&gboardStage.noOverlayRemovals===true&&gboardStage.installerExecuted===false,
   'Gboard stage claims unsupported deployment or changed source');
 assert(gboardSigner.status==='READ_ONLY_SDK36_APKSIGNER_VERIFICATION_API37'
   &&gboardSigner.verifiedCount===16&&gboardSigner.totalCount===16
   &&gboardSigner.entries.every(x=>x.verifiedForAndroid17),
   'Modern APK signature audit incomplete');
 const gboardCertRow=gboardSigner.entries.find(x=>x.side==='eu'&&x.packageName==='com.google.android.inputmethod.latin');
 assert(gboardCertRow&&gboardCertRow.signerForSdk37===gboardCert&&gboardCertRow.sha256===gboardSha,
   'Gboard effective signer certificate or original source hash mismatch');
 assert(sha(get(gboardRel))===gboardSha,'Gboard staged APK bytes changed');
 gate('GBOARD SDK37 SOURCE AND NONFLASHABLE V5 STAGE','PASS_SOURCE_ONLY',
   '16/16 matched HyperOS3 APKs signed correctly for Android17 API37 by modern Build Tools; EU Gboard SDK37 v3/v3.1 and source/staging SHA256 match, no app deletion and no phone change; runtime/privileges NOT tested');
 const v5ReportRel='work/compat-lab/globalization-v5/out/product.report.json';
 if(fs.existsSync(get(v5ReportRel))){
   const r5=json(v5ReportRel),changes=r5.changes;
   const newPaths=['app/LatinImeGoogle','app/LatinImeGoogle/LatinImeGoogle.apk'];
   assert(r5.status==='NON_FLASHABLE_V5_PRODUCT_IMAGE_PC_ONLY'&&r5.notFlashable===true
     &&r5.unsigned===true&&r5.noBootImage===true&&r5.deviceModified===false&&r5.noAppRemoval===true,
     'Product v5 incorrectly marked flashable or not a Gboard-only experiment');
   assert(r5.sourceSha256===v4Sha&&r5.sourceBytes===v4Product.outputBytes
     &&r5.gboardApkSha256===gboardSha&&r5.gboardSignerApi37===gboardCert,
     'Product v5 source image or Gboard identity differs from pinned preflight');
   assert(r5.sourceInodes===2284&&r5.resultInodes===2286
     &&JSON.stringify(changes.expectedNewPaths)===JSON.stringify(newPaths)
     &&changes.unexpectedDifferenceCount===0&&changes.unexpectedDifferences.length===0
     &&changes.missingApprovedPaths.length===0&&changes.gboardHashMismatch===false,
     'Product v5 unexpected inode/file change');
   assert(fs.statSync(get('work/compat-lab/globalization-v5/out/product.img')).size===r5.outputBytes,
     'Product v5 output image size changed');
   const before5=json('work/compat-lab/globalization-v5/out/product.manifest-before.json');
   const after5=json('work/compat-lab/globalization-v5/out/product.manifest-after.json');
   assert(Object.keys(before5).length===2284&&Object.keys(after5).length===2286,
     'Product v5 before/after manifest counts changed');
   for(const [key,row] of Object.entries(before5))
     assert(JSON.stringify(row)===JSON.stringify(after5[key]),'Original product v4 inode drift: '+key);
   assert(after5[newPaths[1]].sha256===gboardSha,'Gboard inside final product v5 differs');
   gate('PRODUCT V5 EROFS AND INODE DIFF (NOT FOR FLASHING)','PASS_STATIC_ONLY',
     'Rebuilt v4 product with exactly one normal Gboard APK; 2284 original inodes preserved byte/metadata/xattr-for-xattr and 2 new paths; builder fsck EROFS and re-extraction PASS, image unsigned/no boot/device test');
 }else{
   gate('PRODUCT V5 EROFS AND INODE DIFF (NOT FOR FLASHING)','AWAITING_VALIDATED_REPORT',
     'Gboard v5 image has no complete post-fsck/inode-diff report; a growing product.img is NOT proof of completion or compatibility');
 }
 // Xiaomi.eu-like goal: immutable donor/stock APK provenance and a separately verified GApps research source.
 // These checks NEVER authorize a deletion, APK replacement, system image build, or flash.
 const intlApk=json('logs/compat-lab/globalization-apk-inventory-v1.json');
 const intlAapt2=json('logs/compat-lab/globalization-apk-recovery-v1.json');
 const intlAxml=json('logs/compat-lab/globalization-axml-recovery-v1.json');
 const intlVendor=json('logs/compat-lab/stock-vendor-apk-audit-v1.json');
 const intlTriage=json('logs/compat-lab/globalization-triage-v1.json');
 const intlGapps=json('logs/compat-lab/nikgapps-core-apk-source-audit.json');
 assert(intlApk.status==='SOURCE_APK_MANIFEST_INVENTORY_ONLY_NOT_REMOVAL_APPROVAL'&&
  intlApk.totals.apkFiles===745&&intlApk.totals.parsed===648&&intlApk.totals.failed===97,
  'Initial donor/stock APK source inventory mismatch');
 assert(intlAapt2.counts.aapt2Recovered===72&&intlAapt2.counts.stillUnresolved===25,
  'AAPT2 recovery evidence changed');
 assert(intlAxml.totals.axmlRecovered===23&&intlAxml.totals.stillUnresolved===2,
  'Binary Android manifest recovery evidence changed');
 assert(intlVendor.vendorApks.length===13&&intlVendor.odmApks.length===0&&
  intlVendor.sourceImageSha256==='8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2'&&
  fs.statSync(get('work/munch/partitions/vendor_a.img')).size===1127686144,
  'Original stock vendor APK/source inventory changed');
 assert(intlTriage.status==='OFFLINE_PACKAGE_TRIAGE_NO_DELETE_NO_IMAGE_BUILD'&&
  intlTriage.counts.packageIdsRecovered===743&&intlTriage.counts.unresolvedNonZip===2&&
  intlTriage.counts.debloatReviewOnly===21&&intlTriage.counts.approvedDeletion===0&&
  intlTriage.counts.approvedReplacement===0&&intlTriage.originalImagesModified===false,
  'Internationalization triage must stay source-only and fail closed');
 assert(intlTriage.candidates.every(x=>x.removeApproved===false&&x.replaceApproved===false),
  'Unapproved deletion/replacement found in globalization triage');
 assert(intlGapps.status==='SOURCE_VERIFIED_GAPPS_DATA_ONLY_NOT_INSTALLED'&&
  intlGapps.androidVersion==='17'&&intlGapps.arch==='arm64-v8a'&&
  !intlGapps.installerExecuted&&!intlGapps.apksInstalled&&!intlGapps.imageModified,
  'GApps source was modified/installed or not Android17 ARM64');
 const gappsExpected='bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba';
 assert(intlGapps.officialSha256===gappsExpected&&
  sha(get('downloads/third-party/NikGapps-core-arm64-17-20261119-signed.zip'))===gappsExpected,
  'Research-only NikGapps official ZIP SHA256 mismatch');
 const gappsPkg=name=>intlGapps.apks.filter(x=>x.package===name);
 assert(intlGapps.apks.length===6&&intlGapps.apks.every(x=>x.signed===true),
  'Core GApps APK cert verification or inventory count changed');
 assert(gappsPkg('com.google.android.gms').length===1&&
  gappsPkg('com.google.android.gsf').length===1&&
  gappsPkg('com.android.vending').length===1,
  'Google Play Core/Store/GSF source set changed');
 const donorPlay=intlApk.apkFiles.find(x=>x.partition==='donor-product'&&x.packageName==='com.android.vending');
 assert(donorPlay&&donorPlay.certSha256===gappsPkg('com.android.vending')[0].certSha256,
  'Donor Play Store original signing cert mismatches research source');
 assert(intlTriage.donorGoogle['com.google.android.gms'].length===0&&
  intlTriage.donorGoogle['com.google.android.gsf'].length===1&&
  intlTriage.donorGoogle['com.android.vending'].length===1,
  'Source identity of missing donor GmsCore base changed');
 gate('GLOBALIZATION APK + GAPPS SOURCE PROVENANCE','PASS_SOURCE_ONLY',
  '743/745 original donor/stock APK package IDs, 13 munch vendor APKs, 21 CN review candidates (0 approved removals); official NikGapps Android17 ARM64 ZIP SHA256 and six APK signers verified, standalone GmsCore candidate found. NO APK integration/boot proof');
 gate('FULL VIETNAMESE + INTERNATIONAL APPS + CN DEBLOAT','UNKNOWN',
  'Donor MIUISecurityCenter and MIUIThemeManager lack vi; Settings/SystemUI language resources and all runtime UX unverified. Donor lacks Google Play services base, GApps source only; 21 CN debloat candidates not removed. No globalized product v4 or on-device acceptance');
 // M15: static linker-namespace resolution of the 11 SHA-pinned original HAL ELFs (source only).
 const m15=json('logs/compat-lab/kernel/m15-linker-namespace-resolution-v1.json');
 const m15c=json('logs/compat-lab/kernel/m15-linker-namespace-resolution-control-no-vndk30-v1.json');
 assert(m15.status==='M15_STATIC_LINKER_NAMESPACE_RESOLUTION_SOURCE_ONLY_NOT_RUNTIME'&&m15.negativeControlWithoutVndk30===false&&m15.files.length===11,'M15 report status/count unexpected');
 assert(m15.files.every(f=>f.libraryProblems.length===0&&f.undefinedSymbolsNotExportedCount===0),'M15 static resolution now has unresolved libraries or symbols');
 assert(m15.uniqueDirectNeededCount===34&&m15.providerSummary.VNDK30_APEX===17&&m15.providerSummary.VENDOR===12&&m15.providerSummary.DONOR_SYSTEM===2&&m15.providerSummary.DONOR_RUNTIME_APEX===3,'M15 provider summary changed');
 assert(m15.wifiSystemIface.inVndkCore30===true&&m15.wifiSystemIface.vndk30ApexFile===true&&m15.wifiSystemIface.interfaceToolSymbolsExported.includes('_ZTVN7android11wifi_system13InterfaceToolE')&&m15.wifiSystemIface.inDonorSystemLib64===false,'M15 libwifi-system-iface provider finding changed');
 assert(m15.lists.llndk30NotInDonorList.length===0,'An LLNDK library of the vendor VNDK 30 list is no longer in the donor LLNDK list');
 assert(m15c.negativeControlWithoutVndk30===true&&m15c.files.every(f=>f.libraryProblems.length>0&&f.undefinedSymbolsNotExportedCount>0),'M15 negative control no longer detects the missing VNDK30 APEX');
 for(const f of m15.files)assert(sha(get('work/compat-lab/m13-stock-hal-elf/vendor/'+f.path))===f.sha256,'M15 analysed ELF differs from pinned M13 copy: '+f.path);
 gate('M15 STATIC LINKER NAMESPACE RESOLUTION OF 11 ORIGINAL HAL ELF','PASS_SOURCE_ONLY',
  'Rules transcribed from pinned AOSP android17 linkerconfig: all 11 original fingerprint/WiFi ELFs resolve every DT_NEEDED (34 unique: 17 VNDK30 APEX, 12 vendor, 2 donor LLNDK, 3 donor runtime APEX) with 0 undefined symbols unexported by the closure; libwifi-system-iface.so + InterfaceTool vtable come from the munch VNDK30 APEX; negative control without VNDK30 fails as expected. DT_NEEDED only, nothing executed');
 gate('M15 ANDROID17 RUNTIME LINKER DLOPEN AND CPP ABI HARDWARE VETO','HARDWARE_NO_GO',
  'Static name-level resolution is not runtime proof: dlopen/passthrough loads, Xiaomi linkerconfig changes, C++ ABI/vtable layout, symbol versions, HIDL registration and SELinux at runtime are unverified');
 // M16: static linker-namespace sweep of every dynamic ELF in the original vendor/odm (source only).
 const m16=json('logs/compat-lab/kernel/m16-vendor-static-linker-sweep-v1.json');
 const m16c=json('logs/compat-lab/kernel/m16-vendor-static-linker-sweep-control-no-vndk30-v1.json');
 assert(sha(get('logs/compat-lab/kernel/m16-vendor-static-linker-sweep-v1.json'))==='4fc380569d84b6f695abfca2c418af4d8d8c6da069eda9ba53d40782b16952ee','M16 sweep report bytes changed');
 assert(m16.status==='M16_FULL_VENDOR_STATIC_LINKER_SWEEP_SOURCE_ONLY_NOT_RUNTIME'&&m16.negativeControlWithoutVndk30===false,'M16 report status unexpected');
 assert(m16.summary.elfs===2090&&m16.summary.clean===2090&&m16.summary.withLibraryProblems===0&&m16.summary.executablesWithUnexportedSymbols===0&&m16.summary.sharedObjectsWithUnexportedSymbols===0&&m16.summary.undefinedSymbolReferencesChecked===209520,'M16 sweep summary changed');
 assert(Object.keys(m16.missingLibraries).length===0&&m16.symbolsExportedNowhere.count===0&&m16.filesWithFindings.length===0,'M16 sweep now has findings');
 assert(m16.llndkAbi.every(r=>!r.stockFile||r.donorFile)&&m16.llndkAbi.every(r=>!r.vendorElfsImportingRemoved||Object.keys(r.vendorElfsImportingRemoved).length===0),'M16 LLNDK regression: missing donor LLNDK file or vendor ELF importing a removed LLNDK symbol');
 assert(m16.dlopenCandidates.stockSystemOnlyGoneInDonor.length===0,'M16 dlopen candidate present in stock system but gone in donor');
 assert(m16c.negativeControlWithoutVndk30===true&&m16c.summary.withLibraryProblems>2000&&m16c.summary.clean<100,'M16 negative control no longer detects the missing VNDK30 APEX');
 gate('M16 FULL VENDOR STATIC LINKER NAMESPACE SWEEP (2090 ELF)','PASS_SOURCE_ONLY',
  'Every dynamic ELF of the original munch vendor (240 executables, 1850 shared objects; odm has none): 0 unresolved DT_NEEDED libraries and 0 of 209520 undefined symbol references unexported by the closure on munch vendor + munch VNDK30 APEX + donor A17 system/system_ext/runtime; no vendor ELF imports an LLNDK symbol removed in the donor; negative control without VNDK30 breaks 2053 ELFs. Static names only, nothing executed');
 gate('M16 VENDOR ON ANDROID17 RUNTIME BEHAVIOUR HARDWARE VETO','HARDWARE_NO_GO',
  'Linking by name is not behaviour: C++ ABI, dlopen targets (string heuristic only), Xiaomi linkerconfig, LLNDK/bionic semantics for Android 11-era vendor code, HIDL registration, kernel drivers and SELinux are unverified');
 // M17: donor Android 17 HIDL client string evidence versus munch vendor HIDL HALs (source only).
 const m17=json('logs/compat-lab/kernel/m17-combined-hidl-client-summary-v1.json');
 assert(sha(get('logs/compat-lab/kernel/m17-combined-hidl-client-summary-v1.json'))==='4c2db4a5058a7911a92885fbcecac759f028cd35377b1454e2a081bc879147da','M17 combined summary bytes changed');
 assert(sha(get('logs/compat-lab/kernel/m17-donor-hidl-client-evidence-v2.json'))==='31dca06f0047b69f98a1a30d3f983965ec3f4933e14a6727247511b1925b08d6','M17 descriptor scan report bytes changed');
 const m17s=m17.summary;
 assert(m17.status==='M17_COMBINED_HIDL_CLIENT_EVIDENCE_SOURCE_ONLY_NOT_RUNTIME'&&m17.rows.length===113,'M17 summary status/count unexpected');
 assert(m17s['aosp:JAVA_OR_NATIVE_DESCRIPTOR_CLIENT']===28&&m17s['aosp:NATIVE_SONAME_CONSUMER']===5&&m17s['aosp:NO_CLIENT_EVIDENCE']===3&&m17s['vendorExt:NO_CLIENT_EVIDENCE']===37,'M17 client evidence counts changed');
 for(const n of ['android.hardware.ir','android.hardware.memtrack','android.hardware.dumpstate','vendor.qti.hardware.radio.ims','vendor.nxp.hardware.nfc','vendor.dolby.hardware.dms'])assert(m17.noClientEvidence.includes(n),'M17 expected no-client HAL missing from list: '+n);
 for(const n of ['android.hardware.wifi','android.hardware.radio','android.hardware.camera.provider','android.hardware.biometrics.fingerprint','android.hardware.sensors','android.hardware.gnss'])assert(m17.rows.find(r=>r.pkg===n).final==='JAVA_OR_NATIVE_DESCRIPTOR_CLIENT','M17 core HAL lost its client evidence: '+n);
 gate('M17 DONOR A17 HIDL CLIENT CODE FOR MUNCH VENDOR HALS','PASS_SOURCE_ONLY',
  'String evidence over donor system/system_ext/product/mi_ext + 39 APEX payloads (6.79 GB): 33 of 36 AOSP HIDL HALs served by the munch vendor still have client code shipped in the donor (wifi, radio 1.5, camera provider 2.4, fingerprint 2.1, gnss, sensors, audio 6.0, composer 2.4, health 2.1, keymaster 4.0, usb, bluetooth ...); 40 of 77 vendor-extension HALs too. Shipped code only, not proven reachable');
 gate('M17 FEATURES WITHOUT HIDL CLIENT IN DONOR (IR, IMS/VOLTE, NXP NFC, DOLBY)','FUNCTIONAL_RISK',
  'No client evidence for android.hardware.ir@1.0 (IR blaster), memtrack, dumpstate, and for 37 vendor-extension HALs incl. vendor.qti.hardware.radio.ims/qtiradio/data.iwlan (VoLTE/VoWiFi, Qualcomm telephony extensions), vendor.nxp.hardware.nfc (donor ships an ST NFC app), vendor.dolby.hardware.dms. Static absence; would need AIDL shims or replacement apps, not attempted');
 // Candidate flash set v1: assembled record of existing PC artifacts. NOT approved; never booted.
 const cand=json('work/compat-lab/candidate-flash-v1/MANIFEST.json');
 assert(cand.status==='EXPERIMENTAL_CANDIDATE_NOT_APPROVED_QA_BLOCKED'&&cand.flash.length===7&&cand.rollbackStock.length===6,'candidate flash manifest status/count unexpected');
 assert(JSON.stringify(cand.flash.map(x=>x.partition))===JSON.stringify(['vbmeta','vbmeta_system','boot','system','system_ext','mi_ext','product']),'candidate flash partition list changed');
 assert(!cand.flash.some(x=>/dtbo|vendor|odm|modem|xbl|abl|persist|super/.test(x.partition)),'candidate flash set must not touch dtbo/vendor/odm/firmware partitions');
 for(const r of cand.flash.filter(x=>x.bytes<200*1024*1024))assert(sha(get(r.file))===r.sha256,'candidate small image changed: '+r.file);
 for(const r of cand.flash)assert(fs.statSync(get(r.file)).size===r.bytes,'candidate image size changed: '+r.file);
 assert(cand.logicalBudget.newLogicalBytes<=cand.logicalBudget.groupMaxBytes,'candidate logical partitions exceed the super group');
 assert(fs.readFileSync(get('work/compat-lab/candidate-flash-v1/README-THU-NGHIEM.md'),'utf8').includes('flash_all_lock'),'candidate README lost the relock warning');
 gate('CANDIDATE FLASH SET V1 ASSEMBLED (EXPERIMENTAL, NOT APPROVED)','ASSEMBLED_NOT_APPROVED',
  'vbmeta/vbmeta_system (flags 3), boot (kernel v2 + stock ramdisk), system, system_ext, mi_ext, product v3 recorded with SHA256; stock dtbo/vendor_boot/vendor/odm stay; rollback set = stock images; procedure and risks in README-THU-NGHIEM.md. Physically flashable on an unlocked device, never booted, release blockers unchanged; flashing is the owner\'s separate decision');
 // Candidate flash set v2: project CN system layer on the KiProject hardware layer already on the device. NOT approved; never booted.
 const cand2=json('work/compat-lab/candidate-flash-v2/MANIFEST.json');
 assert(cand2.status==='EXPERIMENTAL_CANDIDATE_V2_NOT_APPROVED_NEVER_BOOTED','candidate v2 status unexpected');
 assert(JSON.stringify(cand2.flash.map(x=>x.partition))===JSON.stringify(['system','system_ext','mi_ext','product']),'candidate v2 must flash only the four system-side logical partitions');
 for(const r of cand2.flash)assert(fs.statSync(get(r.file)).size===r.bytes,'candidate v2 image size changed: '+r.file);
 assert(cand2.logicalBudget.totalBytes<=cand2.logicalBudget.groupMaxBytes,'candidate v2 exceeds the dynamic partition group');
 const hyb=f=>fs.readFileSync(get(f),'utf8');
 assert(/COMPATIBLE\s+EXIT=0\s*$/.test(hyb('logs/compat-lab/checkvintf-a17/run-cn-system-ki-vendor-nokernel.txt'))&&!/INCOMPATIBLE/.test(hyb('logs/compat-lab/checkvintf-a17/run-cn-system-ki-vendor-nokernel.txt')),'hybrid checkvintf (no kernel) is not COMPATIBLE');
 assert(hyb('logs/compat-lab/secilc-a17/init-cn-system-ki-vendor.txt').includes('INIT_EQUIVALENT_EXIT=0'),'hybrid init-equivalent policy compile did not exit 0');
 const r2=hyb('work/compat-lab/candidate-flash-v2/README-THU-NGHIEM.md');
 assert(r2.includes('/metadata/apex')&&r2.includes('mi_ext_a.img')&&!/fastboot\.exe flash (boot|dtbo|vendor_boot|vbmeta|vendor|odm|super)\b/.test(r2),'candidate v2 README lost a safety step or flashes a hardware-layer partition');
 gate('CANDIDATE FLASH SET V2 (CN SYSTEM ON KIPROJECT HARDWARE LAYER) ASSEMBLED, NOT APPROVED','ASSEMBLED_NOT_APPROVED',
  'system/system_ext v1, mi_ext v2, product v3b only (localised product v9 recorded as second step); KiProject boot/dtbo/vendor_boot/vbmeta/vendor/odm on the device untouched; checkvintf manifest/matrix COMPATIBLE and init-equivalent secilc exit 0 against the KiProject vendor (static); kernel-config FCM5 nits not boot-enforced; never booted; flashing is the owner\'s separate decision');
 // Vietnamese localisation layer v1: static RROs adding vi strings to CN packages (translations by resource name from the official Xiaomi 17 Global ROM).
 const l10n=json('work/compat-lab/l10n-vi-v1/out/report-build.json');
 assert(l10n.status==='PC_TEST_L10N_OVERLAYS_TEST_KEY_NOT_FOR_RELEASE'&&l10n.totals.overlaysBuilt===95&&l10n.totals.addedEntries===56066,'l10n-vi overlay totals changed');
 assert(l10n.totals.roundTripMismatches===0&&l10n.totals.buildErrors===0,'l10n-vi overlays have round-trip mismatches or build errors');
 const l10nBuilt=l10n.packages.filter(x=>x.overlay);
 for(const need of ['android','com.android.settings','com.android.systemui','com.miui.securitycenter','com.android.thememanager'])assert(l10nBuilt.some(x=>x.package===need&&x.added>1000),'l10n-vi core package missing: '+need);
 const p6=json('work/compat-lab/globalization-v6/out/product.report.json');
 assert(p6.unexpectedDifferenceCount===0&&p6.overlayNotApplied.length===0&&p6.overlay.length===95&&p6.sourceSha256==='6c9274c3359847b2c896cb744c46fd2f9da8dd913996a60a599dbdd72b229a18','product v6 report unexpected');
 for(const o of p6.overlay){const b=l10nBuilt.find(x=>'overlay/'+x.overlay===o.path);assert(b&&b.sha256===o.sha256&&o.selinux==='u:object_r:system_file:s0','product v6 overlay does not match the l10n build: '+o.path);}
 assert(fs.statSync(get('work/compat-lab/globalization-v6/out/product.img')).size===p6.outputBytes,'product v6 image size changed');
 gate('VIETNAMESE RESOURCE OVERLAY LAYER V1 + PRODUCT V6 (PC ONLY)','BUILT_NOT_RUNTIME_TESTED',
  '95 static overlays, 56,066 vi entries (framework 2,538; Settings 13,753; SystemUI 2,750; SecurityCenter 6,981; ThemeManager 1,275), 0 round-trip mismatches; product v6 = product v5 + 95 overlays, 0 differences outside the overlay; CN APKs unmodified; never run on a device; language-list behaviour of CN Settings unknown; 22 CN-only packages untranslated');
 // CN debloat batch 1: only Xiaomi-declared removable data-app packages that are absent from the official Global ROM.
 const p7=json('work/compat-lab/globalization-v7/out/product.report.json'),dref=json('logs/compat-lab/debloat-refs-v1.json');
 assert(p7.sourceSha256==='bd9df28453c0ae70aea46241beff7ae87ac1adb6d25bb03ca220aab26a757e33'&&p7.unexpectedDifferenceCount===0&&p7.removed.length===8&&p7.inodesBefore-p7.inodesAfter===16&&p7.outputSha256==='ddc1fdbffa005004a59ec21839470ef05ab0950fe042d8639ea6fc5bed351556','product v7 report unexpected');
 assert(p7.removed.every(x=>x.path.startsWith('data-app/')&&x.path.split('/').length===2),'product v7 removed something outside data-app');
 const dok=dref.candidates.filter(c=>c.presentInGlobalRom===false);
 assert(dref.candidates.length===10&&dok.length===8&&dok.every(c=>p7.removed.some(x=>x.path===c.dir))&&p7.removed.every(x=>dok.some(c=>c.dir===x.path)),'removed directories must be exactly the scanned candidates that are absent from the Global ROM');
 assert(fs.statSync(get('work/compat-lab/globalization-v7/out/product.img')).size===p7.outputBytes,'product v7 image size changed');
 gate('CN DEBLOAT BATCH 1 + PRODUCT V7 (PC ONLY)','BUILT_NOT_RUNTIME_TESTED',
  '8 CN-service packages removed from product/data-app (all in Xiaomi removable_apk_info.xml, none in the Global ROM, none privileged or shared-UID; SmartHome and MIService kept because the Global ROM ships them); product v7 = v6 minus 16 inodes, 0 other differences; references in MIUI framework jars are package-name lists, not traced in code; never run on a device');
 // Google layer fix (product v8), reference-derived hardware additions (overlays-munch-v2, product v3b) and localised product v9.
 const p8=json('work/compat-lab/globalization-v8/out/product.report.json');
 assert(p8.sourceSha256===p7.outputSha256&&p8.unexpectedDifferenceCount===0&&p8.outputSha256==='35093facbe65b84d845fa5c082abcb9816541a2906be8c6f6703ef7b6310e991','product v8 report unexpected');
 assert(JSON.stringify(p8.removed.map(x=>x.path))===JSON.stringify(['priv-app/PrebuiltGmsCoreVic','etc/permissions/privapp-permissions-gmscore-munch.xml','priv-app/GooglePlayServicesUpdater'])&&p8.overlay.length===1&&p8.overlay[0].path==='priv-app/Phonesky/Phonesky.apk'&&p8.overlay[0].sha256==='4f96fff1150509c76714e2c03e230f9f67d25b3cbd80f0c272f17fe87d550833','product v8 Google layer changes differ from the recorded set');
 gate('PRODUCT V8 GOOGLE LAYER (DUPLICATE PLAY SERVICES REMOVED, REAL PLAY STORE) PC ONLY','BUILT_NOT_RUNTIME_TESTED',
  'CN donor already ships com.google.android.gms inside product/apex/com.google.android.gmssystem (identical to the Global ROM); the NikGapps duplicate from product v4 and the 25 KB Play Store stub are removed, Phonesky from the official Global ROM added; allowlist for com.android.vending identical in CN and Global; cn.google.services feature kept; never run');
 const ov2=json('work/compat-lab/overlays-munch-v2/out/report.json'),l10n2=json('work/compat-lab/l10n-vi-v2/out/report-build.json');
 assert(ov2.overlays.length===2&&ov2.overlays.every(o=>o.valueMismatches.length===0)&&ov2.overlays[0].resources.length===9&&ov2.overlays[1].target==='com.miui.rom','overlays-munch-v2 report unexpected');
 assert(l10n2.totals.overlaysBuilt===95&&l10n2.totals.addedEntries===56066&&l10n2.totals.roundTripMismatches===0&&l10n2.packages.some(x=>x.package==='com.miui.rom'&&x.added===671)&&!l10n2.packages.some(x=>x.package==='android.miui'&&x.overlay),'l10n-vi v2 report unexpected (com.miui.rom target)');
 const p9=json('work/compat-lab/globalization-v9/out/product.report.json'),p3b=json('work/compat-lab/product-v3b/out/product.report.json');
 assert(p9.sourceSha256===p8.outputSha256&&p9.unexpectedDifferenceCount===0&&p9.overlay.length===101&&p9.outputSha256==='81bceec6e41d93c92aee0ed40901b92fb009a7a95832041095044c9e521dfa85'&&p9.removed.length===1&&p9.removed[0].path==='overlay/L10nVi_android_miui.apk','product v9 report unexpected');
 for(const o of p9.overlay.filter(x=>x.path.startsWith('overlay/L10nVi_'))){const b=l10n2.packages.find(x=>'overlay/'+x.overlay===o.path);assert(b&&b.sha256===o.sha256,'product v9 l10n overlay differs from l10n-vi v2: '+o.path);}
 assert(p3b.sourceSha256==='c2ed0cc716f5d77cf02d5aa46fdd56589335479b2e355024fac821332dd2313e'&&p3b.unexpectedDifferenceCount===0&&p3b.overlay.length===6&&p3b.removed.length===0&&p3b.outputSha256==='25e84adb2c3ca774959580baad51523379285adb010d186cc6080d4359b1b9cc','product v3b report unexpected');
 for(const f of ['etc/displayconfig/display_id_4630946736638489729.xml','etc/init/init.miui.opconfig.rc','etc/selinux/mapping/30.0.cil','overlay/MunchDeviceAndroidOverlay2.apk','overlay/MunchDeviceMiuiOverlay2.apk']){const a9=p9.overlay.find(x=>x.path===f),a3=p3b.overlay.find(x=>x.path===f);assert(a9&&a3&&a9.sha256===a3.sha256,'hardware addition differs between product v9 and v3b: '+f);}
 assert(p9.overlay.find(x=>x.path==='etc/selinux/mapping/30.0.cil').sha256==='87cd4032fef3f609a017047e3b435d7ea11c61e38637a15a7f814df494ba71ef','product 30.0 mapping is not the patchset-v4 file');
 assert(fs.readFileSync(get('logs/compat-lab/secilc-a17/init-cn-system-ki-vendor-product-mapping.txt'),'utf8').includes('INIT_EQUIVALENT_EXIT=0'),'policy compile with product mapping did not exit 0');
 for(const [f,r] of [['work/compat-lab/globalization-v9/out/product.img',p9],['work/compat-lab/product-v3b/out/product.img',p3b],['work/compat-lab/globalization-v8/out/product.img',p8]])assert(fs.statSync(get(f)).size===r.outputBytes,'image size changed: '+f);
 assert(cand2.flash.find(x=>x.partition==='product').sha256===p3b.outputSha256&&cand2.alternativeLocalisedProduct[0].sha256===p9.outputSha256,'candidate v2 manifest does not point to product v3b / v9');
 gate('PRODUCT V3B (FIRST BOOT) + PRODUCT V9 (LOCALISED) WITH REFERENCE-DERIVED MUNCH ADDITIONS, PC ONLY','BUILT_NOT_RUNTIME_TESTED',
  'additions found by comparing with the KiProject reference that boots on the device: stock munch displayconfig, opconfig wait/mount removed, product 30.0 mapping (init-equivalent compile exit 0), 10 more stock-munch overlay values, 13 tuning props; v3b = v3 + these; v9 = v8 + these + corrected Vietnamese overlays; KiProject framework hooks are spoofing/convenience only and not copied; never run on a device');
 // Native code of the CN donor must not need ARMv8.3+ pointer-authentication branches (munch = Cortex-A77/A55).
 const elfA=json('logs/compat-lab/elf-armv8-baseline-scan-v1.json'),elfB=json('logs/compat-lab/elf-armv8-baseline-scan-apex-v1.json');
 assert(elfA.aarch64Elf===2447&&elfA.withNonHintPac.length===0&&elfA.errors===0&&elfB.aarch64Elf===528&&elfB.withNonHintPac.length===0&&elfB.errors===0,'ELF baseline scan changed or found non-hint PAC instructions');
 gate('DONOR NATIVE CODE VS ARMV8.2 BASELINE OF MUNCH (PAC BRANCH SCAN)','PASS_STATIC_ONLY',
  '2,447 AArch64 ELF files in donor system/system_ext/product/mi_ext and 528 inside 40 APEX payloads: none contains RETAA/RETAB/BRAA/BLRAA; PAC/BTI appear only as hint instructions. SVE/SME/MTE and other ARMv8.4+ instructions are not decoded');
 // First device trial (owner consent, 2026-11-24): candidate v2 on the KiProject hardware layer. Not a release pass.
 const boot2=json('logs/compat-lab/boot-v2/first-boot-result.json');
 assert(boot2.status==='HYBRID_V2_BOOTED_TO_SETUP_AND_HOME_HARDWARE_UNVERIFIED'&&boot2.onDeviceHashesMatchPc===true&&boot2.observed['sys.boot_completed']==='1'&&boot2.problems.length===2&&boot2.notTested.length>=10,'first boot result record changed');
 gate('HARDWARE BOOT TEST','PARTIAL_HYBRID_BOOT_ONLY',
  'Candidate v2 (project system/system_ext/mi_ext/product v3b on KiProject boot/dtbo/vendor_boot/vbmeta/vendor/odm) reached setup and boot_completed=1 with SELinux enforcing on the owner\'s munch; Wi-Fi connected, 51 sensors, 4 camera devices enumerated. com.qualcomm.location crash loop and traced restart loop; calls, camera capture, audio, NFC, IR, GPS, stability, product v9 and the project\'s own kernel/vendor path NOT tested');

 const releaseGateNames=[
  'OFFICIAL LIBVINTF / CHECKVINTF',
  'SELINUX OFFICIAL SOURCE AND CTS NEVERALLOW COMPLIANCE',
  'APEX APK PLATFORM TRUST AND ANDROID17 LINKER',
  'COMPLETE APEX AND DEVICE MATRIX RUNTIME MATCH',
  'DONOR SCHEDULERSERVICE RUNTIME/ABI',
  'ANDROID17 NETBPFLOAD KERNEL MINIMUM (STOCK 4.19.157)',
  'FULL VIETNAMESE + INTERNATIONAL APPS + CN DEBLOAT',
  'HARDWARE BOOT TEST'
 ];
 const releaseBlockers=gates.filter(x=>releaseGateNames.includes(x.name)&&!['PASS','PASS_VERIFIED'].includes(x.status));
 assert(releaseBlockers.length>0,'No critical release blockers despite no device integration');
 const status=releaseBlockers.length>0||gates.some(x=>x.status==='FAIL')?'BLOCKED':'REVIEW_REQUIRED';
 const output={date:'2026-11-20',target:'munch / Android17 HyperOS4 research port',
   status,criticalGates:gates,releaseBlockers:releaseBlockers.map(x=>x.name),explicitlyNotFlashable:true,
   nextActions:[
     'Resolve real checkvintf INCOMPATIBLE result (sepolicy 30.0 + 16 vendor hal blocks in device FCM) as a reviewed patchset; stage /apex fragments and SKU properties; verify on-device runtime kernel against extracted stock IKCONFIG',
     'Validate Android17 framework with authentic munch FCM5 matrix and device HAL/kernel config, without falsifying target-level',
     'Run authentic AOSP source-policy neverallow checks and CTS; distinguish stock control from cross-version prebuilt secilc strict diagnostics and retain enforcing',
     'Reconcile Android17 framework manifest VNDK30 and legacy HAL declarations; verify APEX manager platform trust, activation and ELF namespaces',
     'Only then build and static-verify sandbox images. Physical flashing requires separate explicit approval and recovery plan.']};
 const file=get('logs/compat-lab/qa-gates.json');
 fs.writeFileSync(file,JSON.stringify(output,null,2)+'\n');
 const md=[
  '# HyperOS4 munch - repeatable offline quality gates',
  '',
  'Overall: **'+status+'**. Not a bootable or flashable ROM.',
  '',
  '| Gate | Result | Evidence |','|---|---|---|',
  ...gates.map(g=>'| '+g.name+' | '+g.status+' | '+g.evidence.replaceAll('|','/')+' |'),
  '',
  '## Next actions',
  ...output.nextActions.map((x,i)=>String(i+1)+'. '+x),
  '',
  'Re-run: node tools/compat-lab/qa-gates.js',
  '',
  'No phone connection or installer operation is needed for this audit.'
 ];
 fs.writeFileSync(get('logs/compat-lab/qa-gates.md'),md.join('\n')+'\n');
 console.log(status,'gates='+gates.length,'stageV1='+staged.n,'stageV2='+stagedV2.n,'patchV1='+six.n,'patchV2='+seven.n);
}catch(e){console.error(e.message);process.exit(1)}
