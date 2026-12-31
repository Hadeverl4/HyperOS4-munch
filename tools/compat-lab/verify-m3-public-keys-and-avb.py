#!/usr/bin/env python3
"""Independently verify M3 read-only key-restoration lab. Never execute ELF/flash."""
import gzip,hashlib,json,struct,re,runpy
from pathlib import Path
ROOT=Path("/src");OUT=Path("/out")
S=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img"
V=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vendor_boot.img"
M2=ROOT/"work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img"
M3=ROOT/"work/compat-lab/firststage-m3/out/boot-v3-A17-with-munch-GSI-PUBKEYS-PC-NOT-FLASH.img"
MANIFEST=ROOT/"work/compat-lab/firststage-m3/out/m3-gsi-public-key-boot-research-v1.json"
M2_REPORT=ROOT/"work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-lab-report.json"
M3_BOOT_PARSE=ROOT/"logs/compat-lab/m3-boot-independent-v3.json"
AVB=ROOT/"logs/compat-lab/avb/stock-vbmeta.txt"
R=OUT/"m3-independent-cpio-publickeys-avb-v1.json"
MD=OUT/"m3-independent-cpio-publickeys-avb-v1.md"
EXPECTED_ADDITIONS=[
 "first_stage_ramdisk","first_stage_ramdisk/avb",
 "first_stage_ramdisk/avb/q-gsi.avbpubkey","first_stage_ramdisk/avb/r-gsi.avbpubkey",
 "first_stage_ramdisk/avb/s-gsi.avbpubkey"
]
def check(x,msg):
 if not x:raise RuntimeError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def file_hash(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  while chunk:=f.read(4194304):h.update(chunk)
 return h.hexdigest()
def align(n):return ((n+4095)//4096)*4096

def get_cpio(file):
 with file.open("rb") as f:
  header=f.read(4096)
  check(header[:8]==b"ANDROID!" and struct.unpack_from("<I",header,40)[0]==3,
        "Not Android boot header v3")
  kern,rd=struct.unpack_from("<II",header,8)
  f.seek(4096+align(kern))
  comp=f.read(rd)
  check(len(comp)==rd and comp[:2]==b"\x1f\x8b","Boot ramdisk not gzip")
  raw=gzip.decompress(comp)
  return (kern,rd,raw)

def salted_boot(file,salt,bytes_,zero_pad=False):
 h=hashlib.sha256();h.update(bytes.fromhex(salt))
 with file.open("rb") as f:
  remain=bytes_
  while remain:
   data=f.read(min(remain,4*1024*1024))
   if not data:
    check(zero_pad,"Truncated stock boot descriptor data")
    data=bytes(min(remain,4*1024*1024))
   h.update(data)
   remain-=len(data)
 return h.hexdigest()

def main():
 for f in (S,V,M2,M3,MANIFEST,M2_REPORT,M3_BOOT_PARSE,AVB):check(f.is_file(),"Missing "+str(f))
 check(not R.exists() and not MD.exists(),"Reports already exist; refuse overwrite")
 man=json.loads(MANIFEST.read_text("utf8"))
 base=json.loads(M2_REPORT.read_text("utf8"))
 parsed=json.loads(M3_BOOT_PARSE.read_text("utf8"))
 check(man["status"]=="M3_PC_ONLY_RESTORE_MUNCH_ORIGINAL_GSI_AVB_PUBLIC_KEYS_IN_A17_INIT_CPIO_NOT_FLASHABLE"
   and man["flashable"] is False and man["avbTrustedByOem"] is False
   and man["selinuxDisabled"] is False, "M3 unsafe state")
 check(man["outputSha256"]==file_hash(M3) and man["outputBytes"]==M3.stat().st_size
   and file_hash(M2)==base["outputSha256"]
   and file_hash(V)==man["targetStockVendorBootSha256"],
   "Changed research or original vendor boot SHA")
 m2K,m2Compressed,m2Raw=get_cpio(M2)
 m3K,m3Compressed,m3Raw=get_cpio(M3)
 sK,sCompressed,sRaw=get_cpio(S)
 check(m3K==m2K==53534736 and sK==50628624,"Kernel geometry unexpected")
 check(parsed["bootHeaderVersion"]==3 and parsed["kernelBytes"]==m3K
   and parsed["ramdiskBytes"]==m3Compressed
   and parsed["sha256"]==man["kernelV2Sha256"],"M3 independent boot parser does not match")
 scanner=runpy.run_path(str(ROOT/"tools/compat-lab/audit-firststage-m2.py"))["parse_newc"]
 old,oldFiles=scanner(m2Raw,"original Android17 M2 generic init")
 now,nowFiles=scanner(m3Raw,"M3 generic init with GSI public key records")
 stock,stockFiles=scanner(sRaw,"original munch Android14 boot")
 orig={x["path"]:x for x in old}
 cur={x["path"]:x for x in now}
 st={x["path"]:x for x in stock}
 check(len(orig)==24 and len(cur)==29 and len(st)==842,"CPIO entry count invalid")
 check(len(orig)==len(set(orig)) and len(cur)==len(set(cur)),"Duplicate CPIO names")
 newNames=sorted(set(cur)-set(orig))
 check(newNames==sorted(EXPECTED_ADDITIONS),"M3 added files outside approved original public keys")
 check(all(cur[k]==v for k,v in orig.items()),"Original Android17 CPIO entry metadata changed")
 for k in EXPECTED_ADDITIONS:
  check(k in st and cur[k]==st[k],"Copied original CPIO entry metadata differs "+k)
 for k in EXPECTED_ADDITIONS[2:]:
  check(nowFiles[k]==stockFiles[k] and len(nowFiles[k])==1032,
   "Original stock AVB public key bytes differ "+k)
 check(sha(m2Raw)==base["donorCpioSha256"]
   and sha(m3Raw)==man["newCpioSha256"],"Raw CPIO hash mismatch")
 check(sha(nowFiles["init"])==base["donorFirstStageInitElfSha256"],"Android17 init ELF changed")
 forbidden=["sepolicy","plat_file_contexts","plat_property_contexts","first_stage_ramdisk/system/bin/e2fsck"]
 check(not any(x in cur for x in forbidden),"Unapproved old Android14 policy or fsck transferred")
 text=AVB.read_text("utf8")
 matches=re.findall(r"Hash descriptor:\s+Image Size:\s+(\d+) bytes\s+Hash Algorithm:\s+sha256\s+Partition Name:\s+boot\s+Salt:\s+([0-9a-f]+)\s+Digest:\s+([0-9a-f]+)",text,re.I)
 check(len(matches)==1,"Cannot find single stock AVB descriptor")
 length,salt,digest=matches[0];length=int(length)
 check(length==69308416 and M3.stat().st_size<length,"Unexpected original boot AVB size")
 stockDigest=salted_boot(S,salt,length)
 labDigest=salted_boot(M3,salt,length,zero_pad=True)
 check(stockDigest==digest.lower() and labDigest!=digest.lower(),
   "Stock OEM AVB trust comparison invalid")
 out={
  "status":"M3_INDEPENDENT_AVB_PUBLIC_KEY_CPIO_AND_OEM_TRUST_VALIDATED_NOT_FLASHABLE",
  "m3BootSha256":file_hash(M3),"m3BootBytes":M3.stat().st_size,
  "kernelSha256":man["kernelV2Sha256"],"bootHeaderVersion":3,
  "m2OriginalAndroid17Entries":len(orig),"m3Entries":len(cur),
  "originalAndroid17CpioSha256":sha(m2Raw),"m3CpioSha256":sha(m3Raw),
  "allOriginal24EntriesMetadataAndPayloadUnchanged":True,
  "addedOriginalKeyAndDirectoryRecords":newNames,
  "threeGsiPublicKeysExactlyMatchStockMunch":True,
  "originalAndroid17InitSha256":sha(nowFiles["init"]),
  "oldBinarySelinuxAndE2fsckNotCopied":True,
  "stockOemAvbDigestValidated":True,
  "m3LabMatchesStockOemAvb":False,
  "m3HypotheticalPaddedSaltedDigest":labDigest,
  "stockOemBootDigest":digest.lower(),
  "stockVendorBootSha256":file_hash(V),"stockVendorBootUnchanged":True,
  "noAvbOrSelinuxDisabling":True,"deviceBooted":False,"flashable":False,
  "notes":[
   "Restored source-verbatim public-key records support static fstab path audit only; no GSI boot/runtime proof",
   "OEM signature is not restored by copying PUBLIC keys; stock vbmeta still rejects M3 research image",
   "Vendor SELinux mapping30 absent from A17 system, old Android14 sepolicy not copied, runtime not tested"]
 }
 R.write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
 lines=[
  "# M3 independent exact GSI public key and OEM AVB audit",
  "",
  "**Research-only, NOT FLASHABLE.**",
  "",
  f"- Boot image bytes {M3.stat().st_size}, SHA256 {out['m3BootSha256']}",
  "- All 24 Android17 original generic CPIO entries preserved; M3 adds 2 stock dirs + 3 stock AVB public keys, no other CPIO paths",
  "- All 3 key contents and metadata match original munch boot, 1032 bytes each",
  "- Original A17 init ELF unchanged; old sepolicy and old e2fsck NOT copied",
  "- Original OEM AVB descriptor authenticates stock boot, does NOT authenticate M3 even if zero-padded to original descriptor size",
  "- Stock vendor_boot SHA256 unchanged; no AVB disabling or phone boot",
  "",
  "Still blocked by SELinux 30.0 mapping, Android17 init/hardware ABI, 44 stock vendor .ko, DTBO charger, OEM AVB and user-authorized recovery procedure."
 ]
 MD.write_text("\n".join(lines)+"\n",encoding="utf8")
 print(json.dumps({"status":out["status"],"bootBytes":out["m3BootBytes"],
  "addedOriginalRecords":len(newNames),"originalAvbValid":True,
  "m3OemTrusted":False},indent=2))
if __name__=="__main__":main()
