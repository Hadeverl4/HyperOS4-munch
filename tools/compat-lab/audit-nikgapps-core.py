#!/usr/bin/env python3
"""Inspect SHA256-pinned NikGapps Core nested archives. Do not run installer or APKs."""
import hashlib,io,json,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
SRC=Path("/src/downloads/third-party/NikGapps-core-arm64-17-20261119-signed.zip")
EXPECTED="bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba"
OUT=Path("/out")
MODULES=("GmsCore","GooglePlayStore","GoogleServicesFramework","GoogleContactsSyncAdapter","GoogleCalendarSyncAdapter")
def need(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for piece in iter(lambda:f.read(1048576),b""):h.update(piece)
    return h.hexdigest()
def run(cmd):
    try:
        proc=subprocess.run(cmd,capture_output=True,timeout=90)
        return proc.returncode,proc.stdout.decode("utf-8","replace"),proc.stderr.decode("utf-8","replace")[-350:]
    except (OSError,subprocess.TimeoutExpired) as e:
        return -1,"",str(e)
def metadata(p):
    code,s,err=run(["aapt","dump","badging",str(p)])
    m=re.search(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']*)'",s,re.M) if code==0 else None
    sdk=re.search(r"^targetSdkVersion:'([^']+)'",s,re.M)
    if m:meta={"method":"aapt","package":m.group(1),"versionCode":m.group(2),"versionName":m.group(3),"targetSdk":sdk.group(1) if sdk else None}
    else:
        code,s,err=run(["aapt2","dump","xmltree",str(p),"--file","AndroidManifest.xml"])
        m=re.search(r'^\s*A: package="([^"]+)"',s,re.M) if code==0 else None
        sdk=re.search(r"^\s*A: (?:http://schemas.android.com/apk/res/android:|android:)targetSdkVersion(?:\([^)]*\))?=(.*)$",s,re.M)
        meta={"method":"aapt2" if m else "unparsed","package":m.group(1) if m else None,"targetSdk":sdk.group(1) if sdk else None,"error":err if not m else None}
    code,s,err=run(["apksigner","verify","--print-certs",str(p)])
    cert=re.search(r"Signer #1 certificate SHA-256 digest:\s*([0-9a-fA-F]{64})",s)
    meta["certVerified"]=code==0
    meta["certSha256"]=cert.group(1).lower() if cert else None
    meta["signatureError"]=err if code else None
    return meta
def main():
    need(SRC.is_file() and sha_file(SRC)==EXPECTED,"NikGapps official SHA256 mismatch")
    results=[]
    with zipfile.ZipFile(SRC) as outer:
        need(outer.testzip() is None,"Outer ZIP CRC failure")
        manifest=json.loads(outer.read("nikgapps/build-manifest.json").decode("utf-8"))
        need(manifest["androidVersion"]=="17" and manifest["architecture"]=="arm64-v8a","Wrong arch/API")
        for mod in MODULES:
            name="AppSet/Core/"+mod+".zip"
            data=outer.read(name)
            need(len(data)<512*1024*1024,"Excessive nested ZIP size")
            package={"module":mod,"source":name,"zipSha256":sha(data),"entries":[]}
            with zipfile.ZipFile(io.BytesIO(data)) as nested:
                need(nested.testzip() is None,"Nested ZIP CRC failure "+mod)
                for item in nested.infolist():
                    record={"path":item.filename,"bytes":item.file_size}
                    if item.filename.lower().endswith(".apk") and not item.is_dir():
                        need(0<item.file_size<512*1024*1024,"Excessive APK")
                        raw=nested.read(item)
                        need(len(raw)==item.file_size,"Incomplete nested APK")
                        record["sha256"]=sha(raw)
                        with tempfile.TemporaryDirectory(prefix="nikgapps-apk-source-") as td:
                            local=Path(td)/"inspect.apk"
                            with local.open("xb") as f:f.write(raw)
                            record["manifest"]=metadata(local)
                    package["entries"].append(record)
            results.append(package)
            print("MODULE",mod,"ENTRIES",len(package["entries"]),"APKS",sum(x["path"].endswith(".apk") for x in package["entries"]),flush=True)
    apps=[{"module":mod["module"],"path":entry["path"],"package":entry["manifest"]["package"],
           "targetSdk":entry["manifest"].get("targetSdk"),
           "signed":entry["manifest"]["certVerified"],"certSha256":entry["manifest"]["certSha256"],
           "sha256":entry["sha256"],"method":entry["manifest"]["method"]}
          for mod in results for entry in mod["entries"] if "manifest" in entry]
    report={"status":"SOURCE_VERIFIED_GAPPS_DATA_ONLY_NOT_INSTALLED",
        "source":"downloads/third-party/"+SRC.name,"officialSha256":EXPECTED,
        "androidVersion":manifest["androidVersion"],"arch":manifest["architecture"],
        "sourceModified":False,"imageModified":False,"installerExecuted":False,"apksInstalled":False,
        "modules":results,"apks":apps}
    lines=["# NikGapps Core Android17 ARM64 nested APK source audit","",
      "Original official ZIP SHA256 VERIFIED. No installer scripts executed, no APKs installed, no firmware or images modified.","",
      "Source SHA256: "+EXPECTED+". Self-reported Android 17 / arm64-v8a.","",
      "| Module | APK | Android package | Target SDK | Signer SHA256 | Signature verified |",
      "|---|---|---|---|---|---|"]
    for item in apps:
        lines.append("| "+item["module"]+" | "+item["path"]+" | "+
                     str(item["package"] or "UNKNOWN")+" | "+str(item["targetSdk"])+
                     " | "+str(item["certSha256"])+" | "+str(item["signed"])+" |")
    lines+=["","The donor already contains Play Store and GSF, but the full Google Play services base was not identified among 393 donor APKs; do not merge duplicate packages blindly.",
            "APK signature validation proves source APK signing integrity only, not Xiaomi platform privileged trust or Android17 runtime behavior.",
            "Compare package, version, certificate, sharedUID and required permissions for every duplicate before any new non-flashable image build.",""]
    md="\n".join(lines)
    jp=OUT/"nikgapps-core-apk-source-audit.json"
    mp=OUT/"nikgapps-core-apk-source-audit.md"
    if "--verify" in sys.argv:
        need(json.loads(jp.read_text(encoding="utf-8"))==report,"Saved JSON mismatch")
        need(mp.read_text(encoding="utf-8")==md,"Saved Markdown mismatch")
        print("PASS nested ZIP CRC and APK checks",len(apps),flush=True)
    else:
        need(not jp.exists() and not mp.exists(),"Refuse overwrite")
        with jp.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED NikGapps nested APK audit",len(apps),flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAIL",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
