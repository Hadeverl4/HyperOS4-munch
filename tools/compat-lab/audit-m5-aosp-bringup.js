#!/usr/bin/env node
'use strict';
/**
 * M5 release-gated, source-only bringup contract.
 * Uses exact AOSP Android 17 r1 source commits; verifies target K40S fstab,
 * Android17 EROFS source link targets, JEITA safety properties, and .ko ABI.
 * NEVER flashes, modifies ROM, disables AVB/SELinux or executes e2fsck.
 */
const fs=require('fs'),path=require('path'),crypto=require('crypto'),cp=require('child_process');
const root=path.resolve(__dirname,'../..');
const get=p=>path.join(root,p);
const j=p=>JSON.parse(fs.readFileSync(get(p),'utf8'));
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(get(p))).digest('hex');
const text=p=>fs.readFileSync(get(p),'utf8');
const expect=(condition,msg)=>{if(!condition)throw Error('M5 source/safety audit: '+msg)};
const report='logs/compat-lab/m5-firststage-source-and-hardware-safety-v1.json';
const markdown='logs/compat-lab/m5-firststage-source-and-hardware-safety-v1.md';
expect(!fs.existsSync(get(report))&&!fs.existsSync(get(markdown)),'Refuse previous audit overwrite');
const coresrc='research/aosp-a17-system-core-r1';
const fssrc='research/aosp-a17-fs_mgr-r1';
const commits=[
 {path:coresrc,tag:'f1f2be8ce0571547f72f2565a7c90001fa189ad0',commit:'545d2487e38192a2ce25040897ced877cf6b4f53'},
 {path:fssrc,tag:'fb6b312d6ad542b146e6c52a2a5c7a5ab7677908',commit:'157112fcbaa00b6e84c63146cfde249c56cd652c'},
];
const git=(dir,arg)=>cp.execFileSync('git',['-C',get(dir),...arg],{encoding:'utf8'}).trim();
for(const g of commits){
 expect(git(g.path,['rev-parse','refs/tags/android-17.0.0_r1'])===g.tag,'Annotated tag changed '+g.path);
 expect(git(g.path,['rev-parse','HEAD'])===g.commit,'Pinned HEAD changed '+g.path);
 expect(git(g.path,['status','--porcelain'])==='','Source tree dirty '+g.path);
}
const bootSource=coresrc+'/init/first_stage_init.cpp';
const mountSource=coresrc+'/init/first_stage_mount.cpp';
const fsSource=fssrc+'/fs_mgr.cpp';
const boot=text(bootSource),mount=text(mountSource),fsmgr=text(fsSource);
expect(sha(fsSource)==='8d90479395d43fac3023ad049123b98cdabb6e490254015506e9825d0bc92420',
 'AOSP 17 original fs_mgr.cpp digest unexpected');
function slice(src,begin,end){
 const a=src.indexOf(begin),b=src.indexOf(end,a+begin.length);
 expect(a>=0&&b>a,'Missing source function boundaries '+begin);
 return src.slice(a,b);
}
function line(src,needle){
 const i=src.indexOf(needle);expect(i>=0,'Missing expected AOSP source '+needle);
 return src.slice(0,i).split('\n').length;
}
const switchRoot=slice(mount,'bool FirstStageMount::TrySwitchSystemAsRoot()','static bool MaybeDeriveMicrodroidVendorDiceNode');
const mountPass=slice(mount,'bool FirstStageMount::MountPartitions()','FirstStageMount::FirstStageMount(');
const mountPartition=slice(mount,'bool FirstStageMount::MountPartition(','void FirstStageMount::PreloadAvbKeys()');
const checked=slice(fsmgr,'static void check_fs(','static int prepare_fs_for_mount(');
const prepared=slice(fsmgr,'static int prepare_fs_for_mount(','bool fs_mgr_set_blk_ro');
const domount=slice(fsmgr,'int fs_mgr_do_mount_one(','int fs_mgr_do_mount(');
expect(switchRoot.includes('PreloadAvbKeys()') &&
 switchRoot.indexOf('MountPartition(system_partition') < switchRoot.indexOf('SwitchRoot("/system")'),
 'System partition not mounted before root switch');
