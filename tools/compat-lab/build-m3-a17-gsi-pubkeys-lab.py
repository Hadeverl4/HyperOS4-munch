#!/usr/bin/env python3
"""Build M3 PC-only boot v3 proof with target's original AVB *PUBLIC* key files.

This does not change vbmeta, signing keys, SELinux, first-stage fstab,
Android17 init binary, modules, DTB or phone. NEVER FLASH THIS IMAGE.
Retains original 24 Android17 CPIO records byte-for-byte and appends only
five complete original munch CPIO records (2 dirs, 3 public key files).
"""
from pathlib import Path
import hashlib,gzip,struct,json,runpy

ROOT=Path("/src");OUT=Path("/out")
S=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img"
M2=ROOT/"work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img"
K=ROOT/"work/compat-lab/kernel-build-v2/Image"
VBOOT=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vendor_boot.img"
SRC=ROOT/"logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json"
M3AUDIT=ROOT/"logs/compat-lab/m3-firststage-selinux-resource-audit-v1.json"
M2AUDIT=ROOT/"work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-lab-report.json"
OUTFILE=OUT/"boot-v3-A17-with-munch-GSI-PUBKEYS-PC-NOT-FLASH.img"
REPORT=OUT/"m3-gsi-public-key-boot-research-v1.json"
MD=OUT/"m3-gsi-public-key-boot-research-v1.md"

REQUIRED=[
 "first_stage_ramdisk",
 "first_stage_ramdisk/avb",
 "first_stage_ramdisk/avb/q-gsi.avbpubkey",
 "first_stage_ramdisk/avb/r-gsi.avbpubkey",
 "first_stage_ramdisk/avb/s-gsi.avbpubkey"
]
KH="3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5"
M2H="2ef6deef13f0ce67a2a21173b3901c5081938beef866c058ad47fed8e582436e"

def ok(v,msg):
 if not v:raise RuntimeError(msg)
def h(b):return hashlib.sha256(b).hexdigest()
def filehash(p):
 obj=hashlib.sha256()
 with p.open("rb") as f:
  while b:=f.read(4<<20):obj.update(b)
 return obj.hexdigest()
