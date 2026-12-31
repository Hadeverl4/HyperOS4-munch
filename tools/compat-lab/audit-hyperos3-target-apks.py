#!/usr/bin/env python3
"""Read-only targeted HyperOS3 China/Xiaomi.eu APK evidence from verified product EROFS.

Run inside Docker hyperos4-apk:local with source mount /images:ro and output /out:rw.
Only selected APKs exported to host. Entire EROFS temporarily extracted into a
container private TemporaryDirectory and discarded. Never execute source scripts.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

OUT = Path("/out")
IMAGE_ROOT = Path("/images")
EXPECTED = {
    "china": {"image": IMAGE_ROOT/"china/product.img", "bytes": 4137451520,
      "dirs": ["app/SogouIME", "data-app/BaiduIME", "data-app/iFlytekIME",
               "app/MIUISecurityInputMethod", "priv-app/GooglePlayServicesUpdater",
               "priv-app/GmsCore", "priv-app/MIUISecurityCenter", "app/MIUIThemeManager"]},
    "eu": {"image": IMAGE_ROOT/"eu/partitions/product_a.img", "bytes":3663114240,
      "sha256":"5227c722cdc7c19018209c320f484ce7e3307479042673ac5fad3d44905b8772",
      "dirs": ["app/LatinImeGoogle", "priv-app/Phonesky", "priv-app/GmsCore",
               "priv-app/GoogleServicesFramework", "priv-app/SecurityCenter",
               "app/ThemeManager", "app/GoogleContactsSyncAdapter"]},
}
REPORT = OUT / "targeted-apk-audit-v1.json"
MD = OUT / "targeted-apk-audit-v1.md"

def ensure(ok, why):
    if not ok:
        raise RuntimeError(why)

def digest(file):
    h=hashlib.sha256()
    with file.open("rb") as f:
        while chunk:=f.read(4*1024*1024):
            h.update(chunk)
    return h.hexdigest()

def cmd(argv):
    return subprocess.run(argv, text=True, capture_output=True, timeout=180, check=False)

def apk_info(file):
    rec={"file":file.name, "bytes":file.stat().st_size, "sha256":digest(file)}
    a=cmd(["aapt2","dump","badging",str(file)])
    rec["aapt2Pass"]=a.returncode==0
    if a.returncode==0:
        m=re.search(r"^package:\s+name='([^']+)'(?:\s+versionCode='([^']+)')?",a.stdout,re.M)
        if m:
            rec["packageName"]=m.group(1)
            if m.group(2):rec["versionCode"]=m.group(2)
        for key in ("sdkVersion","targetSdkVersion","locales"):
            m=re.search(r"^"+key+r":\s*'([^']*)'",a.stdout,re.M) if key!="locales" else re.search(r"^locales:(.+)$",a.stdout,re.M)
            if m:rec[key]=m.group(1).strip()
        if "locales" in rec:
            rec["declaresVietnameseResource"]=bool(re.search(r"(?:^|[\s'])vi(?:[-_]r?VN)?(?:[\s']|$)",rec["locales"]))
    else:
        rec["aapt2Error"]=a.stderr.strip()[:350]
    s=cmd(["apksigner","verify","--verbose","--print-certs","--min-sdk-version","28",str(file)])
    rec["apksignerPass"]=s.returncode==0
    if s.returncode==0:
        m=re.search(r"Signer #1 certificate SHA-256 digest:\s*([0-9a-fA-F]+)",s.stdout)
        if m:rec["signerSha256"]=m.group(1).lower()
    else:
        rec["apksignerError"]=(s.stderr+"\n"+s.stdout).strip()[:500]
    # Shared UID is manifest-only metadata; if not detected, leave UNKNOWN rather than conclude absent.
    try:
        tree=cmd(["aapt2","dump","xmltree",str(file),"AndroidManifest.xml"])
        if tree.returncode==0:
            m=re.search(r"android:sharedUserId.*?\"([^\"]+)\"",tree.stdout)
            if m:rec["sharedUserIdObserved"]=m.group(1)
            rec["manifestTreeRead"]=True
        else:rec["manifestTreeRead"]=False
    except (TimeoutError, subprocess.TimeoutExpired):
        rec["manifestTreeRead"]=False
    return rec

def main():
    ensure(OUT.is_dir() and not REPORT.exists() and not MD.exists(),"Output missing or existing report; refusing overwrite")
    ensure(shutil.disk_usage("/tmp").free>16*1024**3,"Insufficient container temp disk free")
    results={"status":"READ_ONLY_TARGETED_APK_AUDIT", "sources":{}, "entries":[], "noInstallerExecuted":True,
             "notFlashable":True,
             "limitations":["Android16 APK metadata cannot alone prove Android17 compatibility",
                            "APK presence does not prove active Google services",
                            "Locale resource declaration does not mean full Vietnamese translations",
                            "Targeted subset; no exhaustive application or DEX/IPC dependency proof"]}
    for side,config in EXPECTED.items():
        image=config["image"]
        ensure(image.is_file() and image.stat().st_size==config["bytes"],f"{side} source image missing or unexpected byte count")
        image_hash=digest(image)
        if "sha256" in config:
            ensure(image_hash==config["sha256"],f"{side} image SHA256 does not match previously validated source")
        results["sources"][side]={"image":str(image),"bytes":image.stat().st_size,"sha256":image_hash}
        print("SOURCE_HASH_VERIFIED",side,image_hash,flush=True)
        with tempfile.TemporaryDirectory(prefix="hyperos3-evidence-",dir="/tmp") as temp:
            dest=Path(temp)/"erofs"
            dest.mkdir()
            job=subprocess.run(["fsck.erofs","--no-preserve","--extract="+str(dest),str(image)],text=True,
                               stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=1800)
            ensure(job.returncode==0,f"fsck.erofs extraction failed for {side}: {job.stderr[-650:]}")
            print("TEMP_EROFS_EXTRACT_PASS",side,flush=True)
            side_out=OUT/side
            ensure(not side_out.exists(),f"Refusing overwrite of target side {side}")
            side_out.mkdir()
            for relative in config["dirs"]:
                folder=dest/relative
                selected=sorted(folder.rglob("*.apk")) if folder.is_dir() else []
                if not selected:
                    results["entries"].append({"side":side,"directory":relative,"status":"NO_APK_FOUND"})
                    print("NO_APK_FOUND",side,relative,flush=True)
                    continue
                ensure(len(selected)<=15,f"Too many APKs in {relative}; refusing large export")
                for src in selected:
                    rel=src.relative_to(folder)
                    ensure(src.is_file() and not src.is_symlink(),f"Untrusted symlink APK {src}")
                    ensure(src.stat().st_size<350*1024**2,f"APK unexpected size {src}")
                    target=side_out/relative/rel
                    target.parent.mkdir(parents=True,exist_ok=True)
                    ensure(not target.exists(),f"Already exists: {target}")
                    shutil.copyfile(src,target)
                    info=apk_info(target)
                    info.update({"side":side,"directory":relative,
                                 "relativeApkPath":str(target.relative_to(OUT)),"status":"SOURCE_APK_EXPORTED"})
                    results["entries"].append(info)
                    print("APK_AUDITED",side,relative,info.get("packageName","UNKNOWN"),
                          "signerPASS",info["apksignerPass"],"aaptPASS",info["aapt2Pass"],flush=True)
        print("EPHEMERAL_EXTRACTION_REMOVED",side,flush=True)
    with REPORT.open("x",encoding="utf-8") as f:
        json.dump(results,f,ensure_ascii=False,indent=2);f.write("\n")
    lines=["# Targeted HyperOS3 China vs Xiaomi.eu APK identity/signing audit",
           "", "**Read-only research. No APK integrated, deleted, or executed.**",
           "", "| Source | APK directory | Package name | SDK target | Signer verified | SHA256 signer prefix | vi resource declared |",
           "|---|---|---|---:|---|---|---|"]
    for a in results["entries"]:
        lines.append("| "+ " | ".join([a["side"],a["directory"],a.get("packageName","(unknown)"),
            a.get("targetSdkVersion","?"),str(a.get("apksignerPass","N/A")),
            a.get("signerSha256","?")[:20],str(a.get("declaresVietnameseResource","UNKNOWN"))])+" |")
    lines+=["","- Original partition SHA256 and each APK SHA256 are in JSON.","- Declared resources are not proof of 100% translated UI.","- Original HyperOS4 CNXM remains the base. No cross-Android APK integration without new dependency/SDK/runtime checks.",""]
    with MD.open("x",encoding="utf-8") as f:f.write("\n".join(lines))
    print("AUDIT_COMPLETE",len(results["entries"]),REPORT,flush=True)

if __name__=="__main__":
    try: main()
    except Exception as error:
        print("FAIL",type(error).__name__,str(error),file=sys.stderr,flush=True)
        sys.exit(1)
