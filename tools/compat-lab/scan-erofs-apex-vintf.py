#!/usr/bin/env python3
"""Read-only follow-up to v1 source APEX scan for two original donor EROFS payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

SRC=Path("/src")
OUT=Path("/out")
V1=SRC/"logs/compat-lab/apex-vintf-payload-audit-v1.json"
STATUS="DONOR_EROFS_PAYLOAD_SOURCE_ONLY_NOT_ACTIVATED"

def require(x,m):
    if not x:raise RuntimeError(m)

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda:f.read(1048576),b""):h.update(part)
    return h.hexdigest()

def scan_item(item, scratch):
    source=SRC/item["source"]
    require(source.is_file(),"Source APEX missing")
    require(sha(source)==item["sourceSha256"],"Source SHA mutated "+str(source))
    require(item["payload"]["filesystem"]=="erofs" and item["status"]=="UNSCANNED_EROFS",
            "Only original EROFS audit omissions allowed")
    with zipfile.ZipFile(source) as z:
        require("apex_payload.img" in z.namelist(),"Expected direct payload")
        img=scratch/"payload.img"
        with z.open("apex_payload.img") as inp,img.open("xb") as out:
            shutil.copyfileobj(inp,out,1048576)
    require(img.stat().st_size==item["payload"]["bytes"],"EROFS image size mismatch")
    require(sha(img)==item["payload"]["sha256"],"EROFS image SHA mismatch")
    with img.open("rb") as f:
        f.seek(1024);magic=f.read(4)
    require(magic==b"\xe2\xe1\xf5\xe0","Expected genuine EROFS magic")
    root=scratch/"extracted"
    root.mkdir()
    run=subprocess.run(["fsck.erofs","--extract="+str(root),str(img)],
                       capture_output=True,timeout=240)
    require(run.returncode==0,"fsck.erofs failed: "+run.stderr.decode("utf-8","replace")[-700:])
    files=[p for p in root.rglob("*") if p.is_file() and not p.is_symlink()]
    vintf=root/"etc"/"vintf"
    fragments=[]
    if vintf.exists():
        require(vintf.is_dir(),"Unexpected etc/vintf path type")
        for f in sorted(vintf.rglob("*.xml")):
            require(f.resolve().is_relative_to(root.resolve()),"Escaping VINTF link")
            data=f.read_bytes()
            require(len(data)<=4*1024*1024,"Oversized XML")
            frag={"path":str(f.relative_to(root)).replace("\\","/"),
                  "sha256":hashlib.sha256(data).hexdigest(),
                  "bytes":len(data),
                  "schedulerMention":b"android.frameworks.schedulerservice" in data}
            try:
                frag["xmlRoot"]=ET.fromstring(data).tag
                frag["validXml"]=True
            except ET.ParseError:
                frag["xmlRoot"]=None
                frag["validXml"]=False
            fragments.append(frag)
    return {"source":item["source"],"name":item["package"],"sourceSha256":item["sourceSha256"],
            "payloadSha256":item["payload"]["sha256"],
            "originalErofsMagic":True,"fsckExtractExit":run.returncode,
            "extractedRegularFiles":len(files),"hasEtcVintf":vintf.exists(),"vintf":fragments,
            "vintfStatus":"FOUND_XML" if fragments else ("ETC_VINTF_NO_XML" if vintf.exists() else "NO_ETC_VINTF")}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--verify",action="store_true")
    args=ap.parse_args()
    v1=json.loads(V1.read_text(encoding="utf-8"))
    require(v1["totals"]["archives"]==73 and v1["totals"]["unscanned"]==2,
            "V1 scanner baseline changed")
    candidates=[x for group in v1["groups"].values() for x in group if x["status"]=="UNSCANNED_EROFS"]
    require(len(candidates)==2 and {x["package"] for x in candidates}==
            {"com.android.runtime.apex","com.android.virt.apex"},"Unexpected omitted set")
    records=[]
    for item in candidates:
        with tempfile.TemporaryDirectory(prefix="aosp-erofs-apex-") as td:
            r=scan_item(item,Path(td))
        records.append(r)
        print("EROFSAUDIT",r["name"],r["vintfStatus"],"files="+str(r["extractedRegularFiles"]),flush=True)
    out={"status":STATUS,"checkvintfExecuted":False,"apexdHostExecuted":False,
         "sourceMutation":False,"stagingMutation":False,
         "sourceV1":"logs/compat-lab/apex-vintf-payload-audit-v1.json",
         "groupsScanned":["donor-system"],"archives":records}
    md=["# Donor EROFS APEX VINTF inspection","",
        "Offline extracted payload only; not an APEX activation or Android 17 VINTF check.",""]
    for r in records:
        md.append("- "+r["name"]+": fsck.erofs --extract exit 0, "+str(r["extractedRegularFiles"])+
                  " regular files; "+r["vintfStatus"]+
                  "; "+str(len(r["vintf"]))+" VINTF XML; source SHA256 "+r["sourceSha256"])
        for frag in r["vintf"]:
            md.append("  - "+frag["path"]+" SHA256 "+frag["sha256"])
    md.extend(["","Only two omitted donor EROFS files were inspected here. Combined with the 71 ext4 results in V1, this completes the source-only 73-package system/system_ext APEX payload inventory.",
               "It cannot account for vendor/product APEX, OEM SKU variants, updated APEX overrides or dynamic apexd_host activation.",
               "No official checkvintf, source-policy CTS, HAL registration, linker, ROM build, or device operation was performed.",""])
    text="\n".join(md)
    jp=OUT/"apex-erofs-vintf-audit-v1.json"
    mp=OUT/"apex-erofs-vintf-audit-v1.md"
    if args.verify:
        require(json.loads(jp.read_text(encoding="utf-8"))==out,"Stored JSON differs")
        require(mp.read_text(encoding="utf-8")==text,"Stored report differs")
        print("PASS: source-only 2 EROFS payloads independently reverified",flush=True)
    else:
        require(not jp.exists() and not mp.exists(),"Refusing output overwrite")
        with jp.open("x",encoding="utf-8") as f:json.dump(out,f,indent=2);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(text)
        print("SAVED: source-only 2 EROFS payloads audit",flush=True)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL: "+str(e),file=sys.stderr,flush=True)
        sys.exit(1)