expect(mountPass.indexOf('TrySwitchSystemAsRoot()') >= 0
  && mountPass.indexOf('TrySwitchSystemAsRoot()') < mountPass.indexOf('for (auto current = fstab_.begin()'),
 'Other first-stage partitions are mounted before the /system root switch');
expect(mountPass.includes('MountPartition(current') && mountPartition.includes('fs_mgr_do_mount_one('),
 'Target partitions do not use fs_mgr_do_mount_one');
expect(prepared.includes('entry.fs_mgr_flags.check') && prepared.includes('check_fs(')
  && domount.indexOf('prepare_fs_for_mount(') < domount.indexOf('__mount('),
 'First-stage fsck condition/ordering changed');
expect(fsmgr.includes('#define E2FSCK_BIN')&&fsmgr.includes('"/system/bin/e2fsck"')
  && checked.includes('access(E2FSCK_BIN, X_OK)')
  && checked.includes('Not running ')
  && domount.includes('return ret;'),'No e2fsck access+skip branch');
expect(boot.indexOf('fsm->DoFirstStageMount()') < boot.indexOf('const char* args[] = {path, "selinux_setup"'),
 'selinux setup unexpectedly before DoFirstStageMount');
const fstabPath='logs/vintf/unpacked/munch-vendor/etc/fstab.qcom';
const fstab=text(fstabPath);
const m4=j('logs/compat-lab/m4-firststage-fsck-provenance-v1.json');
expect(sha(fstabPath)===m4.vendorBootFstabSha256 && m4.vendorBootAndPartitionFstabsIdentical===true,
 'Original stock first-stage fstab provenance changed');
const rows=fstab.split(/\r?\n/).map(x=>x.trim()).filter(x=>x&&!x.startsWith('#')).map(x=>x.split(/\s+/)).filter(x=>x.length>=5);
const sys=rows.filter(x=>x[1]==='/system'&&x[4].split(',').includes('first_stage_mount'));
const meta=rows.filter(x=>x[1]==='/metadata'&&x[4].split(',').includes('first_stage_mount'));
expect(sys.length===2&&sys.some(x=>x[2]==='erofs')&&
 meta.length===1&&meta[0][2]==='ext4'&&meta[0][4].split(',').includes('check'),
 'Original munch first-stage system/metadata flags changed');
const apex=j('logs/compat-lab/m5-system-elf-symlink-v1.json');
expect(apex.status==='M5_A17_SYSTEM_SOURCE_INLINE_APEX_RUNTIME_LINKS_CONFIRMED'
 && apex.allThreeCriticalLinksTargetRuntimeApex===true
 && apex.inlineSymlinkRecords.length===3
 && apex.donorA17E2fsckDirectNeededLibraries===9
 && apex.actualFirstStageRuntimeApexAvailabilityProven===false
 && apex.notFlashable===true,'Original Android17 EROFS APEX symlink facts invalid');
const m4Fs=m4.donorAndroid17SystemE2fsckELF;
expect(m4Fs.neededCount===9&&m4.stockBootE2fsckELF.neededCount===0,'Original vendor fsck ABI changed');
const dtbo=j('logs/compat-lab/kernel/dtbo-stock-vs-built.json');
expect(dtbo.closestStockEntry===16&&dtbo.propNamesOnlyInStock.length===24,'Original DTBO source matching changed');
const criticalProps=dtbo.propNamesOnlyInStock.filter(x=>/qcom,(cold-step-chg|jeita-fcc|jeita-fv|step-chg)-ranges|ti,bq2597x/.test(x));
expect(criticalProps.length===15 &&
 criticalProps.filter(x=>x.startsWith('ti,bq2597x')).length===3,
 'Original K40S charging safety constraints changed');
