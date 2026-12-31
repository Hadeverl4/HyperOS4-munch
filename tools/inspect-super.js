#!/usr/bin/env node
'use strict';
// Read-only Android sparse and liblp metadata inspector.
// Format references:
// https://android.googlesource.com/platform/system/core/+/refs/heads/main/libsparse/sparse_format.h
// https://android.googlesource.com/platform/system/core/+/refs/heads/main/fs_mgr/liblp/include/liblp/metadata_format.h
const fs = require('fs');
const crypto = require('crypto');
const path = require('path');
const file = process.argv[2];
if (!file) { console.error('Usage: node inspect-super.js <super.img> [report.json]'); process.exit(2); }
const fd = fs.openSync(file, 'r');
const size = fs.fstatSync(fd).size;
const u16 = (b, o) => b.readUInt16LE(o), u32 = (b, o) => b.readUInt32LE(o);
const u64 = (b,o) => Number(b.readBigUInt64LE(o));
const name = b => b.toString('ascii').split('\0')[0];
function read(position, length) {
  const out = Buffer.alloc(length);
  let done = 0;
  while (done < length) {
    const count = fs.readSync(fd, out, done, length - done, position + done);
    if (count <= 0) throw new Error('Truncated image at file offset ' + position);
    done += count;
  }
  return out;
}
function sha(b) { return crypto.createHash('sha256').update(b).digest('hex'); }
function fail(msg) { throw new Error(msg); }
try {
  const h = read(0,28);
  const sparse = u32(h,0) === 0xed26ff3a;
  let logicalLength, chunks=[];
  if (sparse) {
    const fileHeader = u16(h,8), chunkHeader=u16(h,10), blockSize=u32(h,12), blockCount=u32(h,16), chunkCount=u32(h,20);
    if (u16(h,4)!==1 || fileHeader<28 || chunkHeader<12 || blockSize <512) fail('Unsupported sparse header');
    let pos=fileHeader, logical=0;
    for (let i=0;i<chunkCount;i++) {
      const c=read(pos,chunkHeader), type=u16(c,0), blocks=u32(c,4), total=u32(c,8);
      const len=blocks*blockSize, extra=total-chunkHeader;
      if (extra<0) fail('Invalid sparse chunk length');
      if (type===0xcac1 && extra!==len) fail('RAW chunk payload length inconsistent');
      if (type===0xcac2 && extra!==4) fail('FILL chunk payload length inconsistent');
      if (type===0xcac3 && extra!==0) fail('DONT_CARE chunk with unexpected payload');
      if (![0xcac1,0xcac2,0xcac3,0xcac4].includes(type)) fail('Unsupported sparse chunk type ' + type);
      chunks.push({type,start:logical,end:logical+len,fileData:pos+chunkHeader,fill:type===0xcac2?read(pos+chunkHeader,4):null});
      logical+=len; pos+=total;
    }
    logicalLength=blockCount*blockSize;
    if(logical!==logicalLength || pos!==size) fail('Sparse image structural length mismatch: expected '+logicalLength+', got '+logical);
  } else {logicalLength=size;chunks=[{type:0xcac1,start:0,end:size,fileData:0}];}
  function readLogical(pos,length) {
    if (length<0||pos<0||pos+length>logicalLength) fail('Logical read outside image');
    const out=Buffer.alloc(length);
    let copied=0;
    for (const c of chunks) {
      if (pos+length<=c.start || pos>=c.end) continue;
      const from=Math.max(pos,c.start), to=Math.min(pos+length,c.end), n=to-from, dst=from-pos;
      if (c.type===0xcac1) readInto(out,dst,c.fileData+from-c.start,n);
      else if(c.type===0xcac2) for(let k=0;k<n;k++) out[dst+k]=c.fill[(from-c.start+k)%4];
      copied+=n;
    }
    if (copied!==length) fail('Sparse logical image has unmapped region');
    return out;
  }
  function readInto(buf,dst,from,length) {
    let done=0;
    while(done<length){const n=fs.readSync(fd,buf,dst+done,length-done,from+done);if(n<=0)fail('Truncated RAW chunk');done+=n;}
  }
  const validateHash=(b,start,length,checksumOffset)=> {
    const temp=Buffer.from(b.subarray(start,start+length)), expected=temp.subarray(checksumOffset,checksumOffset+32).toString('hex');
    temp.fill(0,checksumOffset,checksumOffset+32);
    return {verified:sha(temp)===expected,expected,actual:sha(temp)};
  };
  let geoOffset=4096, geo=readLogical(geoOffset,4096);
  if(u32(geo,0)!==0x616c4467){geoOffset=8192;geo=readLogical(geoOffset,4096);}
  if(u32(geo,0)!==0x616c4467) fail('No valid liblp geometry magic in either copy');
  const geoSize=u32(geo,4), maxSize=u32(geo,40), slots=u32(geo,44),block=u32(geo,48);
  if(geoSize<52||geoSize>4096 || maxSize===0||maxSize>1024*1024 || slots<1||slots>8)fail('Invalid liblp geometry sizes');
  const geometryHash=validateHash(geo,0,geoSize,8);
  if(!geometryHash.verified)fail('Geometry SHA256 mismatch');
  let header=null, selectedSlot=-1, headerOffset=-1;
  for (let slot=0;slot<slots;slot++){
    const candidateOffset=12288+slot*maxSize, b=readLogical(candidateOffset,256);
    if(u32(b,0)===0x414c5030){header=b;selectedSlot=slot;headerOffset=candidateOffset;break;}
  }
  if(!header)fail('Cannot find primary liblp metadata header');
  const major=u16(header,4),minor=u16(header,6),hs=u32(header,8),tablesSize=u32(header,44);
  if(major!==10 || hs<128||hs>256||tablesSize>maxSize-hs)fail('Invalid metadata header/tables bounds');
  const head=readLogical(headerOffset,hs), table=readLogical(headerOffset+hs,tablesSize);
  const headerHash=validateHash(head,0,hs,12);
  const tablesValid=sha(table)===head.subarray(48,80).toString('hex');
  if(!headerHash.verified || !tablesValid)fail('liblp metadata SHA256 mismatch (header or tables)');
  const defs={};
  for(const [key,off] of [['partitions',80],['extents',92],['groups',104],['blockDevices',116]]) {
    const d={offset:u32(head,off),count:u32(head,off+4),entrySize:u32(head,off+8)};
    if(d.count>10000 || d.offset+d.count*d.entrySize>table.length)fail('Invalid table descriptor: '+key);
    defs[key]=Array.from({length:d.count},(_,i)=>table.subarray(d.offset+i*d.entrySize,d.offset+(i+1)*d.entrySize));
  }
  const groups=defs.groups.map((b,i)=>({index:i,name:name(b.subarray(0,36)),flags:u32(b,36),maximumBytes:u64(b,40)}));
  const extents=defs.extents.map(b=>({sectors:u64(b,0),targetType:u32(b,8),sectorOffset:u64(b,12),device:u32(b,20)}));
  const partitions=defs.partitions.map(b=>{
    const start=u32(b,40),count=u32(b,44),idx=u32(b,48),group=groups[idx];
    if(!group || start+count>extents.length)fail('Invalid partition extent/group index');
    return {name:name(b.subarray(0,36)),group:group.name,attributes:u32(b,36),bytes:extents.slice(start,start+count).reduce((n,e)=>n+e.sectors*512,0),extents:count};
  });
  const devices=defs.blockDevices.map(b=>({name:name(b.subarray(24,60)),sizeBytes:u64(b,16),firstLogicalSector:u64(b,0),alignment:u32(b,8)}));
  const groupUsage=groups.map(g=>({...g,usedBytes:partitions.filter(p=>p.group===g.name).reduce((x,p)=>x+p.bytes,0)}));
  const output={source:path.resolve(file),sparse,storedBytes:size,logicalBytes:logicalLength,metadata:{major,minor,selectedSlot,geometry:{metadataMaxBytes:maxSize,slotCount:slots,logicalBlockSize:block},checksum:{geometry:geometryHash.verified,header:headerHash.verified,tables:tablesValid}},devices,groups:groupUsage,partitions};
  console.log(JSON.stringify(output,null,2));
  if(process.argv[3]){fs.mkdirSync(path.dirname(process.argv[3]),{recursive:true});fs.writeFileSync(process.argv[3],JSON.stringify(output,null,2)+'\n');}
} catch(e) { console.error('ERROR:',e.message); process.exitCode=1; } finally { fs.closeSync(fd); }
