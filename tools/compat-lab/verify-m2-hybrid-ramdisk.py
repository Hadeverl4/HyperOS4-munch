#!/usr/bin/env python3
"""Independent read-only M2 boot-v3 / generic A17 ramdisk / stock OEM AVB check.

Never loads, flashes or signs an image. Requires source and output hashes pinned
in the existing M2 build record; reports any mismatch instead of assuming boot.
"""
from pathlib import Path
import hashlib,struct,gzip,runpy,json,re

ROOT=Path("/src")
OUT=Path("/out")
LAB=ROOT/"work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img"
DONOR=ROOT/"work/compat-lab/firststage-m2/sources/init_boot.img"
SOURCE=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img"
MUNCHVBOOT=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vendor_boot.img"
REPORT=ROOT/"work/compat-lab/firststage-m2/out/boot-v3-A17-generic-init-lab-report.json"
PARSER=ROOT/"logs/compat-lab/m2-boot-independent-v3.json"
AVBTXT=ROOT/"logs/compat-lab/avb/stock-vbmeta.txt"
FSTAB=ROOT/"logs/compat-lab/m2-firststage-mount-compat-v1.json"
R=OUT/"m2-hybrid-ramdisk-avb-independent-v1.json"
MD=OUT/"m2-hybrid-ramdisk-avb-independent-v1.md"

def assert_(x,msg):
 if not x: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  while b:=f.read(4*1024*1024):h.update(b)
 return h.hexdigest()
