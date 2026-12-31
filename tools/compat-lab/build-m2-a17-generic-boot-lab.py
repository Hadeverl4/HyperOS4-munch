#!/usr/bin/env python3
"""PC-only Android boot v3 experiment: trial munch kernel + donor A17 generic init CPIO.

Purpose: check structural placement for A17 generic first-stage ramdisk on
munch's boot-v3 topology while deliberately retaining munch stock vendor_boot
and target fstab. NOT A FLASHABLE IMAGE. DO NOT BOOT ON DEVICE.
No original bytes, vbmeta, AVB flags, DTB, init scripts, or phone are modified.
"""
import gzip,hashlib,json,runpy,struct
from pathlib import Path

ROOT=Path("/src")
OUT=Path("/out")
BOOT=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img"
VBOOT=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/vendor_boot.img"
DINIT=ROOT/"work/compat-lab/firststage-m2/sources/init_boot.img"
KERNEL=ROOT/"work/compat-lab/kernel-build-v2/Image"
PRE=ROOT/"logs/compat-lab/firststage-ramdisk-a17-vs-munch-v1.json"
FSTAB=ROOT/"logs/compat-lab/m2-firststage-mount-compat-v1.json"
M1=ROOT/"work/compat-lab/bootlab-v1/out/boot-v2-structural-report.json"
OUTPUT=OUT/"boot-v3-A17-generic-init-PC-LAB-NOT-FLASH.img"
REPORT=OUT/"boot-v3-A17-generic-init-lab-report.json"
MD=OUT/"boot-v3-A17-generic-init-lab.md"
SHA_KERNEL="3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5"
SHA_DINIT="f98792f1e95354e81528a6a51d8195762cb8336ea14991e22a82b375260a5749"

def require(value,msg):
 if not value:raise RuntimeError(msg)

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha_file(file):
 h=hashlib.sha256()
 with file.open("rb") as f:
  while b:=f.read(4194304):h.update(b)
 return h.hexdigest()
