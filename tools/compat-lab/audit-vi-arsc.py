#!/usr/bin/env python3
"""Check Android resources.arsc ResTable_type locale configs without relying on old aapt badging.

Bounded read-only scanner; presence of vi resource config DOES NOT prove full translation.
Works for Android17 Settings/SystemUI binary manifests that Debian aapt rejects.
"""
from collections import Counter
import hashlib,json,struct,sys,zipfile
from pathlib import Path
OUT=Path("/out")
SRC=OUT/"globalization-apk-inventory-v1.json"
MAX_ARSC=180*1024*1024
TARGETS={
"donor-system:framework/framework-res.apk":"Android framework",
"donor-system_ext:priv-app/Settings/Settings.apk":"System Settings",
"donor-system_ext:priv-app/MiuiSystemUI/MiuiSystemUI.apk":"HyperOS SystemUI",
"donor-product:priv-app/MIUISecurityCenter/MIUISecurityCenter.apk":"SecurityCenter",
"donor-product:app/MIUIThemeManager/MIUIThemeManager.apk":"ThemeManager",
"donor-product:priv-app/MiuiHome/MiuiHome.apk":"Launcher",
"donor-product:priv-app/MiuiCamera/MiuiCamera.apk":"Camera",
"donor-product:priv-app/MISettings/MISettings.apk":"Xiaomi Settings",
"donor-product:priv-app/MIUIBrowser/MIUIBrowser.apk":"Browser",
"donor-product:priv-app/MIUIContactsT/MIUIContactsT.apk":"Contacts",
"donor-product:app/MIUIFileExplorer/MIUIFileExplorer.apk":"File Explorer",
}
def need(c,msg):
    if not c:raise RuntimeError(msg)
def u16(b,p):return struct.unpack_from("<H",b,p)[0]
def u32(b,p):return struct.unpack_from("<I",b,p)[0]
def chunk(b,offset,end):
    need(offset+8<=end,"truncated Android resource chunk")
    t,h,sz=struct.unpack_from("<HHI",b,offset)
    need(sz>=h>=8 and offset+sz<=end,"invalid resource chunk bounds")
    return t,h,sz
def resconfigs(b):
    limit=len(b)
    typ,header,total=chunk(b,0,limit)
    need(typ==0x0002 and total<=limit,"resources.arsc not Android ResTable")
    locales=Counter()
    package_count=0
    config_count=0
    unknown_configs=0
    cursor=header
    while cursor<total:
        k,h,s=chunk(b,cursor,total)
        if k==0x0200:
            package_count+=1
            pos=cursor+h
            while pos<cursor+s:
                subtype,subh,subsz=chunk(b,pos,cursor+s)
                if subtype==0x0201:
                    config_count+=1
                    c=pos+20
                    if subh<32 or c+12>pos+subh:
                        unknown_configs+=1
                    else:
                        confsz=u32(b,c)
                        need(confsz>=12 and c+confsz<=pos+subh,
                             "ResTable_config extends beyond type header")
                        raw=b[c+8:c+10]
                        if raw!=b"\x00\x00":
                            if raw[0]&128 or raw[1]&128:
                                lang="PACKED_"+raw.hex()
                            else:
                                lang=raw.decode("ascii","replace")
                            locales[lang]+=1
                        else:locales["<default>"]+=1
                pos+=subsz
            need(pos==cursor+s,"invalid package resource child boundary")
        cursor+=s
    need(cursor==total,"invalid top-level resource chunk boundary")
    need(package_count>0 and config_count>0,"No Android package type configs found")
    return {"resourcePackages":package_count,"typeConfigurations":config_count,
            "unknownConfigurations":unknown_configs,"localeTypeCounts":dict(sorted(locales.items())),
            "viPresent":locales.get("vi",0)>0}
def sha_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for piece in iter(lambda:f.read(1048576),b""):h.update(piece)
    return h.hexdigest()
def main():
    source=json.loads(SRC.read_text(encoding="utf-8"))
    items={(r["partition"]+":"+r["relativePath"]):r for r in source["apkFiles"]}
    results=[]
    for key,role in TARGETS.items():
        need(key in items,"Missing original APK inventory "+key)
        r=items[key]
        path=Path(r["sourceRoot"])/r["relativePath"]
        need(path.is_file() and sha_file(path)==r["sha256"],"Source APK SHA256 changed: "+key)
        with zipfile.ZipFile(path) as z:
            info=z.getinfo("resources.arsc")
            need(info.file_size<=MAX_ARSC,"Too large resource table "+key)
            arsc=z.read(info)
        try:
            coverage=resconfigs(arsc)
            status="PARSED_ARSC_RESOURCE_CONFIGS_ONLY"
        except Exception as exc:
            coverage={"error":str(exc)[:250],"viPresent":None}
            status="ARSC_UNRESOLVED"
        results.append({"label":role,"source":key,"sourceSha256":r["sha256"],
            "sourceAaptVi":r["hasViResourceConfig"] if r["manifestParsed"] else None,
            "resourceTableBytes":len(arsc),"status":status,**coverage})
        print("ARSC",role,status,"vi="+str(coverage["viPresent"]),
              "tableKB="+str(round(len(arsc)/1024)),flush=True)
    parsed=[x for x in results if x["status"]=="PARSED_ARSC_RESOURCE_CONFIGS_ONLY"]
    discrepancies=[x["source"] for x in parsed
                   if x["sourceAaptVi"] is not None and x["sourceAaptVi"]!=x["viPresent"]]
    output={"status":"LOCALE_CONFIG_PRESENCE_SOURCE_ONLY_NOT_FULL_TRANSLATION",
       "source":"logs/compat-lab/globalization-apk-inventory-v1.json",
       "originalImagesModified":False,"apksModified":False,"deviceModified":False,
       "apkAudited":len(results),"parsed":len(parsed),"aaptDiscrepancies":discrepancies,
       "results":results}
    lines=["# Direct Android 17 resources.arsc locale configs — core HyperOS UI","",
      "Read-only APK SHA256 checked. ResTable_type locale resource configurations are enumerated without depending on older aapt, which cannot parse Android17 Settings and SystemUI.",
      "**vi resource presence is not proof that UI text is translated or app works on munch.**","",
      "| Application | ResTable read | vi resource type configurations | Earlier aapt vi |","|---|---|---:|---|"]
    for x in results:
        count=x.get("localeTypeCounts",{}).get("vi",0)
        lines.append("| "+x["label"]+" | "+x["status"]+" | "+str(count)+
                     " | "+str(x["sourceAaptVi"])+" |")
    lines+=["","AAPT result discrepancies: "+str(len(discrepancies))+"; unresolved table parsers: "+str(len(results)-len(parsed))+".",
      "No APK translations patched, SecurityCenter/ThemeManager not replaced, no images or phone modified.",""]
    md="\n".join(lines)
    jp=OUT/"globalization-vi-arsc-v1.json"
    mp=OUT/"globalization-vi-arsc-v1.md"
    if "--verify" in sys.argv:
        need(json.loads(jp.read_text(encoding="utf-8"))==output,"JSON repeat changed")
        need(mp.read_text(encoding="utf-8")==md,"Markdown repeat changed")
        print("PASS original APK SHA256 locale resource scan",len(parsed),flush=True)
    else:
        need(not jp.exists() and not mp.exists(),"Refuse overwrite")
        with jp.open("x",encoding="utf-8") as f:json.dump(output,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED vi locale resource scan",len(parsed),"of",len(results),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
