#!/usr/bin/env python3
"""PC-only read-only Android boot/first-stage ramdisk comparison, no extraction to disk.

Source:
  stock munch Android14 boot v3 + vendor_boot v3,
  donor pudding HyperOS4 Android17 boot v4 + init_boot v4 + vendor_boot v4.
Uses libc liblz4.so for legacy LZ4 compressed cpio; gzip Python stdlib for stock.
Checks cpio paths/types but DOES NOT create or execute extracted files.
"""
from __future__ import annotations
from collections import Counter
from datetime import datetime
import ctypes
import ctypes.util
import gzip
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT=Path("/src")
STOCK=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images"
DONOR=ROOT/"work/compat-lab/firststage-m2/sources"
OUT=Path("/out")
R=OUT/"firststage-ramdisk-a17-vs-munch-v1.json"
MD=OUT/"firststage-ramdisk-a17-vs-munch-v1.md"
PINNED={
 "donor_boot":"ce82db197a3c6ef233c86401fc479ae3ca1af7fe906808ad589ff72b30b024f9",
 "donor_init_boot":"f98792f1e95354e81528a6a51d8195762cb8336ea14991e22a82b375260a5749",
 "donor_vendor_boot":"c2b4129e36d4ae6a2b45d31a6f23fa580c2a052d7175216cf06963ed03ded309"
}

def ok(condition,message):
 if not condition:raise RuntimeError(message)

def sha(b):
 return hashlib.sha256(b).hexdigest()

def hash_file(f):
 h=hashlib.sha256()
 with f.open("rb") as x:
  while p:=x.read(4*1024*1024):h.update(p)
 return h.hexdigest()

def aligned(n,alignment=4096):
 return (n+alignment-1)//alignment*alignment

def u32(b,off):return struct.unpack_from("<I",b,off)[0]

def boot_info(name,filename,vendor=False):
 with filename.open("rb") as f:
  header=f.read(4096)
  ok(len(header)==4096,"Truncated header "+name)
  if not vendor:
   ok(header[:8]==b"ANDROID!","Wrong Android boot magic "+name)
   kernel_size=u32(header,8)
   ramdisk_size=u32(header,12)
   header_size=u32(header,20)
   version=u32(header,40)
   ok(version in (3,4) and header_size in (1580,1584), "Unexpected boot header version/size")
   ok(kernel_size<90_000_000 and ramdisk_size<64_000_000,"Unexpected boot payload size")
   offset=4096+aligned(kernel_size)
   f.seek(offset)
   ramdisk=f.read(ramdisk_size)
   ok(len(ramdisk)==ramdisk_size,"Truncated ramdisk "+name)
   obj={
    "file":str(filename.relative_to(ROOT)), "sourceSha256":hash_file(filename),
    "bootHeaderVersion":version,"headerSize":header_size,
    "kernelBytes":kernel_size,"ramdiskBytes":ramdisk_size,
    "ramdiskOffset":offset,"ramdiskCompressedSha256":sha(ramdisk) if ramdisk else None,
    "pageSize":4096, "isVendorBoot":False,
    "firstStageLayout":"separate init_boot" if name=="donor_init_boot" else "boot_or_other"
   }
   return obj,[("default",ramdisk)] if ramdisk else []
  ok(header[:8]==b"VNDRBOOT","Wrong vendor_boot magic "+name)
  version=u32(header,8); page=u32(header,12);vrsize=u32(header,24)
  hsize=u32(header,2096);dtb=u32(header,2100)
  ok(version in (3,4) and page==4096,"Unexpected vendor boot v3/v4 page")
  ok(hsize in (2112,2128) and vrsize<64_000_000 and dtb<32_000_000,"Unexpected vendor boot geometry")
  rdoff=aligned(hsize,page)
  f.seek(rdoff);rd=f.read(vrsize);ok(len(rd)==vrsize,"Truncated vendor ramdisk")
  table=[]
  table_size=u32(header,2112) if version>=4 else 0
  table_num=u32(header,2116) if version>=4 else 0
  entry_sz=u32(header,2120) if version>=4 else 0
  cfg_size=u32(header,2124) if version>=4 else 0
  chunks=[("default",rd)]
  bootconfig=""
  if version==4:
   ok(table_num<=32 and entry_sz==108 and table_num*entry_sz==table_size,
      "Unexpected vendor v4 ramdisk table metadata")
   table_off=rdoff+aligned(vrsize,page)+aligned(dtb,page)
   f.seek(table_off)
   table_blob=f.read(table_size)
   ok(len(table_blob)==table_size,"Truncated vendor ramdisk table")
   chunks=[]
   for i in range(table_num):
    rec=table_blob[i*entry_sz:(i+1)*entry_sz]
    size,offset,kind=struct.unpack_from("<III",rec)
    raw_ident=rec[12:44].split(b"\0")[0].decode("ascii","replace")
    ok(offset+size<=vrsize and "/" not in raw_ident and ".." not in raw_ident,"Invalid vendor ramdisk fragment")
    # AOSP v4 permits an empty name in the single PLATFORM fragment (type 1).
    # Preserve the literal header name separately, use a safe label for reports.
    ok(raw_ident or kind==1,"Unnamed vendor fragment must be PLATFORM")
    ident=raw_ident or ("unnamed_platform_"+str(i))
    table.append({"name":ident,"rawName":raw_ident,"type":kind,"offset":offset,"size":size,
                  "sha256":sha(rd[offset:offset+size])})
    chunks.append((ident,rd[offset:offset+size]))
   f.seek(table_off+aligned(table_size,page))
   cfg=f.read(cfg_size)
   ok(len(cfg)==cfg_size,"Truncated vendor bootconfig")
   bootconfig=cfg.decode("utf8","replace")
  obj={
   "file":str(filename.relative_to(ROOT)),"sourceSha256":hash_file(filename),
   "bootHeaderVersion":version,"headerSize":hsize,"pageSize":page,
   "vendorRamdiskBytes":vrsize,"ramdiskCompressedSha256":sha(rd),
   "ramdiskOffset":rdoff,"dtbBytes":dtb,"ramdiskTableEntries":table,
   "bootconfigSize":cfg_size,"bootconfigPreview":[x for x in bootconfig.splitlines() if x][:35],
   "isVendorBoot":True,
   "firstStageLayout":"vendor_boot v4 fragments" if version==4 else "vendor_boot v3 flat"
  }
  return obj,chunks

