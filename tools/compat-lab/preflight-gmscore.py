#!/usr/bin/env python3
"""Check package/permission/cert/file collisions for a selective Android17 GmsCore-only product overlay.

Source only. Official NikGapps ZIP is never executed. Do not stage or install APKs here.
"""
import hashlib,io,json,re,sys,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
SRC=Path("/src/downloads/third-party/NikGapps-core-arm64-17-20261119-signed.zip")
DONOR=Path("/content/donor-product")
OUT=Path("/out")
EXPECTED="bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba"
MODULE_PATH="AppSet/Core/GmsCore.zip"
def need(x,msg):
    if not x:raise RuntimeError(msg)
def sha_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def target(name):
    if name.startswith("___"):
        # Module uses encoded partition paths: ___priv-app___Prebuilt... / ___etc___permissions
        parts=name.split("/")
        head=parts[0]
        if head.startswith("___"):
            return "/".join([x for x in head.split("___") if x]+parts[1:])
    return None
def keys(xml_data):
    try:
        root=ET.fromstring(xml_data)
    except ET.ParseError as e:
        return {"parsed":False,"error":str(e)[:120]}
    result={"parsed":True,"rootTag":root.tag,"countElements":sum(1 for _ in root.iter())}
    result["permissionPackages"]=sorted(set(e.attrib["package"] for e in root.iter()
        if "package" in e.attrib))
    result["permissionNames"]=sorted(set(e.attrib["name"] for e in root.iter()
        if e.tag.endswith("permission") and "name" in e.attrib))
    result["androidPrivapp"]=any(e.tag=="privapp-permissions" for e in root.iter())
    return result
