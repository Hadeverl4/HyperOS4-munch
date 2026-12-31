#!/usr/bin/env python3
"""Original munch stock vendor_a EROFS APK inventory; ephemeral read-only extraction only."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile
ROOT=Path("/src")
OUT=Path("/out")
IMG=ROOT/"work/munch/partitions/vendor_a.img"
ODM=ROOT/"work/compat-lab/stock-odm-full"
def need(x,s):
    if not x:raise RuntimeError(s)
def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def inspect_apk(apk,root,label):
    p=subprocess.run(["aapt","dump","badging",str(apk)],capture_output=True,timeout=45)
    xml=p.stdout.decode("utf-8","replace")
    match=re.search(r"^package: name='([^']+)'",xml,re.M)
    status="aapt1" if match else "unparsed"
    if not match:
        p2=subprocess.run(["aapt2","dump","xmltree",str(apk),"--file","AndroidManifest.xml"],capture_output=True,timeout=60)
        xml=p2.stdout.decode("utf-8","replace")
        match=re.search(r'^\s*A: package="([^"]+)"',xml,re.M)
        if match:status="aapt2"
    return {"source":label+"/"+str(apk.relative_to(root)),
            "bytes":apk.stat().st_size,"sha256":digest(apk),
            "package":match.group(1) if match else None,"parseMethod":status}
def main():
    need(IMG.is_file(),"Missing verified original munch vendor_a.img")
    records=[]
    with tempfile.TemporaryDirectory(prefix="munch-vendor-apk-audit-") as td:
        extracted=Path(td)/"vendor"
        extracted.mkdir()
        r=subprocess.run(["fsck.erofs","--extract="+str(extracted),str(IMG)],
                        capture_output=True,timeout=400)
        need(r.returncode==0,"EROFS extract failure "+r.stderr.decode("utf-8","replace")[-600:])
        matches=sorted(extracted.rglob("*.apk"))
        print("EXTRACTED_VENDOR_APKS",len(matches),flush=True)
        for f in matches:
            records.append(inspect_apk(f,extracted,"stock-vendor"))
            print("APP",records[-1]["source"],records[-1]["package"],flush=True)
    odm=[]
    need(ODM.is_dir(),"Missing previously-verified stock ODM")
    for f in sorted(ODM.rglob("*.apk")):
        odm.append(inspect_apk(f,ODM,"stock-odm"))
    data={"status":"STOCK_VENDOR_APK_SOURCE_AUDIT_ONLY_NOT_ROM_CHECK",
          "sourceImage":"work/munch/partitions/vendor_a.img",
          "sourceImageSha256":digest(IMG),
          "fsckErofsExtractExit":0,"vendorApks":records,"odmApks":odm,
          "originalImageModified":False,"deviceModified":False,
          "notFlashable":True}
    lines=["# Original munch vendor/odm APK source audit","",
      "Original verified vendor_a.img, fsck.erofs --extract in ephemeral Docker; source mounted read-only, no images modified.","",
      "Vendor APKs: "+str(len(records))+"; original ODM APKs: "+str(len(odm))+".","",
      "| Source | Real package | SHA256 |","|---|---|---|"]
    for x in records+odm:
        lines.append("| "+x["source"]+" | "+str(x["package"] or "UNRESOLVED")+" | "+x["sha256"]+" |")
    lines+=["","Vendor and ODM are stock Android14 munch, not the donor Android17 framework. Their APKs cannot be removed or substituted without a device-specific compatibility review.","",
       "No device, bootloader, system image, stock vendor image or underlying firmware modified.",""]
    md="\n".join(lines)
    j=OUT/"stock-vendor-apk-audit-v1.json"
    m=OUT/"stock-vendor-apk-audit-v1.md"
    if "--verify" in sys.argv:
        need(json.loads(j.read_text(encoding="utf-8"))==data,"JSON report differs")
        need(m.read_text(encoding="utf-8")==md,"Markdown differs")
        print("PASS original vendor repeat SHA256 audit",len(records),flush=True)
    else:
        need(not j.exists() and not m.exists(),"Refuse overwrite")
        with j.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2);f.write("\n")
        with m.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED vendor APK report",len(records),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
