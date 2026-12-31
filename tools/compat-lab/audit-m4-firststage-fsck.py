#!/usr/bin/env python3
"""Source-only first-stage filesystem check / ext4 tool provenance audit for M4.

Reads original stock munch boot+vendor_boot and original verified Android17
init_boot. Runs readelf ONLY (no executing extracted binaries) on RAMdisk
stock e2fsck from volatile /tmp and donor A17 e2fsck on read-only mount.
No ROM/DTBO/phone/security changes.
"""
import hashlib,json,re,runpy,subprocess,struct,tempfile
from pathlib import Path

ROOT=Path("/src")
OUT=Path("/out")
FSTAB=ROOT/"logs/vintf/unpacked/munch-vendor/etc/fstab.qcom"
STOCK=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images"
M3=ROOT/"work/compat-lab/firststage-m3/out/boot-v3-A17-with-munch-GSI-PUBKEYS-PC-NOT-FLASH.img"
M3_REPORT=ROOT/"work/compat-lab/firststage-m3/out/m3-gsi-public-key-boot-research-v1.json"
DONOR=ROOT/"work/compat-lab/donor-system-full/system"
DONOR_INIT=ROOT/"work/compat-lab/firststage-m2/sources/init_boot.img"
SRC=ROOT/"logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json"
R=OUT/"m4-firststage-fsck-provenance-v1.json"
MD=OUT/"m4-firststage-fsck-provenance-v1.md"

def check(v,msg):
 if not v: raise RuntimeError(msg)
