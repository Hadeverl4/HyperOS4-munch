#!/usr/bin/env python3
"""Parallel HTTP byte-range reader of official Xiaomi 17 Global recovery ROM, PC research ONLY.

Never executes the OTA updater. Uses 206 Content-Range invariants and releases a
source ZIP ONLY after exact byte count and full original release MD5 match.
Partial range files and failed assemblies are untrusted.
"""
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import hashlib,math,os,re,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/"downloads"/"third-party"
NAME="pudding_global-ota_full-OS4.0.3.0.XPCMIXM-user-17.0-fd90ee41a7.zip"
URL="https://cdnorg.d.miui.com/OS4.0.3.0.XPCMIXM/"+NAME
SIZE=8524711280
MD5="fd90ee41a71310b9def1b6fbd482ccce"
PARTS=16
WORKERS=8
RETRIES=6
TARGET=DIR/NAME
CHUNKS=DIR/"pudding-global-range-chunks"
CHUNK_SIZE=math.ceil(SIZE/PARTS)
USER_AGENT="HyperOS4-munch offline research integrity verifier (Python standard-library)"
def need(x,msg):
    if not x:raise RuntimeError(msg)
def get_header():
    req=urllib.request.Request(URL,headers={"User-Agent":USER_AGENT},method="HEAD")
    with urllib.request.urlopen(req,timeout=45) as r:
        need(r.status==200,"Official Xiaomi CDN HEAD not HTTP200")
        size=int(r.headers.get("Content-Length","0"))
        need(size==SIZE,"Unexpected original Xiaomi OTA length")
        need("bytes" in r.headers.get("Accept-Ranges","").lower(),"Original Xiaomi source lacks range")
        print("CDN_SOURCE_VERIFIED",size,"etag="+str(r.headers.get("ETag")),flush=True)
def one_part(i):
    begin=i*CHUNK_SIZE; end=min(SIZE-1,(i+1)*CHUNK_SIZE-1)
    length=end-begin+1
    file=CHUNKS/("part-%02d.bin.part"%i)
    for retry in range(RETRIES):
        n=file.stat().st_size if file.exists() else 0
        need(n<=length,"Unexpected oversized chunk "+str(i))
        if n==length:return i,length
        lo=begin+n
        req=urllib.request.Request(URL,headers={"Range":"bytes=%d-%d"%(lo,end),"User-Agent":USER_AGENT})
        try:
            with urllib.request.urlopen(req,timeout=65) as r:
                need(r.status==206,"Xiaomi CDN must honor HTTP206 byte range")
                cr=r.headers.get("Content-Range","")
                need(cr=="bytes %d-%d/%d"%(lo,end,SIZE),"Unexpected source Content-Range "+cr)
                clen=int(r.headers.get("Content-Length","-1"))
                need(clen==end-lo+1,"Unexpected Content-Length on range")
                with file.open("ab") as f:
                    while True:
                        buf=r.read(1024*1024)
                        if not buf:break
                        f.write(buf)
            got=file.stat().st_size
            need(got<=length,"Overlong chunk response")
            if got==length:return i,length
        except Exception as e:
            print("CHUNK_RETRY",i,retry+1,repr(e)[:185],flush=True)
        time.sleep(min(3*(retry+1),15))
    raise RuntimeError("Xiaomi CDN chunk %d incomplete, partial retained: %d/%d"%(i,file.stat().st_size if file.exists() else 0,length))
def checksum(path):
    h=hashlib.md5()
    with path.open("rb") as f:
        for data in iter(lambda:f.read(1024*1024),b""):h.update(data)
    return h.hexdigest()
def main():
    DIR.mkdir(parents=True,exist_ok=True)
    receipt=DIR/"pudding-global-android17-source.json"
    if TARGET.exists():
        need(TARGET.stat().st_size==SIZE and checksum(TARGET)==MD5,"Existing verified-name OTA is corrupt")
        print("VERIFIED_EXISTING_GLOBAL_OTA",SIZE,MD5,flush=True)
        return
    need(not receipt.exists(),"Refuse to overwrite previous receipt")
    need(not (DIR/(NAME+".assembled.part")).exists(),"Prior assembly remains; inspect before retrying")
    get_header()
    CHUNKS.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures=[pool.submit(one_part,i) for i in range(PARTS)]
        for f in as_completed(futures):
            i,n=f.result()
            print("RANGE_VERIFIED",i+1,"/",PARTS,"bytes",n,flush=True)
    assembled=DIR/(NAME+".assembled.part")
    h=hashlib.md5()
    total=0
    with assembled.open("xb") as dest:
        for i in range(PARTS):
            filename=CHUNKS/("part-%02d.bin.part"%i)
            expected=min(SIZE,(i+1)*CHUNK_SIZE)-i*CHUNK_SIZE
            need(filename.stat().st_size==expected,"Range chunk size drift in final assembly")
            with filename.open("rb") as src:
                while True:
                    buf=src.read(1024*1024)
                    if not buf:break
                    dest.write(buf);h.update(buf);total+=len(buf)
            print("ASSEMBLED_RANGE",i+1,"/",PARTS,flush=True)
    measured=h.hexdigest()
    need(total==SIZE and measured==MD5,"FULL MD5 INVALID observed="+measured+" bytes="+str(total))
    os.replace(assembled,TARGET)
    # Source receipt is a research data provenance record, NOT a flash/install authorization.
    import json
    record={
      "status":"OFFICIAL_XIAOMI_17_GLOBAL_OTA_FULL_MD5_VERIFIED_RESEARCH_ONLY",
      "url":URL,"build":"OS4.0.3.0.XPCMIXM","device":"pudding",
      "androidVersion":17,"expectedBytes":SIZE,"actualBytes":total,
      "expectedMD5":MD5,"actualMD5":measured,
      "httpRangeVerified":True,"downloadSegments":PARTS,
      "archiveUnpacked":False,"otaInstallerExecuted":False,
      "originalDonorOrImagesModified":False,"phoneModified":False,
      "notTargetMunchFirmware":True
    }
    with receipt.open("x",encoding="utf-8") as f:json.dump(record,f,indent=2);f.write("\n")
    print("OFFICIAL_GLOBAL_SOURCE_MD5_PASS",SIZE,measured,flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
