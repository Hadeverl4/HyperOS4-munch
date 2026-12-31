#!/usr/bin/env node
'use strict';
// PC-only Android boot v3 payload packaging experiment.
// Explicitly NOT a flashable ROM: no AVB footer, no vbmeta, no rollback handling.
// Original stock boot/vendor_boot/dtbo/vbmeta remain immutable; no device access.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../..'),at=s=>path.join(root,s);
const stockDir='work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images';
const paths={
 stock:at(stockDir+'/boot.img'),kernel:at('work/compat-lab/kernel-build-v2/Image'),
 info:at('work/compat-lab/kernel-build-v2/build-info.txt'),
 vendorBoot:at(stockDir+'/vendor_boot.img'),dtbo:at(stockDir+'/dtbo.img'),
 vbmeta:at(stockDir+'/vbmeta.img'),vbmetaSystem:at(stockDir+'/vbmeta_system.img')
};
const outDir=at('work/compat-lab/bootlab-v1/out');
const out=path.join(outDir,'boot-kernel-v2-PC-LAB-NOT-FLASH.img');
const report=path.join(outDir,'boot-v2-structural-report.json');
const md=at('logs/compat-lab/bootlab-v2-report.md');
function check(x,m){if(!x)throw Error(m);}
function sha(b){return crypto.createHash('sha256').update(b).digest('hex');}
function shaFile(f){
 const fd=fs.openSync(f,'r'),h=crypto.createHash('sha256'),buf=Buffer.alloc(4194304);
 try{for(let pos=0;;){let n=fs.readSync(fd,buf,0,buf.length,pos);if(!n)break;h.update(buf.subarray(0,n));pos+=n;}}
 finally{fs.closeSync(fd);}return h.digest('hex');
}
function align(x){return Math.ceil(x/4096)*4096;}
for(const f of Object.values(paths))check(fs.existsSync(f)&&fs.statSync(f).isFile(),'Input missing '+f);
check(!fs.existsSync(out)&&!fs.existsSync(report)&&!fs.existsSync(md),'Output exists, refusing overwrite');
const build=fs.readFileSync(paths.info,'utf8');
const kernel=fs.readFileSync(paths.kernel);
check(kernel.length===53534736&&sha(kernel)==='3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5','Kernel v2 SHA/size unexpected');
check(build.includes('image_sha256='+sha(kernel))&&build.includes('PC_TRIAL_BUILD_V2_NOT_FOR_FLASHING'),'Unexpected kernel build-info');
check(kernel.toString('ascii',56,60)==='ARMd','Kernel v2 ARM64 marker missing');
const origFd=fs.openSync(paths.stock,'r');
let header,ramdisk,stockKernelSha,kOld,rLen,osVer;
try{
 const origSize=fs.fstatSync(origFd).size;
 check(origSize===134217728,'Unexpected stock boot partition size');
 header=Buffer.alloc(4096);
 check(fs.readSync(origFd,header,0,4096,0)===4096,'Stock boot header read truncated');
 check(header.toString('ascii',0,8)==='ANDROID!','Stock boot magic missing');
 kOld=header.readUInt32LE(8);rLen=header.readUInt32LE(12);
 osVer=header.readUInt32LE(16);
 check(header.readUInt32LE(20)===1580&&header.readUInt32LE(40)===3,'Expected stock boot v3 and 1580-byte header');
 check(kOld===50628624&&rLen===18670984,'Unexpected stock kernel/ramdisk size');
 const oldKernel=Buffer.alloc(kOld);
 check(fs.readSync(origFd,oldKernel,0,kOld,4096)===kOld,'Original kernel not read completely');
 stockKernelSha=sha(oldKernel);
 check(stockKernelSha==='0bf255315335d8897fe92681929df4f76c97fd50f0dd501a6cda9b863d43f2c9','Unexpected stock boot kernel SHA');
 const oldRamdiskOffset=4096+align(kOld);
 check(oldRamdiskOffset+align(rLen)===69308416,'Stock boot AVB payload descriptor mismatch');
 ramdisk=Buffer.alloc(rLen);
 check(fs.readSync(origFd,ramdisk,0,rLen,oldRamdiskOffset)===rLen,'Original ramdisk truncated');
}finally{fs.closeSync(origFd);}
const ramSha=sha(ramdisk),origHeaderHash=sha(header);
const unmodifiedMetadata=Object.fromEntries(['vendorBoot','dtbo','vbmeta','vbmetaSystem'].map(k=>[k,{
 file:path.relative(root,paths[k]).replace(/\\/g,'/'),sha256:shaFile(paths[k]),bytes:fs.statSync(paths[k]).size
}]));
const newHeader=Buffer.from(header);
newHeader.writeUInt32LE(kernel.length,8);
check(newHeader.subarray(0,8).equals(header.subarray(0,8)),'Boot magic drift');
const headerDifferences=[];
for(let i=0;i<header.length;i++)if(newHeader[i]!==header[i])headerDifferences.push(i);
check(headerDifferences.length>=1&&headerDifferences.every(x=>x>=8&&x<=11),'Unexpected boot header edits');
const total=4096+align(kernel.length)+align(ramdisk.length);
check(total<134217728&&total>=69000000,'Unexpected proposed boot payload size');
const paddedK=Buffer.alloc(align(kernel.length));kernel.copy(paddedK);
const paddedR=Buffer.alloc(align(ramdisk.length));ramdisk.copy(paddedR);
fs.mkdirSync(outDir,{recursive:true});
const outFd=fs.openSync(out,'wx');
try{
 fs.writeSync(outFd,newHeader);fs.writeSync(outFd,paddedK);fs.writeSync(outFd,paddedR);
}finally{fs.closeSync(outFd);}
check(fs.statSync(out).size===total,'Built output size mismatch');
const verifyFd=fs.openSync(out,'r');let rereadHeader,rereadKernel,rereadRam;
try{
 rereadHeader=Buffer.alloc(4096);fs.readSync(verifyFd,rereadHeader,0,4096,0);
 rereadKernel=Buffer.alloc(kernel.length);fs.readSync(verifyFd,rereadKernel,0,kernel.length,4096);
 rereadRam=Buffer.alloc(rLen);fs.readSync(verifyFd,rereadRam,0,rLen,4096+align(kernel.length));
}finally{fs.closeSync(verifyFd);}
check(sha(rereadKernel)===sha(kernel)&&sha(rereadRam)===ramSha,'Boot lab extraction roundtrip mismatch');
check(rereadHeader.equals(newHeader),'Boot header changed unexpectedly');
check(!fs.readFileSync(out).subarray(-64).includes(Buffer.from('AVBf')),'Unexpected AVB footer');
const finalHashes={image:shaFile(out),vendorBoot:shaFile(paths.vendorBoot),dtbo:shaFile(paths.dtbo),
 vbmeta:shaFile(paths.vbmeta),vbmetaSystem:shaFile(paths.vbmetaSystem)};