def digest(blob):return hashlib.sha256(blob).hexdigest()
def file_hash(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  while b:=f.read(4*1024*1024):h.update(b)
 return h.hexdigest()

def readelf(file):
 run=subprocess.run(["readelf","-h","-d",str(file)],capture_output=True,text=True,timeout=25)
 check(run.returncode==0,"readelf failed "+str(file)+": "+run.stderr[:600])
 text=run.stdout
 machine=re.search(r"(?m)^\s*Machine:\s*(.+)$",text)
 klass=re.search(r"(?m)^\s*Class:\s*(\S+)",text)
 needed=re.findall(r"\(NEEDED\)\s+Shared library:\s+\[([^\]]+)\]",text)
 interpreter=re.findall(r"Requesting program interpreter: ([^\]]+)",text)
 check(machine and klass,"Unable to read ELF header "+str(file))
 return {"ELFClass":klass.group(1),"machine":machine.group(1).strip(),
         "neededLibraries":needed,"neededCount":len(needed),
         "dynamicLoader":interpreter}

def parse_fstab(blob,label):
 text=blob.decode("utf8","replace")
 rows=[]
 for num,line in enumerate(text.splitlines(),1):
  s=line.strip()
  if not s or s.startswith("#"):continue
  columns=s.split()
  if len(columns)<5:continue
  dev,mount,fs,opts,fsMgrFlags=columns[:5]
  flags=fsMgrFlags.split(",")
  rows.append({"line":num,"device":dev,"mount":mount,
               "fs":fs,"mountFlags":opts,"fsMgrFlags":fsMgrFlags,
               "firstStage":("first_stage_mount" in flags),
               "check":("check" in flags)})
 check(rows,"No fstab rows "+label)
 return rows

def main():
 for x in (STOCK/"boot.img",STOCK/"vendor_boot.img",FSTAB,DONOR/"bin/e2fsck",
           DONOR_INIT,M3,M3_REPORT,SRC):
  check(x.is_file(),"Missing source "+str(x))
 check(not R.exists() and not MD.exists(),"Refuse overwrite M4 fsck reports")
 src=json.loads(SRC.read_text("utf8"))
 m3=json.loads(M3_REPORT.read_text("utf8"))
 check(src["status"]=="READ_ONLY_M2_FIRST_STAGE_BOOT_LAYOUT_AUDIT_BLOCKED"
   and file_hash(M3)==m3["outputSha256"]
   and m3["flashable"]==False
   and file_hash(STOCK/"boot.img")==src["imageDetails"]["stock_boot"]["sourceSha256"]
   and file_hash(STOCK/"vendor_boot.img")==src["imageDetails"]["stock_vendor_boot"]["sourceSha256"],
   "Unexpected source hashes")
 reader=runpy.run_path(str(ROOT/"tools/compat-lab/audit-firststage-m2.py"))
 def cpio_of(name,img,is_vendor):
  hdr,chunks=reader["boot_info"](name,img,is_vendor)
  check(len(chunks)==1,"Expected exactly one ramdisk fragment for "+name)
  raw,comp=reader["decompress"](chunks[0][1],name)
  entries,files=reader["parse_newc"](raw,name)
  return hdr,entries,files,comp
 _,stockEntries,stockFiles,stockCodec=cpio_of("stock_boot",STOCK/"boot.img",False)
 _,vbootEntries,vbootFiles,vbootCodec=cpio_of("stock_vendor_boot",STOCK/"vendor_boot.img",True)
 _,m3Entries,m3Files,m3Codec=cpio_of("m3_hybrid_boot",M3,False)
 _,initEntries,initFiles,initCodec=cpio_of("donor_init_boot",DONOR_INIT,False)
 activePath="first_stage_ramdisk/fstab.qcom"
 check(activePath in vbootFiles,"Original vendor_boot has no target active fstab")
 originalVendorBootFstab=vbootFiles[activePath]
 extractedVendorFstab=FSTAB.read_bytes()
 vendorBootIsSameAsPartition=originalVendorBootFstab==extractedVendorFstab
 fst1=parse_fstab(originalVendorBootFstab,"vendor_boot")
 fst2=parse_fstab(extractedVendorFstab,"vendor_partition")
 activeMeta=[x for x in fst1 if x["mount"]=="/metadata" and x["firstStage"]]
 check(len(activeMeta)==1 and activeMeta[0]["fs"]=="ext4" and activeMeta[0]["check"],
       "Original first-stage metadata fsck condition unexpected")
 e2path="first_stage_ramdisk/system/bin/e2fsck"
 check(e2path in stockFiles and e2path not in m3Files and e2path not in initFiles,
       "Stock ramdisk e2fsck lost or M3 unexpectedly includes old binary")
 check(len(stockFiles[e2path])==1102712,"Stock e2fsck original bytes changed")
 neededRepo={}
 with tempfile.TemporaryDirectory(prefix="m4-firststage-fsck-",dir="/tmp") as temp:
  path=Path(temp)/"stock-e2fsck-ELF-only"
  path.write_bytes(stockFiles[e2path])
  stockELF=readelf(path)
  path.unlink()
 donorELF=readelf(DONOR/"bin/e2fsck")
 check("AArch64" in donorELF["machine"] and "AArch64" in stockELF["machine"],
       "Unexpected ELF machine in original e2fsck binaries")
 for name in donorELF["neededLibraries"]:
  f=DONOR/"lib64"/name
  neededRepo[name]={"foundInDonorSystemLib64":f.is_file(),
                    "donorSystemLibrarySha256":file_hash(f) if f.is_file() else None,
                    "mayBeProvidedByAnAPEX":not f.is_file()}
 stockInfo=next(x for x in stockEntries if x["path"]==e2path)
 check(digest(stockFiles[e2path])==stockInfo["sha256"],"Original binary manifest SHA mismatch")
 result={
  "status":"M4_FIRST_STAGE_METADATA_EXT4_FSCK_RUNTIME_PATH_UNKNOWN",
  "vendorBootOriginalSha256":file_hash(STOCK/"vendor_boot.img"),
  "vendorBootFstabSha256":digest(originalVendorBootFstab),
  "vendorPartitionFstabSha256":digest(extractedVendorFstab),
  "vendorBootAndPartitionFstabsIdentical":vendorBootIsSameAsPartition,
  "vendorBootFirstStageMountRows":sum(x["firstStage"] for x in fst1),
  "vendorPartitionFirstStageMountRows":sum(x["firstStage"] for x in fst2),
  "metadataFirstStageCheck":activeMeta[0],
  "metadataCheckDependencyIsPresent":True,
  "stockBootFstabE2fsckInRamdisk":True,
  "stockBootE2fsckSha256":digest(stockFiles[e2path]),
  "stockBootE2fsckBytes":len(stockFiles[e2path]),
  "stockBootE2fsckELF":stockELF,
  "m3A17GenericInitE2fsckPresent":False,
  "donorAndroid17InitBootE2fsckPresent":False,
  "donorAndroid17SystemE2fsckSha256":file_hash(DONOR/"bin/e2fsck"),
  "donorAndroid17SystemE2fsckBytes":(DONOR/"bin/e2fsck").stat().st_size,
  "donorAndroid17SystemE2fsckELF":donorELF,
  "donorAndroid17E2fsckNeededLocationHints":neededRepo,
  "originalStockBootE2fsckExecuted":False,
  "donorAndroid17E2fsckExecuted":False,
  "postSystemMountMayMakeSystemToolAvailable":True,
  "actualFirstStageFsckToolResolutionAndOrderUnknown":True,
  "firstStageBootValidated":False,
  "sourceVendorBootAndFstabChanged":False,
  "notFlashable":True,
  "notes":[
   "The actual stock vendor_boot first_stage_ramdisk/fstab.qcom has /metadata ext4 wait,check,formattable,wrappedkey,first_stage_mount and is the first-stage source of truth.",
   "Stock boot generic ramdisk embeds first_stage_ramdisk/system/bin/e2fsck. M3 A17 generic CPIO does not embed it.",
   "Donor Android17 system/bin/e2fsck exists but has dynamic linker dependencies, may require mounted /system/APEX before use. CPIO absence does NOT establish boot failure.",
   "Do not transplant stock A14 e2fsck or donor dynamic binary into M3 generic ramdisk before verifying Android17 init/fs_mgr executable path and actual linker namespaces.",
   "No filesystem check was actually run; running e2fsck on userdata or metadata is not authorized."
  ]}
 R.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
 lines=[
  "# M4 first-stage ext4 /metadata fsck and e2fsck ELF source audit",
  "",
  "**Source inspection ONLY. No fsck executed, no device or partition changed.**",
  "",
  "- Actual K40S vendor_boot first-stage fstab SHA256: "+result["vendorBootFstabSha256"],
  "- Original vendor_boot and vendor partition fstab byte-identical: "+str(vendorBootIsSameAsPartition),
  "- /metadata: "+activeMeta[0]["fsMgrFlags"],
  "- Stock ramdisk e2fsck: "+str(len(stockFiles[e2path]))+" bytes, SHA256 "+result["stockBootE2fsckSha256"],
  "- Donor Android17 generic init_boot and M3 ramdisk: NO first_stage_ramdisk/system/bin/e2fsck",
  "- Donor Android17 system/bin/e2fsck: "+str(result["donorAndroid17SystemE2fsckBytes"])+" bytes, needs "+str(donorELF["neededCount"])+" shared libraries.",
  "- Dynamic libraries in donor ELF: "+", ".join(donorELF["neededLibraries"]),
  "",
  "## Why this remains unverified",
  *["- "+x for x in result["notes"]],
  "",
  "A17 first-stage filesystem behavior and mounting order must be confirmed before any restoration; old e2fsck should not be injected into ROM from Android14 blindly."
 ]
 MD.write_text("\n".join(lines)+"\n",encoding="utf8")
 print(json.dumps({"status":result["status"],"targetFsckRequired":True,
   "stockStandaloneE2fsckNeeded":stockELF["neededCount"],
   "donorSystemE2fsckNeeded":donorELF["neededCount"],
   "vendorBootAndVendorFstabMatch":vendorBootIsSameAsPartition},indent=2),flush=True)

if __name__=="__main__":main()
