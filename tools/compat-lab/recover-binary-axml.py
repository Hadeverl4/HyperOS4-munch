#!/usr/bin/env python3
"""Bounded binary AXML parser for APK AndroidManifest.xml after aapt1/aapt2 failures.

No APK execution. Only scans original ZIP bytes verified against v1 SHA256.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zipfile
OUT=Path("/out")
MAX_XML=16*1024*1024
MAX_STRINGS=100000
def require(x,m):
    if not x:raise RuntimeError(m)
def u16(b,o):return struct.unpack_from("<H",b,o)[0]
def u32(b,o):return struct.unpack_from("<I",b,o)[0]
def chunk(b,o):
    require(o+8<=len(b),"truncated ResChunk")
    t,h,sz=struct.unpack_from("<HHI",b,o)
    require(sz>=h>=8 and o+sz<=len(b),"invalid ResChunk bounds")
    return t,h,sz
def length8(b,p,end):
    require(p<end,"short UTF8 length")
    a=b[p];p+=1
    if a&128:
        require(p<end,"short continuation")
        a=((a&127)<<8)|b[p];p+=1
    return a,p
def length16(b,p,end):
    require(p+2<=end,"short UTF16 length")
    a=u16(b,p);p+=2
    if a&32768:
        require(p+2<=end,"short UTF16 continuation")
        a=((a&32767)<<16)|u16(b,p);p+=2
    return a,p
def strings(b,offset,size,header):
    require(header>=28,"invalid string pool header")
    count=u32(b,offset+8);flags=u32(b,offset+16);start=u32(b,offset+20)
    require(count<=MAX_STRINGS and header+count*4<=size,"invalid string pool size")
    values=[]
    for i in range(count):
        ptr=offset+start+u32(b,offset+header+4*i)
        end=offset+size
        require(ptr<end,"bad string pool offset")
        if flags&0x100:
            _,ptr=length8(b,ptr,end)
            n,ptr=length8(b,ptr,end)
            require(n<=MAX_XML and ptr+n<=end,"bad UTF8 pool value")
            values.append(b[ptr:ptr+n].decode("utf-8","replace"))
        else:
            n,ptr=length16(b,ptr,end)
            require(n*2<=MAX_XML and ptr+n*2<=end,"bad UTF16 pool value")
            values.append(b[ptr:ptr+n*2].decode("utf-16le","replace"))
    return values
def parse_binary_manifest(b):
    require(len(b)<=MAX_XML,"manifest too large")
    require(len(b)>=8,"short binary XML")
    typ,head,total=chunk(b,0)
    require(typ==0x0003 and total<=len(b),"not Android binary XML")
    names=[]
    elements=[]
    off=head
    def get(i):
        return None if i==0xffffffff else names[i] if 0<=i<len(names) else None
    while off<total:
        typ,h,size=chunk(b,off)
        if typ==0x0001:names=strings(b,off,size,h)
        elif typ==0x0102:
            require(h>=16 and size>=h+20,"bad start-element XML chunk")
            base=off+h
            tag=get(u32(b,base+4))
            start=u16(b,base+8); attrsize=u16(b,base+10); count=u16(b,base+12)
            require(attrsize>=20 and count<=25000,"invalid attributes")
            attrs={}
            for i in range(count):
                a=base+start+i*attrsize
                require(a+20<=off+size,"attribute outside chunk")
                key=get(u32(b,a+4))
                raw=get(u32(b,a+8))
                kind=b[a+15];value=u32(b,a+16)
                if raw is not None:val=raw
                elif kind==3:val=get(value)
                elif kind==0x10:val=str(value)
                elif kind==0x11:val=hex(value)
                elif kind==0x12:val="true" if value else "false"
                else:val=None
                if key:attrs[key]=val
            elements.append((tag,attrs))
        off+=size
    require(off==total and bool(elements),"no XML root element")
    root,attrs=elements[0]
    require(root=="manifest","missing manifest root")
    counts={}
    perms=set()
    libs=set()
    for tag,att in elements:
        if tag and tag.startswith("uses-permission") and att.get("name"):perms.add(att["name"])
        if tag in ("uses-library","uses-static-library") and att.get("name"):libs.add(att["name"])
        if tag in ("activity","activity-alias","service","receiver","provider"):
            counts[tag]=counts.get(tag,0)+1
    sdk=next((a for tag,a in elements if tag=="uses-sdk"),{})
    return {"packageName":attrs.get("package"),
            "versionCode":attrs.get("versionCode"),
            "sharedUserId":attrs.get("sharedUserId"),
            "minSdk":sdk.get("minSdkVersion"),
            "targetSdk":sdk.get("targetSdkVersion"),
            "permissions":sorted(perms),
            "usesLibraries":sorted(libs),
            "componentCounts":counts,
            "parsedStartElements":len(elements)}
def hash_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def main():
    base=json.loads((OUT/"globalization-apk-inventory-v1.json").read_text(encoding="utf-8"))
    fallback=json.loads((OUT/"globalization-apk-recovery-v1.json").read_text(encoding="utf-8"))
    require(base["totals"]["apkFiles"]==745 and fallback["counts"]["stillUnresolved"]==25,"Source schema changed")
    bypath={(x["partition"],x["relativePath"]):x for x in base["apkFiles"]}
    out=[]
    for item in fallback["fallback"]:
        if item["manifest"] and item["manifest"]["xmlManifestRecovered"]:continue
        source=bypath[(item["partition"],item["relativePath"])]
        path=Path(source["sourceRoot"])/source["relativePath"]
        require(path.is_file() and hash_file(path)==source["sha256"],"APK source mismatch")
        entry={"partition":item["partition"],"relativePath":item["relativePath"],
            "container":item["container"],"sha256":source["sha256"],
            "manifest":None,"status":None}
        try:
            with zipfile.ZipFile(path) as z:
                contents=z.read("AndroidManifest.xml")
            if contents.startswith(b"<?xml") or contents.startswith(b"<manifest"):
                entry["status"]="PLAIN_XML_UNHANDLED"
            else:
                entry["manifest"]=parse_binary_manifest(contents)
                require(bool(entry["manifest"]["packageName"]),"AXML parsed without package name")
                entry["status"]="AXML_RECOVERED"
        except Exception as exc:
            entry["status"]="UNRESOLVED"
            entry["error"]=str(exc)[:300]
        out.append(entry)
        print("AXML",entry["partition"]+"/"+entry["relativePath"],entry["status"],
              entry["manifest"]["packageName"] if entry["manifest"] else "",flush=True)
    totals={"unresolvedAapt2":len(out),
           "axmlRecovered":sum(x["status"]=="AXML_RECOVERED" for x in out),
           "stillUnresolved":sum(x["status"]!="AXML_RECOVERED" for x in out)}
    report={"status":"OFFLINE_BINARY_AXML_MANIFEST_RECOVERY_ONLY",
            "imagesModified":False,"deviceModified":False,
            "sourceV1":"logs/compat-lab/globalization-apk-inventory-v1.json",
            "sourceFallback":"logs/compat-lab/globalization-apk-recovery-v1.json",
            "totals":totals,"results":out}
    lines=["# Android binary XML direct recovery of previously unreadable APK manifests","",
      "SHA256-pinned original donor/stock APKs, parsed in a bounded offline AXML parser. No APK execution, no firmware or image changes.","",
      "Starting with "+str(totals["unresolvedAapt2"])+" AAPT2 unresolved, recovered "+
      str(totals["axmlRecovered"])+", still unresolved "+str(totals["stillUnresolved"])+".","",
      "| APK | Manifest package | Status |","|---|---|---|"]
    for e in out:
        lines.append("| "+e["partition"]+"/"+e["relativePath"]+" | "+
                     (e["manifest"]["packageName"] if e["manifest"] else "?")+" | "+e["status"]+" |")
    lines+=["","Only manifest XML is decoded, not resource-table locale coverage, privileged permissions or dynamic dependencies.",
            "Archive names ending APK that are not ZIP/valid manifest must remain UNKNOWN, never auto-deleted.",""]
    text="\n".join(lines)
    jp=OUT/"globalization-axml-recovery-v1.json"
    mp=OUT/"globalization-axml-recovery-v1.md"
    if "--verify" in sys.argv:
        require(json.loads(jp.read_text(encoding="utf-8"))==report,"JSON changed")
        require(mp.read_text(encoding="utf-8")==text,"Markdown changed")
        print("PASS AXML original SHA256 repeat",totals,flush=True)
    else:
        require(not jp.exists() and not mp.exists(),"Refuse overwrite")
        with jp.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(text)
        print("SAVED AXML recovery",totals,flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