def decompress(data,label):
 if not data:return b"","none"
 if data[:2]==b"\x1f\x8b":
  raw=gzip.decompress(data)
  ok(len(raw)<256*1024*1024,"Uncompressed gzip ramdisk too large")
  return raw,"gzip"
 if data[:4]==b"\x02\x21\x4c\x18":
  libname=ctypes.util.find_library("lz4")
  ok(libname,"Cannot load local liblz4 for read-only decoding")
  lz4=ctypes.CDLL(libname)
  lz4.LZ4_decompress_safe.argtypes=(ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int)
  lz4.LZ4_decompress_safe.restype=ctypes.c_int
  cursor=4;out=[]
  while cursor+4<=len(data):
   size=u32(data,cursor);cursor+=4
   if size==0:break
   ok(0<size<=16*1024*1024 and cursor+size<=len(data),"Invalid LZ4 legacy block size "+label)
   comp=data[cursor:cursor+size];cursor+=size
   dst=ctypes.create_string_buffer(8*1024*1024)
   buf=ctypes.create_string_buffer(comp,len(comp))
   count=lz4.LZ4_decompress_safe(buf,dst,len(comp),len(dst))
   ok(count>=0,"Legacy LZ4 decompress failed "+label)
   out.append(dst.raw[:count])
   ok(sum(len(x) for x in out)<256*1024*1024,"LZ4 expansion exceeds limit "+label)
  raw=b"".join(out)
  return raw,"lz4-legacy"
 raise RuntimeError(f"Unsupported ramdisk compression {label}: {data[:8].hex()}")

def parse_newc(raw,label):
 if not raw:return [],{}
 ok(raw[:6] in (b"070701",b"070702"),"Ramdisk not newc cpio: "+label+" "+raw[:16].hex())
 idx=0;entries=[];files={};max_entries=25000
 for c in range(max_entries):
  ok(idx+110<=len(raw),"Truncated newc header "+label)
  base=raw[idx:idx+110]
  ok(base[:6] in (b"070701",b"070702"),"Invalid CPIO header at "+str(idx)+" "+label)
  nums=[int(base[i:i+8].decode("ascii"),16) for i in range(6,110,8)]
  (ino,mode,uid,gid,nlink,mtime,filesize,devmajor,devminor,rdevmajor,rdevminor,namesize,checksum)=nums
  ok(1<=namesize<8192 and 0<=filesize<200_000_000,"Unsafe CPIO metadata")
  namestart=idx+110;nameend=namestart+namesize
  ok(nameend<=len(raw),"CPIO name truncated")
  name=raw[namestart:nameend].rstrip(b"\x00").decode("utf8","replace")
  ok(not name.startswith("/") and ".." not in name.split("/") and "\x00" not in name,"Unsafe path in CPIO "+name)
  start=aligned(nameend,4)
  end=start+filesize
  ok(end<=len(raw),"CPIO file truncated "+name)
  if name=="TRAILER!!!":
   break
  blob=raw[start:end]
  kind=mode&0o170000
  typeMap={0o100000:"file",0o040000:"dir",0o120000:"symlink",0o020000:"char",0o060000:"block"}
  row={"path":name,"mode":oct(mode),"kind":typeMap.get(kind,"other"),"bytes":filesize,
       "sha256":sha(blob) if kind==0o100000 else None}
  if kind==0o120000:row["symlinkTo"]=blob.decode("utf8","replace")[:180]
  entries.append(row)
  if kind==0o100000:files[name]=blob
  idx=aligned(end,4)
 else:raise RuntimeError("CPIO entry limit exceeded "+label)
 ok(len(entries)>0,"No files in ramdisk "+label)
 return entries,files

