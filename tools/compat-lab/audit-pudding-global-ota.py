#!/usr/bin/env python3
"""Offline original Xiaomi17 Global Android17 OTA ZIP integrity/metadata report. Does not execute updater."""
import hashlib,json,sys,zipfile
from pathlib import Path
SRC=Path("/src/downloads/third-party/pudding_global-ota_full-OS4.0.3.0.XPCMIXM-user-17.0-fd90ee41a7.zip")
OUT=Path("/out")
SIZE=8524711280
MD5="fd90ee41a71310b9def1b6fbd482ccce"
def need(c,m):
    if not c:raise RuntimeError(m)
def hashes(p):
    md5=hashlib.md5();sha=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):
            md5.update(b);sha.update(b)
    return md5.hexdigest(),sha.hexdigest()
def main():
    need(SRC.exists() and SRC.stat().st_size==SIZE,"Original Global source missing or incomplete")
    md5,sha=hashes(SRC)
    need(md5==MD5,"Global source MD5 invalid "+md5)
    with zipfile.ZipFile(SRC) as z:
        need(z.testzip() is None,"ZIP CRC failure")
        files=[{"name":x.filename,"bytes":x.file_size,"compressedBytes":x.compress_size,
                "crc32":hex(x.CRC),"compression":x.compress_type} for x in z.infolist()]
        names={x["name"] for x in files}
        need("payload.bin" in names,"Global archive missing OTA payload")
        metadata={}
        for n in ("META-INF/com/android/metadata","payload_properties.txt",
                  "META-INF/com/android/metadata.pb"):
            if n not in names:continue
            item=z.getinfo(n)
            need(item.file_size<=1024*1024,"Metadata too large")
            raw=z.read(n)
            metadata[n]=({"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                          "binary":True} if n.endswith(".pb")
                         else {"bytes":len(raw),"text":raw.decode("utf-8","replace")[:6000]})
        result={"status":"ORIGINAL_XIAOMI17_GLOBAL_OTA_FULL_MD5_CRC_VERIFIED_SOURCE_ONLY",
            "source":"downloads/third-party/"+SRC.name,"device":"pudding",
            "expectedReleaseMD5":MD5,"actualMD5":md5,"sourceSha256":sha,
            "sourceBytes":SIZE,"fileCount":len(files),"files":files,"metadata":metadata,
            "installerExecuted":False,"imagesModified":False,"phoneModified":False,
            "notFlashableMunchFirmware":True}
    lines=["# Xiaomi 17 Global HyperOS 4 Android17 original OTA evidence","",
       "Official source ZIP verified by full release MD5 and all entry CRC. No OTA installer executed or phone operation.",
       "Bytes: "+str(SIZE)+"; MD5 "+md5+"; SHA256 "+sha+".","",
       "## ZIP archive entries","",
       "| Name | Bytes | Method | CRC32 |","|---|---:|---|---|"]
    lines.extend("| "+x["name"]+" | "+str(x["bytes"])+" | "+
                 str(x["compression"])+" | "+x["crc32"]+" |" for x in files)
    lines.extend(["","## Embedded metadata",""])
    for name,info in metadata.items():
        lines.extend(["### "+name,"",str(info),""])
    lines+=["No firmware/images/bootloader/device modified.",""]
    md="\n".join(lines)
    jp=OUT/"pudding-global-ota-source-audit.json"
    mp=OUT/"pudding-global-ota-source-audit.md"
    if "--verify" in sys.argv:
        need(json.loads(jp.read_text(encoding="utf-8"))==result,"Source JSON changed")
        need(mp.read_text(encoding="utf-8")==md,"Source report changed")
        print("PASS full Global OTA repeat",len(files),flush=True)
    else:
        need(not jp.exists() and not mp.exists(),"Refuse overwrite previous source audit")
        with jp.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED original Global OTA MD5+ZIP CRC audited",len(files),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
