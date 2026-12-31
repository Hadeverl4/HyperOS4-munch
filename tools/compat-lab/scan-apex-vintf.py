#!/usr/bin/env python3
"""Read-only source audit of 73 APEX payloads. No activation, mounting or ROM changes."""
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
INV=SRC/"logs/compat-lab/apex-odm-source-inventory.json"
STATUS="OFFLINE_APEX_PAYLOAD_VINTF_ONLY_NO_ACTIVATION"
LIMIT=768*1024*1024

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def hash_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for part in iter(lambda:f.read(1024*1024),b""):h.update(part)
    return h.hexdigest()

def write_member(z,n,dst):
    member=z.getinfo(n)
    need(member.file_size<=LIMIT,"Oversized APEX member: "+n)
    with z.open(member) as inp,dst.open("xb") as out:
        shutil.copyfileobj(inp,out,1024*1024)
    need(dst.stat().st_size==member.file_size,"Incomplete member: "+n)

def debugfs(image,arg):
    r=subprocess.run(["debugfs","-R",arg,str(image)],capture_output=True,timeout=35)
    error=r.stderr.decode("utf-8","replace")
    need(r.returncode==0 and "Filesystem not open" not in error,"debugfs failure: "+arg+" "+error[:250])
    return r.stdout,error

def directory(image,location):
    out,err=debugfs(image,"ls -p "+location)
    if "File not found by ext2_lookup" in err:return None
    need("ext2_lookup" not in err,"Unexpected debugfs failure at "+location+": "+err[:250])
    names=[]
    for line in out.decode("utf-8","replace").splitlines():
        if not line.startswith("/"):continue
        parts=line.split("/")
        need(len(parts)>=7,"Unexpected debugfs listing "+line[:120])
        name=parts[5]
        if name and name not in (".",".."): names.append(name)
    return sorted(set(names))

def inspect(record,im):
    root=directory(im,"/etc/vintf")
    if root is None:record["status"]="NO_ETC_VINTF";return
    paths=[("/etc/vintf/"+n) for n in root if n.endswith(".xml")]
    if "manifest" in root:
        manifest=directory(im,"/etc/vintf/manifest")
        need(manifest is not None,"Cannot inspect /etc/vintf/manifest")
        paths.extend("/etc/vintf/manifest/"+n for n in manifest if n.endswith(".xml"))
    record["status"]="FOUND_XML" if paths else "VINTF_DIRECTORY_NO_XML"
    for f in sorted(paths):
        data,err=debugfs(im,"cat "+f)
        need("File not found by ext2_lookup" not in err,"Listed XML missing: "+f)
        need(len(data)<4*1024*1024,"Unexpectedly large XML "+f)
        entry={"path":f,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
               "mentionsLegacyScheduler":b"android.frameworks.schedulerservice" in data}
        try:
            entry["rootTag"]=ET.fromstring(data).tag
            entry["validXml"]=True
        except ET.ParseError:
            entry["rootTag"]=None
            entry["validXml"]=False
        record["vintf"].append(entry)

def scan(a,temp):
    source=SRC/a["source"]
    need(source.is_file() and source.stat().st_size==a["bytes"],"Source size mismatch: "+str(source))
    need(hash_file(source)==a["sha256"],"Source SHA mismatch: "+str(source))
    record={"package":a["name"],"source":a["source"],"sourceSha256":a["sha256"],
            "payload":{},"status":None,"vintf":[]}
    with zipfile.ZipFile(source) as outer:
        if a["hasOriginalApex"]:
            inner_path=temp/"original.apex"
            write_member(outer,"original_apex",inner_path)
            inside=zipfile.ZipFile(inner_path)
        else:inside=outer
        try:
            image=temp/"payload.img"
            write_member(inside,"apex_payload.img",image)
            with image.open("rb") as f:
                f.seek(1024);h=f.read(64)
            kind=("ext4" if h[56:58]==b"\x53\xef" else
                  "erofs" if h[:4]==b"\xe2\xe1\xf5\xe0" else "unknown")
            record["payload"]={"sha256":hash_file(image),"bytes":image.stat().st_size,"filesystem":kind}
            if kind=="ext4":inspect(record,image)
            else:record["status"]="UNSCANNED_"+kind.upper()
        finally:
            if inside is not outer:inside.close()
    return record

