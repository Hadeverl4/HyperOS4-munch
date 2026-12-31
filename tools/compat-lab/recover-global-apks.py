#!/usr/bin/env python3
"""Read-only AAPT2 XML fallback for 97 APKs rejected by aapt1 badging."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import subprocess
import sys
import zipfile

OUT=Path("/out")
CODE="OFFLINE_AAPT2_MANIFEST_RECOVERY_ONLY_NO_IMAGE_UPDATE"
GOOGLE={
  "com.android.vending":"Play Store",
  "com.google.android.gsf":"Google Services Framework",
  "com.google.android.gms":"Google Play services",
  "com.google.android.gsf.login":"Google Account Manager",
}
def require(ok,message):
    if not ok:raise RuntimeError(message)
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def attr(xml,key,android=False):
    prefix="(?:http://schemas.android.com/apk/res/android:|android:)" if android else ""
    m=re.search(r'^\s*A: '+prefix+re.escape(key)+r'(?:\([^)]*\))?=(.*)$',xml,re.M)
    if not m:return None
    value=m.group(1).split(" (Raw:",1)[0].strip()
    quoted=re.match(r'^"([^"]+)"',value)
    return quoted.group(1) if quoted else value
def parse(xml):
    counts=Counter()
    stack=[]
    perms=[]
    libraries=[]
    for line in xml.splitlines():
        e=re.match(r"^(\s*)E: ([\w.-]+)",line)
        if e:
            depth=len(e.group(1))
            while stack and stack[-1][0]>=depth:stack.pop()
            stack.append((depth,e.group(2)))
            if e.group(2) in ("activity","activity-alias","service","receiver","provider"):
                counts[e.group(2)]+=1
        a=re.match(r'^\s*A: (?:http://schemas.android.com/apk/res/android:|android:)name(?:\([^)]*\))?="([^"]+)"',line)
        if a and stack:
            if stack[-1][1].startswith("uses-permission"):perms.append(a.group(1))
            if stack[-1][1] in ("uses-library","uses-static-library"):libraries.append(a.group(1))
    p=attr(xml,"package")
    return {"packageName":p,"versionCode":attr(xml,"versionCode",True),
      "sharedUserId":attr(xml,"sharedUserId",True),
      "minSdk":attr(xml,"minSdkVersion",True),
      "targetSdk":attr(xml,"targetSdkVersion",True),
      "requestedPermissions":sorted(set(perms)),
      "usesLibraries":sorted(set(libraries)),
      "componentCounts":dict(counts),
      "xmlManifestRecovered":bool(p)}
def inspect(item):
    path=Path(item["sourceRoot"])/item["relativePath"]
    require(path.is_file() and path.stat().st_size==item["apkBytes"],"Source APK size changed "+str(path))
    require(sha(path)==item["sha256"],"Source APK SHA256 changed "+str(path))
    status="ZIP_OK"
    try:
        with zipfile.ZipFile(path) as z:
            if "AndroidManifest.xml" not in z.namelist():status="NO_MANIFEST"
    except Exception:status="NOT_ZIP"
    code=None
    error=None
    manifest=None
    if status=="ZIP_OK":
        try:
            proc=subprocess.run(["aapt2","dump","xmltree",str(path),"--file","AndroidManifest.xml"],
                                capture_output=True,timeout=90)
            code=proc.returncode
            if code==0:manifest=parse(proc.stdout.decode("utf-8","replace"))
            else:error=proc.stderr.decode("utf-8","replace")[-300:]
        except (OSError,subprocess.TimeoutExpired) as exc:
            error=str(exc)[:250]
    else:error=status
    return {"partition":item["partition"],"relativePath":item["relativePath"],
            "container":item["container"],"sourceSha256":item["sha256"],
            "zipStatus":status,"aapt2ExitCode":code,"manifest":manifest,"error":error}
def main():
    orig=json.loads((OUT/"globalization-apk-inventory-v1.json").read_text(encoding="utf-8"))
    require(orig["totals"]["apkFiles"]==745 and orig["totals"]["failed"]==97,
            "Original inventory changed")
    failed=[x for x in orig["apkFiles"] if not x["manifestParsed"]]
    result=[]
    for i,item in enumerate(failed,1):
        r=inspect(item)
        result.append(r)
        if i%20==0:print("FALLBACK",i,"/",len(failed),flush=True)
    recovered=[x for x in result if x["manifest"] and x["manifest"]["xmlManifestRecovered"]]
    totals={"originalApkFiles":745,"aapt1Parsed":648,"aapt1Failed":len(failed),
            "aapt2Recovered":len(recovered),"stillUnresolved":len(result)-len(recovered)}
    google={}
    for package,description in GOOGLE.items():
        rows=[{"partition":x["partition"],"path":x["relativePath"],"method":"aapt1"}
              for x in orig["apkFiles"] if x["partition"].startswith("donor-") and x["packageName"]==package]
        rows.extend({"partition":x["partition"],"path":x["relativePath"],"method":"aapt2"}
                    for x in result if x["partition"].startswith("donor-") and x["manifest"]
                    and x["manifest"]["packageName"]==package)
        google[package]={"description":description,"donorEvidence":rows}
    out={"status":CODE,"source":"logs/compat-lab/globalization-apk-inventory-v1.json",
         "sourceModified":False,"imageModified":False,"phoneModified":False,
         "counts":totals,"donorGooglePackages":google,"fallback":result}
    lines=["# AAPT2 fallback APK manifest recovery — donor Android 17","",
      "Source-only, original-file SHA256 verified. Not executable/APK-runtime/translation validation.","",
      "Original APKs: 745; aapt1 parsed 648; aapt2 recovered "+
      str(totals["aapt2Recovered"])+"/97 additional manifests; unresolved "+
      str(totals["stillUnresolved"])+".","",
      "## Donor Google packages by actual Android package name",""]
    for package,row in google.items():
        paths=row["donorEvidence"]
        lines.append("- "+row["description"]+" ("+package+"): "+
                     ("; ".join(x["partition"]+"/"+x["path"] for x in paths)
                      if paths else "not found within scoped partition extract"))
    lines+=["","## Still unresolved",""]
    missing=[x for x in result if x not in recovered]
    if not missing:lines.append("All 97 missing Android package manifests recovered.")
    for x in missing:
        lines.append("- "+x["partition"]+"/"+x["relativePath"]+": "+str(x["error"]))
    lines+=["","## Limits","",
      "- Presence of an AndroidManifest is not proof that APK runs on Android 17/munch.",
      "- AAPT2 XML attributes do not establish Vietnamese resource coverage for recovered packages.",
      "- Play Store and GSF must be considered with main Google Play services and signature/permission chain.",
      "- No source firmware, staged images, packages or physical handset modified.",""]
    md="\n".join(lines)
    jp=OUT/"globalization-apk-recovery-v1.json"
    mp=OUT/"globalization-apk-recovery-v1.md"
    if "--verify" in sys.argv:
        require(json.loads(jp.read_text(encoding="utf-8"))==out,"JSON repeat changed")
        require(mp.read_text(encoding="utf-8")==md,"Markdown repeat changed")
        print("PASS fallback repeat",totals,flush=True)
    else:
        require(not jp.exists() and not mp.exists(),"Refuse overwrite existing report")
        with jp.open("x",encoding="utf-8") as f:json.dump(out,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED AAPT2 fallback",totals,flush=True)
if __name__=="__main__":
    try:main()
    except Exception as exc:
        print("FAIL",type(exc).__name__,str(exc),file=sys.stderr,flush=True)
        sys.exit(1)
