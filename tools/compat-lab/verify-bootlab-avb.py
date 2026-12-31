#!/usr/bin/env python3
"""Independent read-only salted AVB boot descriptor verification.

This does not alter verification flags, keys, vbmeta, images or the phone.
"""
import hashlib, json, re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"work/munch/munch_images_OS1.0.15.0.ULMCNXM_14.0/images/boot.img"
LAB=ROOT/"work/compat-lab/bootlab-v1/out/boot-kernel-v2-PC-LAB-NOT-FLASH.img"
STOCK_AVB=ROOT/"logs/compat-lab/avb/stock-vbmeta.txt"
LAB_REPORT=ROOT/"work/compat-lab/bootlab-v1/out/boot-v2-structural-report.json"
OUT=ROOT/"logs/compat-lab/bootlab-avb-validation-v1.json"
MD=ROOT/"logs/compat-lab/bootlab-avb-validation-v1.md"

def require(condition,message):
    if not condition:raise RuntimeError(message)

def boot_salted_hash(file,salt,length):
    h=hashlib.sha256()
    h.update(bytes.fromhex(salt))
    with file.open("rb") as f:
        left=length
        while left:
            part=f.read(min(left,4*1024*1024))
            require(part,"Truncated partition")
            h.update(part)
            left-=len(part)
    return h.hexdigest()

def sha(file):
    h=hashlib.sha256()
    with file.open("rb") as f:
        while part:=f.read(4*1024*1024):h.update(part)
    return h.hexdigest()

def main():
    for f in (SOURCE,LAB,STOCK_AVB,LAB_REPORT):
        require(f.exists(),f"Missing input {f}")
    require(not OUT.exists() and not MD.exists(),"Refuse overwrite")
    text=STOCK_AVB.read_text(encoding="utf8")
    require("Flags:                    0" in text,"Original AVB verification flags not zero")
    pattern=r"Hash descriptor:\s+Image Size:\s+(\d+) bytes\s+Hash Algorithm:\s+sha256\s+Partition Name:\s+boot\s+Salt:\s+([0-9a-f]+)\s+Digest:\s+([0-9a-f]+)"
    entries=re.findall(pattern,text,re.I)
    require(len(entries)==1,f"Expected exactly one stock vbmeta boot hash descriptor: {entries}")
    length,salt,digest=entries[0]
    length=int(length)
    require(length==69308416,"Unexpected stock boot signed payload length")
    actual=boot_salted_hash(SOURCE,salt,length)
    require(actual.lower()==digest.lower(),"Original stock vbmeta boot hash unexpectedly invalid")
    report=json.loads(LAB_REPORT.read_text(encoding="utf8"))
    require(report["status"]=="NON_FLASHABLE_ANDROID_BOOT_V3_KERNEL_SWAP_PC_LAB"
       and report["originalAVBVerifiedPayloadBytes"]==length
       and report["trialImageSha256"]==sha(LAB)
       and not report["flashable"],"Trial lab provenance changed")
    lab_same_size=boot_salted_hash(LAB,salt,length)
    require(lab_same_size!=digest.lower(),"Trial boot unexpectedly retains OEM boot digest")
    lab_entire=boot_salted_hash(LAB,salt,LAB.stat().st_size)
    require(LAB.stat().st_size!=length,"Trial image must differ in length")
    out={
      "status":"STOCK_AVB_AUTHENTIC_LAB_BOOT_MISMATCH_NOT_FLASHABLE",
      "sourceOriginalBootSize":SOURCE.stat().st_size,
      "originalBootSha256":sha(SOURCE),
      "stockVbmetaFlags":0,
      "stockVbmetaBootDescriptorImageSize":length,
      "originalStockBootSaltedDigestExpected":digest.lower(),
      "originalStockBootSaltedDigestActual":actual.lower(),
      "originalStockBootDescriptorMatches":True,
      "stockAvbBootSalt":salt.lower(),
      "trialBootBytes":LAB.stat().st_size,
      "trialBootSha256":sha(LAB),
      "trialBootSameLengthSaltedDigest":lab_same_size,
      "trialBootEntireLengthSaltedDigest":lab_entire,
      "originalVbmetaWouldAuthenticateTrialBoot":False,
      "stockOEMAVBSigningKeyAvailable":False,
      "noVerificationDisablingPerformed":True,
      "noKeysOrVbmetaWritten":True,
      "notFlashable":True,"phoneModified":False,
      "conclusions":[
        "Stock vbmeta boot descriptor SHA256(salt||boot_image_data) validated against real untouched original image",
        "New PC-only boot payload has changed length and digest; cannot be trusted by stock vbmeta flags=0",
        "No OEM private key was extracted or forged; no AVB disable flag changed",
        "Even with a trusted image, original Android14 ramdisk, 4.19.157 modules, Android17 runtime and DTBO need separate validation"
      ]}
    OUT.write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    lines=[
      "# Independent original AVB vs PC-only trial boot verification",
      "",
      "**Status: stock verified; trial image deliberately NOT FLASHABLE and NOT OEM trusted.**",
      "",
      "- Original stock boot vbmeta descriptor size: "+str(length),
      "- Original vendor-signed salted boot digest: "+digest.lower(),
      "- Independent original boot digest: "+actual.lower()+" — MATCH",
      "- Trial image length: "+str(LAB.stat().st_size)+" — differs from stock descriptor",
      "- Trial digest at original signed length: "+lab_same_size+" — MISMATCH expected",
      "- Trial digest at trial length: "+lab_entire+" — NO OEM SIGNATURE",
      "- AVB stock flags remain 0; no vbmeta bytes changed and no bypass supplied.",
      "",
      "This validation is offline data-integrity evidence only. The lab image cannot boot under the existing stock verification chain and must not be flashed.",
      ""]
    MD.write_text("\n".join(lines),encoding="utf8")
    print(json.dumps({"status":out["status"],"stockMatches":True,"trialTrusted":False,
      "trialLength":out["trialBootBytes"],"report":str(OUT.relative_to(ROOT))},indent=2))

if __name__=="__main__":main()