def main():
    need(SRC.is_file() and sha_file(SRC)==EXPECTED,"Official ZIP SHA256 mismatch")
    need(DONOR.is_dir(),"Missing original donor product source")
    apk_inventory=json.loads((OUT/"globalization-apk-inventory-v1.json").read_text(encoding="utf-8"))
    gapps_inventory=json.loads((OUT/"nikgapps-core-apk-source-audit.json").read_text(encoding="utf-8"))
    need(apk_inventory["totals"]["apkFiles"]==745,"Baseline donor audit changed")
    need(gapps_inventory["officialSha256"]==EXPECTED,"NikGapps baseline source mismatch")
    with zipfile.ZipFile(SRC) as outer:
        need(outer.testzip() is None,"Outer ZIP CRC invalid")
        nested_zip=outer.read(MODULE_PATH)
        with zipfile.ZipFile(io.BytesIO(nested_zip)) as nested:
            need(nested.testzip() is None,"Inner ZIP CRC invalid")
            entries=[]
            for member in nested.infolist():
                path=target(member.filename)
                existing=DONOR/path if path else None
                # Don't read the 191MB APK in memory: hashes are already verified
                d={"zipEntry":member.filename,"targetProductRelativePath":path,
                   "bytes":member.file_size,"existingTarget":bool(existing and existing.exists()),
                   "parentAlreadyExists":bool(existing and existing.parent.is_dir()),
                   "isApk":member.filename.lower().endswith(".apk")}
                if existing and existing.is_file():
                    d["existingSha256"]=sha_file(existing)
                if member.filename.endswith(".xml") and member.file_size<1024*1024:
                    data=nested.read(member)
                    d["sourceXmlSha256"]=sha(data)
                    d["sourceXml"]=keys(data)
                    if existing and existing.is_file():
                        d["existingXml"]=keys(existing.read_bytes())
                entries.append(d)
    conflicts=[r for r in entries if r["existingTarget"]]
    a=[x for x in apk_inventory["apkFiles"] if x["partition"].startswith("donor-")
       and x["packageName"] in ("com.google.android.gms","com.google.android.gsf","com.android.vending")]
    gms=next((x for x in gapps_inventory["apks"] if x["package"]=="com.google.android.gms"),None)
    need(gms and gms["signed"] and gms["targetSdk"]=="36","GmsCore source manifest unexpectedly changed")
    package_refs=defaultdict(list)
    for x in entries:
        for pkg in x.get("sourceXml",{}).get("permissionPackages",[]):
            package_refs[pkg].append(x["zipEntry"])
    data={"status":"READ_ONLY_GMSCORE_PERMISSION_COLLISION_PREFLIGHT_NOT_STAGED",
          "sourceModule":MODULE_PATH,"officialOuterSha256":EXPECTED,
          "sourceApk":{"packageName":gms["package"],"targetSdk":gms["targetSdk"],
                       "signerSha256":gms["certSha256"],"apkSha256":gms["sha256"]},
          "donorGoogleCollisionPaths":[{"path":x["relativePath"],"package":x["packageName"]}
                                       for x in a],
          "moduleEntries":entries,"existingPathConflicts":conflicts,
          "googlePermissionXmlRefs":dict(package_refs),
          "imageModified":False,"phoneModified":False,"installerExecuted":False,
          "approvedGmsCoreIntegration":False}
    lines=["# GmsCore Android17 selective integration preflight — read-only","",
       "Verified official NikGapps zip SHA256, nested Core component ZIP CRC and six original source APK signatures in prior audit. NO installer executed.",
       "Select only the com.google.android.gms base APK, not automatic Store/GSF or all Pixel/Nexus sysconfig artifacts.",
       "","## Package identity","",
       "- Source com.google.android.gms SDK "+str(gms["targetSdk"])+
       ", signing cert "+gms["certSha256"]+", APK SHA256 "+gms["sha256"]+".",
       "- Existing donor Play Store and GSF packages are separate and retained; donor GmsCore independent sidecar is not the main package.",
       "","## Files embedded in the NikGapps GmsCore module","",
       "| Entry | Target product path | Bytes | Exists in original donor? | Parent exists? | XML package owners |",
       "|---|---|---:|---|---|---|"]
    for e in entries:
        pkgs=e.get("sourceXml",{}).get("permissionPackages",[])
        lines.append("| "+e["zipEntry"]+" | "+str(e["targetProductRelativePath"] or "SCRIPT/UNKNOWN")+
            " | "+str(e["bytes"])+" | "+str(e["existingTarget"])+" | "+
            str(e["parentAlreadyExists"])+" | "+", ".join(pkgs[:12])+" |")
    lines+=["","## Existing-path collision evidence",""]
    if conflicts:
        for e in conflicts:
            lines.append("- "+str(e["targetProductRelativePath"])+": original SHA256 "+
                         str(e.get("existingSha256"))+"; must never overwrite without explicit impact review")
    else:lines.append("No direct path collisions (package-level and permission collision checks still required).")
    lines+=["","## Source-only decision","",
      "**No image changes approved by this preflight.** Inventory XMLs with package owners and permissions; Xiaomi platform permission grants and GApps module installer behavior may require adaptation.",
      "Required next: compare requested privileged permissions against donor existing allowlists, confirm required XML fragments and potential duplicate permissions; inspect SDK37 PackageManager rules; only then prepare selective, reversible GmsCore-only stage.",
      "SecurityCenter/ThemeManager are not modified; 21 China-market app candidates remain installed.",""]
    markdown="\n".join(lines)
    jp=OUT/"globalization-gmscore-preflight-v1.json"
    mp=OUT/"globalization-gmscore-preflight-v1.md"
    if "--verify" in sys.argv:
        need(json.loads(jp.read_text(encoding="utf-8"))==data,"preflight JSON changed")
        need(mp.read_text(encoding="utf-8")==markdown,"preflight Markdown changed")
        print("PASS deterministic GMS source XML preflight",len(entries),len(conflicts),flush=True)
    else:
        need(not jp.exists() and not mp.exists(),"Refuse overwrite")
        with jp.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(markdown)
        print("GMSCORE_SOURCE_PREFLIGHT",len(entries),"files conflicts",len(conflicts),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