def summarize(r):
    lines=["# APEX payload VINTF source-only audit","",
           "This does not test APEX activation, VINTF compatibility, bootability, linker ABI, or platform trust.","",
           "| Source | APEX payloads | With XML | XML files | No etc/vintf | Unscanned |",
           "|---|---:|---:|---:|---:|---:|"]
    totals={"archives":0,"xml":0,"withXml":0,"unscanned":0,"schedulerXmlMentions":0}
    discovered=[]
    for g,items in r["groups"].items():
        n=sum(len(a["vintf"])>0 for a in items)
        x=sum(len(a["vintf"]) for a in items)
        absent=sum(a["status"]=="NO_ETC_VINTF" for a in items)
        unscanned=sum(a["status"].startswith("UNSCANNED") for a in items)
        lines.append("| "+g+" | "+str(len(items))+" | "+str(n)+" | "+str(x)+" | "+str(absent)+" | "+str(unscanned)+" |")
        totals["archives"]+=len(items)
        totals["xml"]+=x
        totals["withXml"]+=n
        totals["unscanned"]+=unscanned
        for a in items:
            for frag in a["vintf"]:
                if frag["mentionsLegacyScheduler"]:totals["schedulerXmlMentions"]+=1
                discovered.append((g,a["package"],frag))
    r["totals"]=totals
    lines += ["","Source archives audited: "+str(totals["archives"])+
              "; XML files: "+str(totals["xml"])+
              "; unsupported/unscanned: "+str(totals["unscanned"])+".",
              "All input APEX SHA256, extracted payload SHA256 and discovered XML SHA256 are in the JSON report.",
              "Payloads are extracted only to ephemeral container disk; never installed, mounted or staged.",
              "","## Discovered XML fragments",""]
    if not discovered:lines.append("No VINTF XML found in scanned APEX payloads.")
    for g,package,frag in discovered:
        lines.append("- "+g+"/"+package+": "+frag["path"]+
                     " | XML valid="+str(frag["validXml"])+
                     " | schedulerMention="+str(frag["mentionsLegacyScheduler"])+
                     " | SHA256="+frag["sha256"])
    lines += ["","## Still unknown","",
        "Official AOSP checkvintf, apexd_host activation, dynamic OEM SKU, kernel runtime, HAL registration and SELinux CTS are not tested.",
        "Only donor/stock system and system_ext archives already inventoried are in scope; other partitions, updated APEX and runtime overrides not covered.",
        "Do not flash. No ROM artifact has been produced.",""]
    return "\n".join(lines)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--sample",help="Exact filename for a source-only test; no output reports")
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    inv=json.loads(INV.read_text(encoding="utf-8"))
    need(inv["totalApexArchives"]==73,"Archive provenance baseline changed")
    result={"status":STATUS,"checkvintfExecuted":False,"apexdHostExecuted":False,
            "deviceModified":False,"vintfStagingModified":False,
            "provenance":"logs/compat-lab/apex-odm-source-inventory.json","groups":{}}
    count=0
    for group,rows in inv["sources"].items():
        result["groups"][group]=[]
        for a in rows:
            if args.sample and a["name"]!=args.sample:continue
            with tempfile.TemporaryDirectory(prefix="apex-vintf-") as t:
                item=scan(a,Path(t))
            result["groups"][group].append(item)
            count+=1
            print("AUDIT",count,group+"/"+a["name"],item["payload"]["filesystem"],
                  item["status"],"xml="+str(len(item["vintf"])),flush=True)
    if args.sample:
        need(count>0,"Sample not found")
        return
    need(count==73,"Incomplete source archive inventory")
    md=summarize(result)
    j=OUT/"apex-vintf-payload-audit-v1.json"
    m=OUT/"apex-vintf-payload-audit-v1.md"
    if args.verify:
        need(json.loads(j.read_text(encoding="utf-8"))==result,"Saved JSON differs from live audit")
        need(m.read_text(encoding="utf-8")==md,"Saved Markdown differs")
        print("PASS: repeated SHA256 and XML source-only APEX scan",flush=True)
    else:
        need(not j.exists() and not m.exists(),"Refuse overwrite")
        with j.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2);f.write("\n")
        with m.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED: source-only APEX payload audit",flush=True)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL: "+str(e),file=sys.stderr,flush=True)
        sys.exit(1)