def select_evidence(files):
 picks=[]
 for name,blob in sorted(files.items()):
  lower=name.lower()
  if len(blob)>256*1024:continue
  if not (lower.endswith(".rc") or "fstab" in lower or lower.endswith(".prop") or "ueventd" in lower):continue
  if not (name in ("init.rc","default.prop","first_stage_ramdisk/fstab.qcom") or "fstab" in lower or "first_stage" in lower or lower.startswith(("init","first_stage_ramdisk","vendor/etc/init"))):continue
  decoded=blob.decode("utf8","replace")
  lines=decoded.splitlines()
  interesting=[x.strip() for x in lines if (
      "first_stage_mount" in x or "avb=" in x or x.strip().startswith(("import ","mount_all ","on early-init","on init","on post-fs","on early-fs","on fs","on boot","service ")))]
  picks.append({"file":name,"bytes":len(blob),"sha256":sha(blob),
   "lines":len(lines),"firstStageOrServiceLines":interesting[:45]})
 return picks

def main():
 ok(OUT.is_dir() and not R.exists() and not MD.exists(),"Report exists, refusing overwrite")
 sources=[
  ("stock_boot",STOCK/"boot.img",False),
  ("stock_vendor_boot",STOCK/"vendor_boot.img",True),
  ("donor_boot",DONOR/"boot.img",False),
  ("donor_init_boot",DONOR/"init_boot.img",False),
  ("donor_vendor_boot",DONOR/"vendor_boot.img",True)
 ]
 results={}
 for name,f,vendor in sources:
  ok(f.is_file(),"Missing "+str(f))
  if name in PINNED:ok(hash_file(f)==PINNED[name],"Donor source hash mismatch "+name)
  hdr,ramdisks=boot_info(name,f,vendor)
  fragments=[]
  for frag,dat in ramdisks:
   raw,comp=decompress(dat,name+"/"+frag)
   entries,files=parse_newc(raw,name+"/"+frag)
   fragments.append({
    "fragment":frag,"compressedBytes":len(dat),"compressedSha256":sha(dat),
    "compression":comp,"cpioBytes":len(raw),"cpioSha256":sha(raw),
    "entryCount":len(entries),"typeCounts":dict(Counter(x["kind"] for x in entries)),
    "fileNames":[x["path"] for x in entries],
    "initFiles":[x["path"] for x in entries if x["path"]=="init" or x["path"].startswith(("init.","first_stage_ramdisk","system/bin/init"))],
    "interestingFiles":select_evidence(files),
    "fileMetadata":entries
   })
  hdr["ramdisks"]=fragments
  results[name]=hdr
  print("PARSED",name,"header",hdr["bootHeaderVersion"],
       "frags",len(fragments),"files",sum(x["entryCount"] for x in fragments),flush=True)
 stock_boot=results["stock_boot"]
 stock_vboot=results["stock_vendor_boot"]
 donor_boot=results["donor_boot"]
 donor_init=results["donor_init_boot"]
 donor_vboot=results["donor_vendor_boot"]
 ok(stock_boot["bootHeaderVersion"]==3 and stock_vboot["bootHeaderVersion"]==3,"Stock must boot-v3")
 ok(donor_boot["bootHeaderVersion"]==4 and donor_boot["ramdiskBytes"]==0 and
    donor_init["bootHeaderVersion"]==4 and donor_init["ramdiskBytes"]>0 and
    donor_vboot["bootHeaderVersion"]==4 and len(donor_vboot["ramdisks"])>=1,
    "Donor expected Android17 boot/init_boot/vendor_boot v4 layout")
 stock_fstab=ROOT/"logs/vintf/unpacked/munch-vendor/etc/fstab.qcom"
 ok(stock_fstab.is_file(),"Original munch vendor fstab missing")
 text=stock_fstab.read_text("utf8",errors="replace")
 fstab=[x.strip() for x in text.splitlines() if x.strip() and not x.lstrip().startswith("#")]
 fstabMounts=[x.split() for x in fstab if len(x.split())>=5]
 actual={
  "status":"READ_ONLY_M2_FIRST_STAGE_BOOT_LAYOUT_AUDIT_BLOCKED",
  "sourceImagesVerified":True,
  "stockBootRamdiskLayout":"munch boot v3 ramdisk + vendor_boot v3",
  "donorBootRamdiskLayout":"pudding boot v4 no ramdisk + init_boot v4 general ramdisk + vendor_boot v4 fragments",
  "stockFstabPath":str(stock_fstab.relative_to(ROOT)),
  "stockFstabSha256":hash_file(stock_fstab),
  "stockFstabMounts":[{"device":x[0],"mount":x[1],"fs":x[2],"mountFlags":x[3],"fsMgrFlags":x[4]} for x in fstabMounts],
  "stockFirstStageMountCount":sum("first_stage_mount" in x[4] for x in fstabMounts),
  "stockAvbMountCount":sum("avb" in x[4] for x in fstabMounts),
  "imageDetails":results,
  "deviceBootVerified":False,"initPortCompatible":False,"safeToFlash":False,
  "sourceImagesModified":False,"AVBBypassed":False,"phoneModified":False,
  "risks":[
   "Donor Android17 vendor_boot includes hardware-specific device-tree and firmware; must NOT be transplanted to munch.",
   "Donor has a distinct init_boot v4 general ramdisk partition, whereas munch stock boot v3 has a ramdisk inside boot; cannot simply reuse donor boot directly.",
   "Kernel 4.19.325 and original vendor 4.19.157 module mismatches persist; audio init and first-stage mounts require valid source adaptation.",
   "The stock fstab uses AVB and logical first-stage mounts. No OEM keys or safe signed boot chain have been produced.",
   "No Android17 first-stage init or kernel/DTBO/charging runtime has been tested."
  ]
 }
 R.write_text(json.dumps(actual,indent=2)+"\n",encoding="utf8")
 md=[
  "# M2 - read-only Android 17 first-stage boot layout comparison",
  "",
  "**NOT FLASHABLE; no ramdisk replacement or device action.**",
  "",
  "| Source | Boot header | Kernel bytes | Ramdisk compressed | Ramdisk fragments |",
  "|---|---:|---:|---:|---:|",
 ]
 for name in ("stock_boot","stock_vendor_boot","donor_boot","donor_init_boot","donor_vendor_boot"):
  j=results[name]
  md.append(f"| {name} | {j['bootHeaderVersion']} | {j.get('kernelBytes','N/A')} | {j.get('ramdiskBytes',j.get('vendorRamdiskBytes','N/A'))} | {len(j['ramdisks'])} |")
 md.extend(["",f"- Stock vendor fstab: {len(fstabMounts)} usable entries; {actual['stockFirstStageMountCount']} first_stage_mount; {actual['stockAvbMountCount']} with AVB.",""])
 for name in ("stock_boot","stock_vendor_boot","donor_init_boot","donor_vendor_boot"):
  j=results[name]
  md+=["## "+name]
  for frag in j["ramdisks"]:
   md.append(f"- Fragment {frag['fragment']}: {frag['compression']}, {frag['entryCount']} entries, {frag['cpioBytes']} bytes expanded, SHA256 {frag['cpioSha256']}")
   md.append("- Significant ramdisk paths: "+", ".join(frag["initFiles"][:40]))
   md.append("- Fstab/init property evidence: "+", ".join(z["file"] for z in frag["interestingFiles"][:24]))
 md.extend(["","## Remaining mismatches"]+["- "+x for x in actual["risks"]]+["",
   "This report is source-only. Do NOT copy pudding DTB, fstab, ramdisk or hardware drivers to munch without adapting and independently testing." ])
 MD.write_text("\n".join(md)+"\n",encoding="utf8")
 print("M2_FIRST_STAGE_LAYOUT_COMPLETE",json.dumps({
  "stock": [stock_boot["bootHeaderVersion"],stock_vboot["bootHeaderVersion"]],
  "donor":[donor_boot["bootHeaderVersion"],donor_init["bootHeaderVersion"],donor_vboot["bootHeaderVersion"]],
  "firstStageMounts":actual["stockFirstStageMountCount"],"avbMounts":actual["stockAvbMountCount"]
 }),flush=True)

if __name__=="__main__":main()
