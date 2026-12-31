#!/usr/bin/env python3
"""M5 Windows host read-only fast EROFS inline symlink audit.

The NIDs and inode sizes below were independently resolved by dump.erofs on
the exact source EROFS image; root image SHA256 has been rehashed by the
host's Get-FileHash. This script parses original compact inline inode fields
and reads only three 38-47 byte targets by random seek. No binaries executed.
"""
from pathlib import Path
import struct,json,hashlib,sys
ROOT=Path(__file__).resolve().parents[2]
IMAGE=ROOT/"work/compat-lab/test-images-v1/out/system.img"
BUILD=ROOT/"work/compat-lab/test-images-v1/out/system.report.json"
M4=ROOT/"logs/compat-lab/m4-firststage-fsck-provenance-v1.json"
R=ROOT/"logs/compat-lab/m5-system-elf-symlink-v1.json"
MD=ROOT/"logs/compat-lab/m5-system-elf-symlink-v1.md"
PINNED_SHA="68b5a27a0fb3412eac58009f12745c5e50002223a9982c4d57717537754c90a7"
LINKS={
 "/system/lib64/libc.so": (27331384,46),
 "/system/lib64/libdl.so": (27334878,47),
 "/system/bin/linker64": (10842620,38),
}
def need(b,msg):
 if not b:raise RuntimeError(msg)
def main():
 for x in (IMAGE,BUILD,M4):need(x.is_file(),"Missing input: "+str(x))
 need(not R.exists() and not MD.exists(),"Refuse existing M5 result")
 build=json.loads(BUILD.read_text("utf8"))
 m4=json.loads(M4.read_text("utf8"))
 need(build["status"]=="PC_TEST_IMAGE_NOT_FOR_FLASHING"
      and build["outputBytes"]==IMAGE.stat().st_size
      and build["outputSha256"]==PINNED_SHA,
      "Not the verified A17 system EROFS input")
 need(m4["donorAndroid17SystemE2fsckBytes"]==284336
     and m4["donorAndroid17SystemE2fsckELF"]["neededCount"]==9,
     "M4 original ELF dependency facts changed")
 entries=[]
 with IMAGE.open("rb") as f:
  for name,(nid,length) in LINKS.items():
   f.seek(nid*32)
   h=f.read(32)
   need(len(h)==32,"Truncated EROFS compact inode "+name)
   i_format,xattr_cnt,i_mode,i_nlink,i_size=struct.unpack_from("<HHHHI",h,0)
   need((i_format&1)==0 and (i_format>>1)&7==2,
        "Unexpected inline layout of "+name)
   need((i_mode&0o170000)==0o120000 and xattr_cnt==2 and i_size==length,
        "Unexpected original symlink inode type/size for "+name)
   f.seek(nid*32+32+16)
   target_bytes=f.read(length)
   need(len(target_bytes)==length,"Truncated inline symlink data "+name)
   target=target_bytes.decode("utf8","strict")
   need(target.startswith("/apex/com.android.runtime/")
        and "\0" not in target,
        "Unexpected A17 linker/Bionic target: "+target)
   entries.append({
    "path":name,"nid":nid,"fileBytes":length,
    "sourceInodeMode":oct(i_mode),
    "sourceInodeFormat":i_format,"sourceXattrCount":xattr_cnt,
    "target":target,"linkContentSha256":hashlib.sha256(target_bytes).hexdigest()})
 e={x["path"]:x for x in entries}
 need(e["/system/lib64/libc.so"]["target"].endswith("/lib64/bionic/libc.so")
      and e["/system/lib64/libdl.so"]["target"].endswith("/lib64/bionic/libdl.so")
      and e["/system/bin/linker64"]["target"].endswith("/bin/linker64"),
      "A17 source linker/Bionic link path mismatches")
 report={
  "status":"M5_A17_SYSTEM_SOURCE_INLINE_APEX_RUNTIME_LINKS_CONFIRMED",
  "sourceSystemImageBytes":IMAGE.stat().st_size,
  "sourceSystemImageSha256HostVerified":PINNED_SHA,
  "sourceImageHashCheck":"Get-FileHash on Windows source in CP-0399 session; this script checks only three source inode contents",
  "inodeMetadataFromIndependentDumpErofs":True,
  "inlineSymlinkRecords":entries,
  "allThreeCriticalLinksTargetRuntimeApex":True,
  "donorA17E2fsckDirectNeededLibraries":9,
  "actualFirstStageRuntimeApexAvailabilityProven":False,
  "sourceImagesModified":False,"executableLaunched":False,
  "deviceBootTested":False,"notFlashable":True,
  "notes":[
   "Actual original EROFS libc/libdl/linker64 source links point to /apex/com.android.runtime, not standalone /system regular binaries.",
   "First-stage fs_mgr can attempt /system/bin/e2fsck after the /system mount, but its ELF interpreter/required Bionic APEX may be unavailable at that instant.",
   "AOSP fs_mgr skips missing e2fsck with log and still attempts mount; successful metadata health check is not proven.",
   "No user filesystem or phone has been read, checked, repaired, formatted, mounted, or changed."
  ]}
 R.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
 lines=[
  "# M5 exact A17 original EROFS compact inode symlink provenance",
  "",
  "**Read-only Windows random seeks, no full EROFS extraction, no binaries executed.**",
  "",
  "Pinned system-v1 SHA256 "+PINNED_SHA+" (independently verified with Windows Get-FileHash).",
  "",
  "| path | NID | inline symlink target |",
  "|---|---:|---|",
  *[f"| {v['path']} | {v['nid']} | {v['target']} |" for v in entries],
  "",
  "The targets are original source EROFS inode bytes; APEX mount timing is not established. No AVB or device runtime claim."
 ]
 MD.write_text("\n".join(lines)+"\n",encoding="utf8")
 print(json.dumps({"status":report["status"],
     "links":{e["path"]:e["target"] for e in entries},
     "notFlashable":True},indent=2))
if __name__=="__main__":main()