def align(n,step=4096):return ((n+step-1)//step)*step

def archive_records(raw):
 """Return raw unaltered CPIO newc byte slices, plus trailer offset."""
 records={};off=0
 for i in range(20000):
  ok(off+110<=len(raw) and raw[off:off+6] in (b"070701",b"070702"),"Bad CPIO at "+str(off))
  header=raw[off:off+110]
  fields=[int(header[j:j+8],16) for j in range(6,110,8)]
  length=fields[6];namelen=fields[11]
  ok(1<=namelen<8192 and length<128*1024*1024,"Invalid CPIO field")
  begin=off+110
  name=raw[begin:begin+namelen].rstrip(b"\0").decode("utf8","strict")
  data_start=align(begin+namelen,4)
  nxt=align(data_start+length,4)
  ok(nxt<=len(raw) and name not in records, "CPIO duplicate/truncation "+name)
  if name=="TRAILER!!!":
   return records,off
  records[name]=(raw[off:nxt],raw[data_start:data_start+length],fields)
  off=nxt
 raise RuntimeError("CPIO record count limit")

def lab_ramdisk(img):
 with img.open("rb") as f:
  hdr=f.read(4096)
  ok(hdr[:8]==b"ANDROID!" and struct.unpack_from("<I",hdr,40)[0]==3,"Not boot v3")
  ksize,rsize=struct.unpack_from("<II",hdr,8)
  f.seek(4096+align(ksize))
  raw=f.read(rsize)
  ok(raw[:2]==b"\x1f\x8b" and len(raw)==rsize,"Not gzip ramdisk")
  return hdr,ksize,raw

def main():
 for x in (S,M2,K,VBOOT,SRC,M3AUDIT,M2AUDIT):
  ok(x.is_file(),"Missing "+str(x))
 ok(OUT.is_dir() and not REPORT.exists() and not MD.exists(),
    "Refuse overwrite of validated M3 reports")
 source=json.loads(SRC.read_text("utf8"))
 audit=json.loads(M3AUDIT.read_text("utf8"))
 m2info=json.loads(M2AUDIT.read_text("utf8"))
 ok(audit["status"]=="M3_FIRST_STAGE_POLICY_MAPPING_AND_AVB_RESOURCES_BLOCKED"
    and not audit["requiredLegacyMappingInDonorSystemExists"]
    and m2info["status"]=="M2_PC_ONLY_A17_GENERIC_INIT_IN_MUNCH_BOOT_V3_NOT_FLASHABLE"
    and filehash(M2)==M2H and filehash(K)==KH,
    "M3 source provenance unsafe")
 ok(filehash(S)==source["imageDetails"]["stock_boot"]["sourceSha256"]
    and filehash(VBOOT)==source["imageDetails"]["stock_vendor_boot"]["sourceSha256"],
    "Original stock source changed")
 oldHdr,oldKernel,oldCompressed=lab_ramdisk(S)
 hdr,klen,donorCompressed=lab_ramdisk(M2)
 ok(klen==53534736 and h(oldCompressed)==source["imageDetails"]["stock_boot"]["ramdisks"][0]["compressedSha256"],
    "Boot source geometry wrong")
 origCpio=gzip.decompress(oldCompressed)
 donorCpio=gzip.decompress(donorCompressed)
 ok(h(donorCpio)==m2info["donorCpioSha256"],"M2 original donor init CPIO hash changed")
 stockRecords,stockTrailer=archive_records(origCpio)
 donorRecords,donorTrailer=archive_records(donorCpio)
 ok(len(stockRecords)==842 and len(donorRecords)==24,"Unexpected CPIO counts")
 ok(all(key in stockRecords and key not in donorRecords for key in REQUIRED),"Source key/dir entry missing")
 meta={x["path"]:x for x in source["imageDetails"]["stock_boot"]["ramdisks"][0]["fileMetadata"]}
 for k in REQUIRED[2:]:
  srcBlob=stockRecords[k][1]
  ok(h(srcBlob)==meta[k]["sha256"] and len(srcBlob)==1032,"Source original GSI public key bytes changed")
 # Existing Android17 CPIO records and original trailer are intact; insert only signed public key bytes + directories.
 merged=donorCpio[:donorTrailer]+b"".join(stockRecords[k][0] for k in REQUIRED)+donorCpio[donorTrailer:]
 helper=runpy.run_path(str(ROOT/"tools/compat-lab/audit-firststage-m2.py"))
 parsed,files=helper["parse_newc"](merged,"M3-target-GSI-public-keys")
 ok(len(parsed)==29,"M3 append 2 dirs and 3 keys only")
 reRecords,_=archive_records(merged)
 ok(all(reRecords[k][0]==v[0] for k,v in donorRecords.items()),"Original donor CPIO record bytes unexpectedly changed")
 ok(all(reRecords[k][0]==stockRecords[k][0] for k in REQUIRED),"Copied public key CPIO records modified")
 # Never include old SELinux binary/contexts or old e2fsck in A17.
 unsafePaths=["sepolicy","plat_file_contexts","plat_property_contexts","first_stage_ramdisk/system/bin/e2fsck"]
 ok(all(k not in reRecords for k in unsafePaths),"Unapproved legacy SELinux binary or e2fsck in new ramdisk")
 newRamdisk=gzip.compress(merged,compresslevel=9,mtime=0)
 ok(gzip.decompress(newRamdisk)==merged,"M3 gzip integrity fail")
 kernel=K.read_bytes()
 newHdr=bytearray(oldHdr)
 struct.pack_into("<I",newHdr,8,len(kernel))
 struct.pack_into("<I",newHdr,12,len(newRamdisk))
 changed=[n for n,(x,y) in enumerate(zip(oldHdr,newHdr)) if x!=y]
 ok(changed and all(8<=i<16 for i in changed),"Unexpected boot header mutation")
 total=4096+align(len(kernel))+align(len(newRamdisk))
 ok(total<134217728,"M3 PC lab image larger than stock boot slot")
 if not OUTFILE.exists():
  with OUTFILE.open("xb") as o:
   o.write(newHdr);o.write(kernel)
   o.write(bytes(align(len(kernel))-len(kernel)))
   o.write(newRamdisk)
   o.write(bytes(align(len(newRamdisk))-len(newRamdisk)))
 # A failed run may have written the image before its report. Resume only if
 # full header/kernel/CPIO bytes exactly match the freshly rebuilt expectation.
 ok(OUTFILE.stat().st_size==total,"Output size mismatch")
 hdr2,k2,pack=lab_ramdisk(OUTFILE)
 with OUTFILE.open("rb") as probe:
  probe.seek(4096)
  outputKernel=probe.read(len(kernel))
 ok(hdr2==bytes(newHdr) and h(outputKernel)==KH
    and k2==len(kernel) and pack==newRamdisk and gzip.decompress(pack)==merged,
    "M3 boot output verification failed")
 ok(filehash(VBOOT)==source["imageDetails"]["stock_vendor_boot"]["sourceSha256"],
    "Original vendor boot mutated")
 result={
  "status":"M3_PC_ONLY_RESTORE_MUNCH_ORIGINAL_GSI_AVB_PUBLIC_KEYS_IN_A17_INIT_CPIO_NOT_FLASHABLE",
  "outputPath":"work/compat-lab/firststage-m3/out/"+OUTFILE.name,
  "outputBytes":total,"outputSha256":filehash(OUTFILE),
  "sourceM2ImageSha256":M2H,"kernelV2Sha256":KH,
  "originalAndroid17CpioSha256":h(donorCpio),"originalAndroid17CpioEntryCount":24,
  "originalA17CpioRawRecordsPreserved":True,
  "originalAndroid17InitElfSha256":m2info["donorFirstStageInitElfSha256"],
  "originalCpioRecordSetStillIntact":True,
  "newCpioBytes":len(merged),"newCpioSha256":h(merged),"newCpioEntries":29,
  "newRamdiskGzipBytes":len(newRamdisk),"newRamdiskGzipSha256":h(newRamdisk),
  "addedOriginalStockRecords":[{"path":key,"bytes":len(stockRecords[key][1]),"sha256":h(stockRecords[key][1])} for key in REQUIRED],
  "onlyAddedTwoDirsAndThreeGsiPublicKeyFiles":True,
  "unapprovedLegacySepolicyOrFsckNotCopied":True,
  "targetStockVendorBootPreserved":True,"targetStockVendorBootSha256":filehash(VBOOT),
  "stockFstabUnmodified":True,"avbTrustedByOem":False,"oemSigned":False,
  "avbVerificationDisabled":False,"selinuxDisabled":False,
  "bootTested":False,"flashable":False,"sourceImagesChanged":False,"phoneModified":False,
  "remainingKnownBlockers":[
   "No original OEM AVB signature; hash of modified boot does not match stock vbmeta",
   "Vendor SELinux platform API version 30.0 lacks matching mapping in A17 donor system; root sepolicy compatibility not proven",
   "Munch first-stage fsck tool still absent from generic Android17 ramdisk",
   "Original Qualcomm audio modules and platform hardware init ABI/runtime untested",
   "Key restoration is resource-path repair for PC study only, NOT proof of GSI/AVB runtime compatibility"
  ]}
 REPORT.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
 notes=[
  "# M3 PC-only A17 boot v3 with original K40S GSI AVB public key records",
  "",
  "**NOT FOR FLASHING. No OEM signature, no AVB/SELinux bypass and no device boot.**",
  "",
  "- Unmodified baseline A17 CPIO entries: 24, each raw original CPIO record preserved.",
  "- Added 5 exact original stock munch CPIO records: 2 directories and 3 public key files referenced in target first-stage fstab.",
  "- No Android14 binary sepolicy, e2fsck or foreign vendor module copied.",
  f"- Output boot v3 research image: {total} bytes, SHA256 {result['outputSha256']}.",
  f"- CPIO entries: 29; new raw SHA256 {h(merged)}.",
  f"- Original munch vendor_boot SHA256 {filehash(VBOOT)} unchanged.",
  "",
  "## Still blocked",
  *["- "+x for x in result["remainingKnownBlockers"]],
  "",
  "Do not treat GSI public keys as OEM signing keys and do not install the research boot image."
 ]
 MD.write_text("\n".join(notes)+"\n",encoding="utf8")
 print(json.dumps({"status":result["status"],"imageBytes":total,"imageSha256":result["outputSha256"],
   "cpioEntries":29,"addedKeyFiles":3,"addedDirectories":2},indent=2))
if __name__=="__main__":main()
