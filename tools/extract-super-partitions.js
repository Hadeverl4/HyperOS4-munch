#!/usr/bin/env node
'use strict';
// Read-only extraction of selected Android liblp logical partitions from a sparse super image.
// This is NOT a flashing or image-repacking tool. It verifies liblp checksums and bounds.
// Usage: node extract-super-partitions.js path/to/super.img output/directory vendor_a odm_a
const fs=require('fs'), path=require('path'), crypto=require('crypto');
const [, , source,outDir,...wanted]=process.argv;
if(!source || !outDir || !wanted.length) throw Error('Usage: node extract-super-partitions.js super.img output_dir vendor_a odm_a');
if(wanted.some(n=>!/^([a-z][a-z0-9_]*)$/.test(n)))throw Error('Invalid partition name');
const input=fs.openSync(source,'r');
const fileSize=fs.fstatSync(input).size, MiB=1048576;
const u16=(b,o)=>b.readUInt16LE(o),u32=(b,o)=>b.readUInt32LE(o),u64=(b,o)=>Number(b.readBigUInt64LE(o));
const trim=b=>b.toString('utf8').split('\0')[0];
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
function readRaw(pos,n){if(n<0||pos<0||pos+n>fileSize)throw Error('Invalid input offset');const b=Buffer.alloc(n); let off=0;while(off<n){let k=fs.readSync(input,b,off,n-off,pos+off);if(k<=0)throw Error('Unexpected input EOF');off+=k;}return b;}
let sparse,logicalLength,chunks=[];
function parseSparse(){
 const h=readRaw(0,28);sparse=u32(h,0)===0xed26ff3a;
 if(!sparse){logicalLength=fileSize;chunks.push({start:0,end:fileSize,type:0xcac1,position:0});return;}
 if(u16(h,4)!==1)throw Error('Unsupported sparse version');
 const fh=u16(h,8),ch=u16(h,10),bs=u32(h,12),totalBlocks=u32(h,16),count=u32(h,20);
 if(fh<28||ch<12||bs<512)throw Error('Invalid sparse header');
 logicalLength=bs*totalBlocks;let pos=fh,logical=0;
 for(let i=0;i<count;i++){
  const b=readRaw(pos,ch),type=u16(b,0),blocks=u32(b,4),total=u32(b,8),length=bs*blocks,extra=total-ch;
  if(extra<0)throw Error('Invalid chunk size');
  if(type===0xcac1 && extra!==length)throw Error('Bad RAW size');
  if(type===0xcac2 && extra!==4)throw Error('Bad FILL size');
  if(type===0xcac3 && extra!==0)throw Error('Bad DONT_CARE size');
  if(type===0xcac4 && extra!==4)throw Error('Bad checksum chunk');
  if(![0xcac1,0xcac2,0xcac3,0xcac4].includes(type))throw Error('Unknown chunk type');
  if(type!==0xcac4){ chunks.push({start:logical,end:logical+length,type,position:pos+ch,fill:type===0xcac2?readRaw(pos+ch,4):null});logical+=length; }
  pos+=total;
 }
 if(pos!==fileSize || logical!==logicalLength)throw Error('Sparse map incomplete');
}
function readLogical(pos,n){
 const out=Buffer.alloc(n),stop=pos+n; if(pos<0||stop>logicalLength)throw Error('Out of super bounds');
 let done=0;
 for(const c of chunks){if(c.start>=stop||c.end<=pos)continue;const a=Math.max(c.start,pos),b=Math.min(c.end,stop),size=b-a,offset=a-pos;
  if(c.type===0xcac1)readRawInto(out,offset,c.position+a-c.start,size);
  if(c.type===0xcac2){for(let k=0;k<size;k++)out[offset+k]=c.fill[(a-c.start+k)%4];}
  done+=size;
 }
 if(done!==n)throw Error('Sparse gap');return out;
}
function readRawInto(b,dst,off,len){let done=0;while(done<len){const k=fs.readSync(input,b,dst+done,len-done,off+done);if(k<=0)throw Error('Missing RAW bytes');done+=k;}}
function validateHash(h,off){
 const copy=Buffer.from(h),expected=copy.subarray(off,off+32).toString('hex');
 copy.fill(0,off,off+32);if(sha(copy)!==expected)throw Error('liblp SHA256 invalid');
}
function parseLP(){
 let g=readLogical(4096,4096);
 if(u32(g,0)!==0x616c4467)g=readLogical(8192,4096);
 if(u32(g,0)!==0x616c4467)throw Error('liblp geometry not found');
 const gl=u32(g,4);if(gl<52||gl>4096)throw Error('Geometry length invalid');validateHash(g.subarray(0,gl),8);
 const max=u32(g,40),slots=u32(g,44);
 if(max>1048576||slots<1||slots>8)throw Error('Geometry dimensions invalid');
 let loc=-1,b=null;
 for(let k=0;k<slots;k++){const p=12288+k*max;const probe=readLogical(p,256);if(u32(probe,0)===0x414c5030){loc=p;b=probe;break;}}
 if(loc===-1)throw Error('liblp metadata header unavailable');
 const hs=u32(b,8),ts=u32(b,44);
 if(u16(b,4)!==10||hs<128||hs>256||ts>max-hs)throw Error('Unsupported metadata version');
 const header=readLogical(loc,hs),table=readLogical(loc+hs,ts);
 validateHash(header,12);if(sha(table)!==header.subarray(48,80).toString('hex'))throw Error('liblp tables checksum invalid');
 function rows(off){const a=u32(header,off),n=u32(header,off+4),sz=u32(header,off+8);
  if(n>10000 || a+n*sz>table.length)throw Error('Table descriptor out of bounds');
  return Array.from({length:n},(_,k)=>table.subarray(a+k*sz,a+(k+1)*sz));
 }
 const p=rows(80),e=rows(92),dev=rows(116);
 return {partitions:p.map(x=>({name:trim(x.subarray(0,36)),first:u32(x,40),count:u32(x,44)})),
  extents:e.map(x=>({sectors:u64(x,0),type:u32(x,8),start:u64(x,12),device:u32(x,20)})),devCount:dev.length};
}
function copyLogicalTo(sourcePos,size,target,targetPos){
 const end=sourcePos+size; if(end>logicalLength||sourcePos<0)throw Error('Extent outside super');
 let copied=0;const temp=Buffer.alloc(4*MiB);
 for(const c of chunks){if(c.end<=sourcePos||c.start>=end)continue;
  let start=Math.max(sourcePos,c.start),stop=Math.min(end,c.end);
  while(start<stop){
   const n=Math.min(temp.length,stop-start);
   if(c.type===0xcac1)readRawInto(temp,0,c.position+start-c.start,n);
   else if(c.type===0xcac2){for(let k=0;k<n;k++)temp[k]=c.fill[(start-c.start+k)%4];}
   else temp.fill(0,0,n);
   let done=0;while(done<n){let k=fs.writeSync(target,temp,done,n-done,targetPos+(start-sourcePos)+done);if(k<=0)throw Error('Failed write');done+=k;}
   copied+=n;start+=n;
  }
 }
 if(copied!==size)throw Error('Incomplete logical copy, '+copied+'/'+size);
}
try{
 parseSparse();const lp=parseLP();fs.mkdirSync(outDir,{recursive:true});
 console.log('super image verified: sparse='+sparse+', logical bytes='+logicalLength+', partitions='+lp.partitions.length);
 for(const pn of wanted){
  const p=lp.partitions.find(x=>x.name===pn);if(!p)throw Error('Partition not found: '+pn);
  if(!p.count||p.first+p.count>lp.extents.length)throw Error('Missing/invalid extents for '+pn);
  const dst=path.join(outDir,pn+'.img'),temp=dst+'.partial';
  if(fs.existsSync(dst)||fs.existsSync(temp))throw Error('Destination already exists, refusing overwrite: '+dst);
  let out=null,total=0;
  try{
   out=fs.openSync(temp,'wx');
   for(let j=0;j<p.count;j++){
    const e=lp.extents[p.first+j];if(e.type!==0||e.device!==0)throw Error('Unsupported extent mapping on '+pn);
    const bytes=e.sectors*512;
    copyLogicalTo(e.start*512,bytes,out,total);total+=bytes;
   }
   fs.fsyncSync(out);fs.closeSync(out);out=null;
   // Validate at least the filesystem identifier before replacing the temp file.
   const f=fs.openSync(temp,'r'),test=Buffer.alloc(2048);fs.readSync(f,test,0,test.length,0);fs.closeSync(f);
   const erofs=test.readUInt32LE(1024)===0xe0f5e1e2;
   const ext4=test.readUInt16LE(1080)===0xef53;
   if(!erofs&&!ext4)throw Error('Unknown filesystem magic in '+pn+'; leave temporary file for investigation');
   fs.renameSync(temp,dst);
   console.log('EXTRACTED '+pn+': '+total+' bytes, filesystem '+(erofs?'EROFS':'EXT4')+', output '+dst);
  }catch(err){if(out!==null)fs.closeSync(out);throw err;}
 }
}catch(err){console.error('ERROR '+err.message);process.exitCode=1;}finally{fs.closeSync(input);}
