#!/usr/bin/env node
'use strict';
// Read-only Android boot v3/v4 header + Linux kernel version inspector.
const fs=require('fs'),crypto=require('crypto'),path=require('path');
const image=process.argv[2],dest=process.argv[3];
if(!image || !dest){console.error('Usage: node audit-boot-kernel.js boot.img report.json');process.exit(2);}
const fd=fs.openSync(image,'r');
try {
  const size=fs.fstatSync(fd).size, h=Buffer.alloc(4096);
  if(fs.readSync(fd,h,0,4096,0)!==4096 || h.toString('ascii',0,8)!=='ANDROID!') throw Error('Not Android boot image');
  const kernelBytes=h.readUInt32LE(8), ramdiskBytes=h.readUInt32LE(12), encodedOS=h.readUInt32LE(16);
  const headerBytes=h.readUInt32LE(20), bootHeaderVersion=h.readUInt32LE(40);
  if(bootHeaderVersion!==3 && bootHeaderVersion!==4)throw Error('Only boot v3/v4 supported');
  if(headerBytes<1580 || headerBytes>4096 || kernelBytes<1024 || kernelBytes>128*1048576) throw Error('Unreasonable header sizes');
  const offset=4096;if(offset+kernelBytes>size)throw Error('Truncated kernel');
  const kernel=Buffer.alloc(kernelBytes);
  let done=0;while(done<kernelBytes){const n=fs.readSync(fd,kernel,done,kernelBytes-done,offset+done);if(!n)throw Error('Unexpected EOF');done+=n;}
  if(kernel.toString('ascii',56,60)!=='ARMd')throw Error('Expected uncompressed ARM64 Image marker not found');
  const i=kernel.indexOf('Linux version ');const full=i<0?null:kernel.toString('latin1',i,Math.min(i+512,kernel.length)).split('\0')[0].split('\n')[0];
  const release=full?.match(/^Linux version (\S+)/)?.[1]||null;
  const out={source: path.resolve(image),bootHeaderVersion,headerBytes,kernelBytes,ramdiskBytes,kernelArchitecture:'arm64',linuxRelease:release,linuxBuildString:full,sha256:crypto.createHash('sha256').update(kernel).digest('hex'),note:'Static boot image inspection only; exact runtime kernel configuration not extracted; no kernel testing or flash.'};
  fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,JSON.stringify(out,null,2)+'\n','utf8');
  console.log(JSON.stringify(out,null,2));
}catch(e){console.error(e.message);process.exitCode=1;}finally{fs.closeSync(fd);}