def aligned(n):return ((n+4095)//4096)*4096

def main():
 require(OUT.is_dir() and not OUTPUT.exists() and not REPORT.exists() and not MD.exists(),"Refuse overwrite")
 for f in (BOOT,VBOOT,DINIT,KERNEL,PRE,FSTAB,M1):require(f.is_file(),f"Missing {f}")
 for f,expected in ((DINIT,SHA_DINIT),(KERNEL,SHA_KERNEL)):require(sha_file(f)==expected,"Source hash unexpected")
 pre=json.loads(PRE.read_text("utf8"))
 cmp=json.loads(FSTAB.read_text("utf8"))
 m1=json.loads(M1.read_text("utf8"))
 require(pre["status"]=="READ_ONLY_M2_FIRST_STAGE_BOOT_LAYOUT_AUDIT_BLOCKED" and
         cmp["status"]=="READ_ONLY_FIRST_STAGE_FSTAB_INCOMPATIBLE_NO_TRANSPLANT",
         "M2 first-stage source evidence changed")
 require(m1["originalRamdiskBytes"]==18670984 and m1["originalBootHeaderAndRamdiskPreservedExceptKernelSize"],
         "M1 source stock boot not accepted")
 require(sha_file(VBOOT)==m1["companionStockPartitions"]["vendorBoot"]["sha256"],
         "Original munch vendor boot source changed")
 require(sha_file(BOOT)==m1["originalBootSha256"],"Original munch boot source changed")
 donor=pre["imageDetails"]["donor_init_boot"]
 require(donor["sourceSha256"]==SHA_DINIT and donor["bootHeaderVersion"]==4
         and donor["ramdiskBytes"]==2588339,"Donor init_boot source geometry unexpected")
 with DINIT.open("rb") as f:
  header=f.read(4096);f.seek(4096)
  src=f.read(donor["ramdiskBytes"])
 require(header[:8]==b"ANDROID!" and struct.unpack_from("<I",header,40)[0]==4
         and len(src)==2588339 and src[:4]==b"\x02\x21\x4c\x18",
         "Invalid original Android17 init_boot data")
 audit=runpy.run_path(str(ROOT/"tools/compat-lab/audit-firststage-m2.py"))
 raw,compression=audit["decompress"](src,"donor_initboot")
 entries,files=audit["parse_newc"](raw,"donor_init_boot")
 require(len(entries)==24,"Original donor generic cpio entry count unexpected")
 init=next((x for x in entries if x["path"]=="init"),None)
 require(init and init["kind"]=="file" and init["bytes"]==2812384
         and init["sha256"]=="909fde50583983d7298133d1d2259406fe2061ffc61b9f308df74be708fbe4fc",
         "Android17 first-stage init ELF original identity changed")
 names=[x["path"] for x in entries]
 require(not any("fstab" in n or "dtb" in n or "vendor/etc" in n for n in names),
         "Generic init_boot unexpectedly contains hardware-specific files")
 require("system/etc/ramdisk/build.prop" in names,"Missing donor generic ramdisk properties to review")
 donor_gzip=gzip.compress(raw,compresslevel=9,mtime=0)
 require(gzip.decompress(donor_gzip)==raw,"Donor generic cpio re-compression failed")
 with BOOT.open("rb") as f:boot_header=f.read(4096)
 require(boot_header[:8]==b"ANDROID!" and struct.unpack_from("<I",boot_header,40)[0]==3
         and struct.unpack_from("<I",boot_header,20)[0]==1580,"Stock boot v3 changed")
 kernel=KERNEL.read_bytes()
 require(len(kernel)==53534736 and sha_bytes(kernel)==SHA_KERNEL,"Kernel v2 source mismatch")
 new_header=bytearray(boot_header)
 struct.pack_into("<I",new_header,8,len(kernel))
 struct.pack_into("<I",new_header,12,len(donor_gzip))
 byte_changes=[i for i,(a,b) in enumerate(zip(boot_header,new_header)) if a!=b]
 require(byte_changes and all(i in range(8,16) for i in byte_changes),
         "Unexpected boot header changes (should be size fields only)")
 with OUTPUT.open("xb") as f:
  f.write(new_header)
  f.write(kernel)
  f.write(b"\0"*(aligned(len(kernel))-len(kernel)))
  f.write(donor_gzip)
  f.write(b"\0"*(aligned(len(donor_gzip))-len(donor_gzip)))
 expected_len=4096+aligned(len(kernel))+aligned(len(donor_gzip))
 require(OUTPUT.stat().st_size==expected_len and expected_len<134217728,
         "Boot lab unexpected size")
 with OUTPUT.open("rb") as f:
  copy_head=f.read(4096)
  k=f.read(len(kernel))
  f.seek(4096+aligned(len(kernel)));gz=f.read(len(donor_gzip))
 require(copy_head==new_header and sha_bytes(k)==SHA_KERNEL
         and gzip.decompress(gz)==raw,"Boot hybrid independent byte-offset roundtrip mismatch")
 require(sha_file(VBOOT)==m1["companionStockPartitions"]["vendorBoot"]["sha256"],
         "Stock vendor_boot drift after lab output")
 r={
  "status":"M2_PC_ONLY_A17_GENERIC_INIT_IN_MUNCH_BOOT_V3_NOT_FLASHABLE",
  "originalMunchBootSha256":m1["originalBootSha256"],
  "originalMunchVendorBootSha256":sha_file(VBOOT),
  "retainedMunchVendorBootUnchanged":True,
  "retainedMunchFstabUnchanged":True,
  "donorInitBootSha256":SHA_DINIT,
  "donorRamdiskCompression":compression,
  "donorRawCpioBytes":len(raw),
  "donorCpioSha256":sha_bytes(raw),
  "donorCpioEntries":len(entries),
  "donorFirstStageInitElfSha256":init["sha256"],
  "donorRamdiskBuildPropRequiresMunchAdaptation":True,
  "newRamdiskCompression":"gzip (boot v3 compatible)",
  "newRamdiskCompressedBytes":len(donor_gzip),
  "newRamdiskCompressedSha256":sha_bytes(donor_gzip),
  "trialKernelSha256":SHA_KERNEL,"trialKernelBytes":len(kernel),
  "outputSha256":sha_file(OUTPUT),"outputBytes":expected_len,
  "outputPath":"work/compat-lab/firststage-m2/out/"+OUTPUT.name,
  "headerVersion":3,"modifiedHeaderBytes":byte_changes,
  "newAVBFooter":False,"signedByOEM":False,"stockAvbTrust":False,
  "firstStageInitActuallyBooted":False,"firstStageMountsValidatedOnDevice":False,
  "selinuxHardwareRuntimeValidated":False,
  "noDeviceAction":True,"notFlashable":True,
  "blockers":[
   "Stock vbmeta authenticates original boot, not this changed kernel/ramdisk",
   "Donor first-stage init is Xiaomi17 Android17 generic binary; original build.prop and mode must be adapted and validated for munch",
   "A17 first-stage SELinux/fstab/vendor_boot runtime is unverified",
   "Stock munch vendor_boot and original fstab are deliberately retained, but ABI/boot protocol and init compatibility are not proven",
   "Kernel 4.19.325 versus stock vendor .ko 4.19.157, audio/charger/DTBO remain unsafe without testing"
  ]
 }
 REPORT.write_text(json.dumps(r,indent=2)+"\n",encoding="utf8")
 md=[
  "# M2 research boot v3: Xiaomi17 Android17 generic init CPIO + munch kernel v2",
  "",
  "**PC-ONLY, NOT FOR FLASH, NO OEM AVB SIGNATURE OR DEVICE TEST.**",
  "",
  "- Target stock boot header v3 retained; only kernel_size / ramdisk_size changed.",
  "- Experimental kernel SHA256 "+SHA_KERNEL,
  "- Android17 generic init_boot LZ4 CPIO decompressed and recompressed to deterministic gzip without changing CPIO files.",
  f"- Donor raw CPIO: {len(raw)} bytes, 24 entries, SHA256 {sha_bytes(raw)}",
  f"- Trial gzip ramdisk: {len(donor_gzip)} bytes, SHA256 {sha_bytes(donor_gzip)}",
  f"- Trial boot research image: {expected_len} bytes, SHA256 {r['outputSha256']}",
  "- Munch original vendor_boot and AVB fstab unchanged. Donor pudding hardware-specific vendor_boot and DTB not copied.",
  "",
  "## Why it is not safe to boot",
  *["- "+x for x in r["blockers"]],
  "",
  "This proves structural placement and byte-accurate ramdisk repacking ONLY."
 ]
 MD.write_text("\n".join(md)+"\n",encoding="utf8")
 print(json.dumps({"status":r["status"],"bytes":expected_len,
                   "ramdiskBytes":len(donor_gzip),"cpioEntries":24,
                   "sha256":r["outputSha256"]},indent=2))
if __name__=="__main__":main()