def align(n):return ((n+4095)//4096)*4096

def main():
 for f in (LAB,DONOR,SOURCE,MUNCHVBOOT,REPORT,PARSER,AVBTXT,FSTAB):
  assert_(f.is_file(),"Source missing: "+str(f))
 assert_(not R.exists() and not MD.exists(),"Refuse overwrite")
 record=json.loads(REPORT.read_text("utf8"))
 parser=json.loads(PARSER.read_text("utf8"))
 mount=json.loads(FSTAB.read_text("utf8"))
 assert_(record["status"]=="M2_PC_ONLY_A17_GENERIC_INIT_IN_MUNCH_BOOT_V3_NOT_FLASHABLE"
   and not record["stockAvbTrust"] and record["notFlashable"]
   and record["retainedMunchVendorBootUnchanged"]
   and mount["status"]=="READ_ONLY_FIRST_STAGE_FSTAB_INCOMPATIBLE_NO_TRANSPLANT",
   "M2 input record marked unsafe")
 assert_(sha_file(LAB)==record["outputSha256"] and
   sha_file(DONOR)==record["donorInitBootSha256"] and
   sha_file(MUNCHVBOOT)==record["originalMunchVendorBootSha256"],
   "Unverified input hash")
 with LAB.open("rb") as f:
  hdr=f.read(4096)
  assert_(hdr[:8]==b"ANDROID!" and struct.unpack_from("<I",hdr,40)[0]==3,"Expected lab boot v3")
  ksize=struct.unpack_from("<I",hdr,8)[0]
  rsize=struct.unpack_from("<I",hdr,12)[0]
  f.seek(4096+align(ksize))
  compressed=f.read(rsize)
 assert_(ksize==53534736 and rsize==record["newRamdiskCompressedBytes"]
     and sha(compressed)==record["newRamdiskCompressedSha256"],"Boot header ramdisk mismatch")
 inflated=gzip.decompress(compressed)
 assert_(sha(inflated)==record["donorCpioSha256"],"Inserted raw donor cpio not exact")
 audit=runpy.run_path(str(ROOT/"tools/compat-lab/audit-firststage-m2.py"))
 entries,files=audit["parse_newc"](inflated,"M2-lab-ramdisk")
 assert_(len(entries)==24 and len(files)>0,"M2 CPIO unexpectedly different")
 orig_init=files.get("init")
 assert_(orig_init and orig_init[:4]==b"\x7fELF" and orig_init[4]==2
         and struct.unpack_from("<H",orig_init,18)[0]==183
         and sha(orig_init)==record["donorFirstStageInitElfSha256"],
         "Original donor first-stage init not valid AArch64 ELF")
 orig_prop=files.get("system/etc/ramdisk/build.prop")
 assert_(orig_prop,"Donor build.prop absent")
 props=orig_prop.decode("utf8","replace").splitlines()
 pinfo=[line.strip() for line in props if line.strip().startswith(
  ("ro.product.","ro.build.","ro.boot.","ro.system.","ro.vendor.","ro.miui.","ro.lineage."))]
 # Check OEM descriptor exactly, not a fabricated signed image.
 text=AVBTXT.read_text("utf8")
 match=re.findall(r"Hash descriptor:\s+Image Size:\s+(\d+) bytes\s+Hash Algorithm:\s+sha256\s+Partition Name:\s+boot\s+Salt:\s+([0-9a-f]+)\s+Digest:\s+([0-9a-f]+)",text,re.I)
 assert_(len(match)==1,"Missing unique original OEM boot AVB descriptor")
 size,salt,digest=match[0];size=int(size)
 assert_(size==69308416 and LAB.stat().st_size<size,"Unexpected OEM boot signed size")
 h=hashlib.sha256()
 h.update(bytes.fromhex(salt))
 with SOURCE.open("rb") as f:h.update(f.read(size))
 assert_(h.hexdigest()==digest.lower(),"Stock original boot AVB verification fails")
 hp=hashlib.sha256();hp.update(bytes.fromhex(salt))
 with LAB.open("rb") as f:hp.update(f.read())
 hp.update(b"\0"*(size-LAB.stat().st_size))
 padded=hp.hexdigest()
 assert_(padded!=digest.lower(),"Unexpected donor lab OEM AVB digest match")
 assert_(parser["bootHeaderVersion"]==3 and parser["kernelBytes"]==ksize and
         parser["ramdiskBytes"]==rsize and parser["sha256"]==record["trialKernelSha256"],
         "Independent original parser mismatch")
 payload={
  "status":"READ_ONLY_M2_BOOT_V3_A17_RAMDISK_INDEPENDENTLY_VERIFIED_NOT_FLASHABLE",
  "bootlabSha256":record["outputSha256"],
  "bootlabBytes":LAB.stat().st_size,
  "bootHeaderVersion":3,"kernelBytes":ksize,"ramdiskBytes":rsize,
  "verifiedUncompressedCpioSha256":sha(inflated),
  "verifiedCpioFiles":len(entries),
  "verifiedA17InitAArch64Elf":True,
  "verifiedA17InitElfSha256":sha(orig_init),
  "retainedDonorBuildPropLines":pinfo[:35],
  "donorBuildPropRequiresReview":True,
  "stockOEMBootDescriptorBytes":size,
  "stockOriginalOEMAVBDigestValid":True,
  "labOMAVBDigestValid":False,
  "hypotheticalZeroPaddedLabDigest":padded,
  "stockOEMBootDigest":digest.lower(),
  "stockVendorBootSha256":sha_file(MUNCHVBOOT),
  "fstabDonorOnlyMounts":mount["donorOnlyMounts"],
  "sourceImagesModified":False,
  "unsafeBinariesExecuted":False,
  "bootTested":False,
  "avbDisabled":False,
  "flashable":False,
  "notes":[
   "boot-v3 packaging and generic A17 cpio integrity have been independently checked; user-device boot is completely untested",
   "DONOR build.prop is still unadapted in the research ramdisk; no assertion of correct munch properties",
   "munch vendor_boot and its first-stage target fstab remain original; AVB is not bypassed or signed by OEM",
   "original stock OEM vbmeta descriptor authenticates original image but does not authenticate shorter lab image",
   "first-stage / init ELF ABI and vendor hardware HAL, charger/DTBO must be evaluated before any phone attempt"]
 }
 R.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf8")
 md=[
  "# M2 independent hybrid boot lab audit: source-only",
  "",
  "**DO NOT FLASH. Original OEM vbmeta rejects this different unsigned boot payload.**",
  "",
  "- Boot header: Android v3, kernel bytes "+str(ksize)+", ramdisk gzip bytes "+str(rsize),
  "- Raw original Android17 CPIO SHA: "+sha(inflated),
  "- CPIO entries verified: "+str(len(entries))+"; init is an AArch64 ELF with original SHA "+sha(orig_init),
  "- Original stock boot OEM descriptor hash: verified MATCH",
  "- M2 lab size differs from OEM descriptor; zero-padding hypothetical digest remains MISMATCH",
  "- Retains original munch vendor_boot and fstab; donor partition mounts NOT transplanted",
  "- Donor build.prop needs munch adaptation; actual first-stage init/SELinux/AVB/DTBO cannot be certified on PC",
  "",
  "## Donor generic ramdisk build.prop values requiring review",
  *["- "+x for x in pinfo[:35]],
  "",
  "No real device interaction, OEM signing, verification disabling, runtime validation, or destructive partition changes."
 ]
 MD.write_text("\n".join(md)+"\n",encoding="utf8")
 print(json.dumps({"status":payload["status"],"cpioEntries":len(entries),
  "stockOemAvbValid":True,"labAvbTrusted":False,
  "donorPropertyLines":len(pinfo)},indent=2))

if __name__=="__main__":main()