const kmod=j('logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json');
expect(kmod.moduleCount===44 && kmod.allModulesVermagicTrialCompatible===false,
 'Stock K40S kernel module ABI risk changed');
const audio=j('logs/compat-lab/kernel/audio-early-init-kernel-v2-v1.json');
expect(audio.originalAudioModuleCount===26 && audio.stockModuleAbiStillIncompatible===true
 && audio.kernelBootedOnMunch===false,'Audio early-init candidate source status changed');
const avb=j('logs/compat-lab/m3-independent-cpio-publickeys-avb-v1.json');
expect(avb.stockOemAvbDigestValidated===true&&avb.m3LabMatchesStockOemAvb===false
 && avb.flashable===false,'M3 lab AVB trust unexpectedly cleared');
const qa=j('logs/compat-lab/qa-gates.json');
expect(qa.status==='BLOCKED'&&qa.criticalGates.length===81&&qa.releaseBlockers.length===8,
 'Project pre-M5 QA baseline changed');
const result={
 status:'M5_FIRST_STAGE_SOURCE_TRACED_BOOT_GO_NO_GO_BLOCKED',
 sourceTag:'android-17.0.0_r1',
 verifiedAospGitSources:commits.map(c=>({...c})),
 sourceSha256:[
  {path:bootSource,sha256:sha(bootSource)},
  {path:mountSource,sha256:sha(mountSource)},
  {path:fsSource,sha256:sha(fsSource)}
 ],
 aospCallChain:[
  {action:'Boot first stage initializes devices then calls DoFirstStageMount before selinux_setup',source:bootSource,callLine:line(boot,'fsm->DoFirstStageMount()')},
  {action:'TrySwitchSystemAsRoot mounts /system and switches root before remaining first-stage entries',source:mountSource,callLine:line(mount,'if (!TrySwitchSystemAsRoot()) return false;')},
  {action:'FirstStageMount::MountPartition invokes fs_mgr_do_mount_one',source:mountSource,callLine:line(mount,'bool mounted = (fs_mgr_do_mount_one(*begin) == 0);')},
  {action:'fs_mgr_do_mount_one calls prepare_fs_for_mount before __mount',source:fsSource,callLine:line(fsmgr,'int fs_mgr_do_mount_one(const FstabEntry& entry')},
  {action:'ext4 check flag runs check_fs and attempts /system/bin/e2fsck',source:fsSource,callLine:line(fsmgr,'if (check_if_preventative_fsck_needed(entry) || entry.fs_mgr_flags.check ||')},
  {action:'check_fs logs skip if e2fsck executable is inaccessible; otherwise attempts exec',source:fsSource,callLine:line(fsmgr,'if (access(E2FSCK_BIN, X_OK))')}
 ],
 targetFstabSha256:sha(fstabPath),
 targetSystemErOFSFirstStageFstabEntries:sys.length,
 targetMetadataExt4FirstStageCheck:true,
 systemMountBeforeOtherFirstStageByAospSource:true,
 firstStageA17E2fsckLocation:'/system/bin/e2fsck',
 a17E2fsckRequiredDirectLibs:9,
 originalSystemLinkerAndBionicLibsOnRuntimeApex:apex.inlineSymlinkRecords,
 runtimeApexAvailableBeforeMetadataProven:false,
 missingFirstStageE2fsckNotAutomaticallyFatalInAospSource:true,
 firstStageE2fsckReliablyRunsBeforeMetadataProven:false,
 stockE2fsckStandaloneOnBootRamdisk:true,
 oldE2fsckCopiedIntoM3:false,
 safety:{
  targetDtboStockOnlyPropertyCount:dtbo.propNamesOnlyInStock.length,
  chargerJeitaBqStockOnlyPropertyCount:criticalProps.length,
  chargerJeitaBqStockOnlyProperties:criticalProps,
  stockVendorKoCount:kmod.moduleCount,
  stockVendorModulesCompatibleWithTrialKernel:false,
  audioEarlyInitSourceCandidates:audio.originalAudioModuleCount,
  audioEarlyInitRuntimeVerified:false,
  originalOemAvbTrustForResearchBoot:false,
  chargeAndThermalSafeForDeviceBoot:false
 },
 releaseDecision:'NO_GO_HARDWARE_BOOT_WITH_PRESENT_TRIAL_IMAGES',
 remainingReleaseBlockers:qa.releaseBlockers.length,
 noE2fsckExecuted:true,noRomsPatchedByAudit:true,noPhoneAction:true,
 notFlashable:true,
 limitations:[
  'Exact published AOSP source tagged Android17.0.0_r1 is not proof Xiaomi has no vendor modifications to first-stage init/fs_mgr',
  'Mounting /system before /metadata does not prove runtime APEX is mounted. Original ELF linker/libc paths require /apex/com.android.runtime, which is unverified this early.',
  'fstab check/force behavior and lack of executable can change filesystem health handling; no real metadata filesystem or recovery action tested',
  '15 battery/charging/JEITA property names missing from trial DTBO and 44 original vendor KO incompatible with trial kernel constitute hard safety NO-GO for real device',
  'Valid signed OEM AVB boot chain and source-policy CTS/SELinux runtime are still missing'
 ]
};
fs.writeFileSync(get(report),JSON.stringify(result,null,2)+'\n');
const lines=[
 '# M5 — Verified AOSP Android17 first-stage source-to-K40S bringup gate',
 '',
 '**MAJOR SOURCE MILESTONE: fs_mgr + init trace completed. Hardware flash/boot: NO GO.**',
 '',
 '- Exact AOSP Android17.0.0_r1 fs_mgr commit: '+commits[1].commit,
 '- Exact AOSP Android17.0.0_r1 system/core commit: '+commits[0].commit,
 '- True stock K40S fstab: system first_stage_mount (2 erofs/ext4 alternatives); metadata ext4 check + first_stage_mount',
 '- AOSP source mounts /system then SwitchRoot(/system) before processing /metadata; ext4 check accesses /system/bin/e2fsck and contains a skip branch if binary not accessible',
 '- But original A17 ELF libc/libdl/linker64 all point into /apex/com.android.runtime; APEX early availability NOT verified. E2fsck has 9 needed libraries.',
 '- Trial DTBO lacks '+criticalProps.length+' target charger/JEITA/BQ2597x property names, and original '+kmod.moduleCount+' KO are ABI-incompatible with Linux4.19.325. Device boot remains unsafe.',
 '',
 '| Gate | Status |',
 '|---|---|',
 '|AOSP first-stage source mount ordering|PASS_SOURCE_ONLY|',
 '|metadata ext4 check execution/linker path|RUNTIME_UNVERIFIED|',
 '|K40S battery charger JEITA/DTBO safety|NO_GO_HARDWARE|',
 '|44 stock vendor .ko versus trial kernel|ABI_INCOMPATIBLE|',
 '|OEM AVB signature chain for lab boot|NOT_TRUSTED|',
 '',
 '## AOSP source locations and key lines',
 ...result.aospCallChain.map(x=>'- '+x.source+':'+x.callLine+' — '+x.action),
 '',
 'No flash, boot, erase, formatting, e2fsck execution, SELinux/AVB bypass or phone action has been performed.'
];
fs.writeFileSync(get(markdown),lines.join('\n')+'\n');
process.stdout.write(JSON.stringify({status:result.status,codePaths:result.aospCallChain.length,
 chargerPropertiesMissing:criticalProps.length,stockKOs:kmod.moduleCount,deviceGo:false},null,2)+'\n');