for(const k of ['vendorBoot','dtbo','vbmeta','vbmetaSystem'])check(finalHashes[k]===unmodifiedMetadata[k].sha256,'Protected original changed '+k);
const result={
 status:'NON_FLASHABLE_ANDROID_BOOT_V3_KERNEL_SWAP_PC_LAB',
 originalBootFile:path.relative(root,paths.stock).replace(/\\/g,'/'),
 originalBootSize:fs.statSync(paths.stock).size,
 originalBootSha256:shaFile(paths.stock),
 originalKernelSha256:stockKernelSha,
 originalKernelBytes:kOld,originalRamdiskBytes:rLen,originalRamdiskSha256:ramSha,
 originalHeaderSha256:origHeaderHash,originalHeaderVersion:3,originalOsVersionRaw:osVer,
 originalAVBVerifiedPayloadBytes:69308416,
 trialKernelSource:path.relative(root,paths.kernel).replace(/\\/g,'/'),
 trialKernelSha256:sha(kernel),trialKernelBytes:kernel.length,
 trialImageName:path.relative(root,out).replace(/\\/g,'/'),
 trialImageBytes:total,trialImageSha256:finalHashes.image,
 copiedRamdiskSha256:sha(rereadRam),headerBytesModified:headerDifferences,
 originalBootHeaderAndRamdiskPreservedExceptKernelSize:true,
 sourcePartitionsUnchanged:true,phoneModified:false,bootHeaderVersion:3,
 stockAVBSignaturesPreserved:false,hasAVBFooter:false,signed:false,
 kernelRuntimeTested:false,android17InitCompatibilityTested:false,
 vendorModuleCompatibilityTested:false,verifiedBootTrust:false,flashable:false,
 companionStockPartitions:unmodifiedMetadata,
 blockers:[
 'Android17 init boot and early modules compatibility not verified; preserves Android14 stock boot ramdisk',
 'Boot payload has NO OEM AVB signature and is NOT trusted by original vbmeta; no keys or disabling verification provided',
 'Kernel v2 audio driver / stock vendor 4.19.157 module ABI mismatch',
 'No battery charging or DTBO compatibility verified; do not boot or flash',
 'This is an offline header and ramdisk preservation lab only'
 ]};
fs.writeFileSync(report,JSON.stringify(result,null,2)+'\n','utf8');
const lines=[
 '# PC-only Android boot v3 structural lab: kernel v2',
 '',
 '**NOT FLASHABLE. This is not a working boot image and contains no AVB signature/footer.**',
 '',
 '- Original boot source SHA256: '+result.originalBootSha256,
 '- Original 4.19.157 kernel SHA256: '+stockKernelSha,
 '- Trial 4.19.325 kernel SHA256: '+result.trialKernelSha256,
 '- Original ramdisk SHA256: '+ramSha+' (preserved exactly after repacking)',
 '- Output research-only image SHA256: '+finalHashes.image,
 '- Output bytes: '+total+'; boot header version 3; only kernel_size header field differs.',
 '- Stock original AVB boot descriptor verified length: 69308416; trial kernel makes this length different, so original vbmeta cannot authenticate it.',
 '- vendor_boot, dtbo, vbmeta and vbmeta_system unchanged (individual source hashes in JSON).',
 '',
 '## Why no flash',
 ...result.blockers.map(x=>'- '+x),
 '',
 'Next: independent parser/AVB failure check, early-init driver analysis, charging DTBO and rollback-safe design before any hardware approval.'
];
fs.writeFileSync(md,lines.join('\n')+'\n','utf8');
console.log(JSON.stringify({status:result.status,originalRamdiskSha256:ramSha,
 outputBytes:total,outputSha256:finalHashes.image,modifiedHeaderByteOffsets:headerDifferences,
 next:'Independent validation; no phone operation or AVB bypass.'},null,2));
