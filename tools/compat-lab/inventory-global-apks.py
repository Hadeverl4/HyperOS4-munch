#!/usr/bin/env python3
"""Read-only source APK manifest/locale/permission/cert inventory for HyperOS4 munch.

Requires Docker mounts: /src (project RO), /content (pre-extracted product volume RO), /out (reports).
Does NOT remove apps, modify images, download or execute APKs, or authorize a ROM build.
"""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from collections import defaultdict

SOURCE_ROOTS={
    "donor-system":Path("/src/work/compat-lab/donor-system-full/system"),
    "donor-system_ext":Path("/src/work/compat-lab/donor-system_ext-full"),
    "donor-product":Path("/content/donor-product"),
    "donor-mi_ext":Path("/content/donor-mi_ext"),
    "stock-system":Path("/src/work/compat-lab/stock-system-full/system"),
    "stock-system_ext":Path("/src/work/compat-lab/stock-system_ext-full"),
    "stock-product":Path("/content/stock-product"),
}
CANDIDATE_FOLDERS={
    "BaiduIME","iFlytekIME","SogouIME","MIUISuperMarket",
    "HyperGalleryPluginCn","MIUIXiaoAiSpeechEngine","VoiceAssistProxy",
    "MIUIVirtualSim","MIUIYellowPage","MIUIBrowser","MSA","AnalyticsCore",
    "MINextpay","PaymentService","MIUIFindDeviceCN","MIUIHuanji","OS4VipAccount",
    "MIUIThemeManager","MIUISecurityCenter","MIUISecurityAdd",
    "MIUICloudService","MIUIXiaomiAccount","MIUICloudBackup",
    "GmsCore","GooglePlayServicesUpdater","MiuiCamera","MIUICamera",
    "MIUIThemeStore","MIUIEmail","wps-lite","SmartHome","XMSFKeeperCN",
    "MIUIAiasstService","AIService","MIUIAICR","MiuiHome","MISettings",
    "MIUIFileExplorer","MIUIContactsT","MIUIScreenshot","MIUIThemeStore",
    "GoogleExtShared","ConfigUpdater","GoogleLocationHistory"
}
TARGET_PACKAGES={
    "com.android.vending":"Google Play Store",
    "com.google.android.gsf":"Google Services Framework",
    "com.google.android.gms":"Google Play services",
    "com.google.android.gsf.login":"Google Account Manager (legacy name)",
    "com.google.android.googlequicksearchbox":"Google Search",
}
MAX_FILE=650*1024*1024

def run(cmd,timeout=75):
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",
                         errors="replace",timeout=timeout)
        return {"code":r.returncode,"stdout":r.stdout,"stderr":r.stderr[-2000:]}
    except (subprocess.TimeoutExpired,OSError) as e:
        return {"code":None,"stdout":"","stderr":str(e)[:1000]}

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""):h.update(block)
    return h.hexdigest()

def find_files(directory, extensions):
    """Use native find rather than Python Path.rglob/stat per file on a slow Windows bind mount."""
    expr=["find",str(directory),"-type","f","("]
    for i,ext in enumerate(extensions):
        if i:expr.append("-o")
        expr += ["-iname","*"+ext]
    expr += [")","-print0"]
    r=subprocess.run(expr,capture_output=True,timeout=130)
    if r.returncode!=0:
        raise RuntimeError("Native find failed for "+str(directory)+": "+r.stderr.decode("utf-8","replace")[:500])
    return [Path(os.fsdecode(b)) for b in r.stdout.split(b"\x00") if b]

def attributes(manifest):
    """Get selected manifest attributes plus service declarations from aapt xmltree output."""
    shared=None
    components=defaultdict(list)
    libraries=[]
    stack=[]
    for line in manifest.splitlines():
        m=re.match(r"^(\s*)E: ([\w.-]+) ",line)
        if m:
            depth=len(m.group(1))
            while stack and stack[-1][0]>=depth:stack.pop()
            node={"tag":m.group(2),"name":None,"exported":None,"required":None}
            stack.append((depth,node))
            if node["tag"] in ("activity","activity-alias","service","receiver","provider"):
                components[node["tag"]].append(node)
            if node["tag"] in ("uses-library","uses-static-library"):
                libraries.append(node)
        if not stack:continue
        a=re.match(r"^\s*A: ([\w:.]+)(?:\([^)]+\))?=(.*)$",line)
        if not a:continue
        key,value=a.groups()
        node=stack[-1][1]
        if key=="android:sharedUserId" and node["tag"]=="manifest":
            match=re.search(r'="([^"]+)"',line)
            if match:shared=match.group(1)
        if key=="android:name":
            match=re.search(r'="([^"]+)"',line)
            if match:node["name"]=match.group(1)
        if key=="android:exported":
            node["exported"]=value.split(" ",1)[-1]
        if key=="android:required":
            node["required"]=value.split(" ",1)[-1]
    return {"sharedUserId":shared,"components":{key:[{"name":z["name"],"exported":z["exported"]} for z in values] for key,values in components.items()},
            "usesLibraries":[{"name":x["name"],"required":x["required"]} for x in libraries]}

def parse_apk(label,base,path):
    rel=str(path.relative_to(base)).replace("\\","/")
    folder=(path.parts[len(base.parts)] if len(path.parts)>len(base.parts) else "")
    # Use immediate app directory for candidate marking, not filename or heuristics alone.
    segs=path.relative_to(base).parts
    container=next((segs[idx+1] for idx,t in enumerate(segs[:-1]) if t in ("app","priv-app","data-app") and idx+1<len(segs)),"")
    is_priority=container in CANDIDATE_FOLDERS
    res={"partition":label,"relativePath":rel,"apkBytes":path.stat().st_size,
         "sourceRoot":str(base),"container":container,"manifestParsed":False,
         "packageName":None,"versionCode":None,"versionName":None,
         "minSdk":None,"targetSdk":None,"compileSdk":None,
         "languages":[],"hasViResourceConfig":False,
         "permissions":[],"usesLibraries":[],"sharedUserId":None,
         "componentCounts":{},"certSha256":None,"certVerified":None,
         "certCheckError":None,"isPriority":is_priority}
    if path.stat().st_size>MAX_FILE:
        res["error"]="Oversized APK, intentionally skipped"
        return res
    res["sha256"]=sha(path)
    badging=run(["aapt","dump","badging",str(path)],timeout=75)
    res["aaptExitCode"]=badging["code"]
    if badging["code"]!=0:
        res["error"]="aapt badging failed: "+badging["stderr"][:400]
        return res
    t=badging["stdout"]
    pkg=re.search(r"^package: name='([^']+)' versionCode='([^']*)' versionName='([^']*)'(.*)$",t,re.MULTILINE)
    if pkg:
        res["packageName"],res["versionCode"],res["versionName"]=pkg.group(1,2,3)
        compile_match=re.search(r"compileSdkVersion='(\d+)'",pkg.group(4))
        if compile_match:res["compileSdk"]=int(compile_match.group(1))
        res["manifestParsed"]=True
    else:
        res["error"]="aapt produced no package declaration"
    for key,needle in [("minSdk",r"^sdkVersion:'([^']+)'"),
                       ("targetSdk",r"^targetSdkVersion:'([^']+)'")]:
        m=re.search(needle,t,re.MULTILINE)
        if m:res[key]=m.group(1)
    res["permissions"]=sorted(set(re.findall(r"^uses-permission: name='([^']+)'",t,re.MULTILINE)))
    m=re.search(r"^locales:\s*(.+)$",t,re.MULTILINE)
    if m:
        res["languages"]=re.findall(r"'([^']+)'",m.group(1))
        res["hasViResourceConfig"]=any(v=="vi" or v.startswith("vi-") or v.startswith("vi_") for v in res["languages"])
    res["usesLibraries"]=sorted(set(re.findall(r"^uses-library(?:-not-required)?: name='([^']+)'",t,re.MULTILINE)))
    if is_priority:
        tree=run(["aapt","dump","xmltree",str(path),"AndroidManifest.xml"],timeout=90)
        res["xmltreeExitCode"]=tree["code"]
        if tree["code"]==0:
            props=attributes(tree["stdout"])
            res["sharedUserId"]=props["sharedUserId"]
            res["componentCounts"]={key:len(v) for key,v in props["components"].items()}
            res["components"]=props["components"]
            res["usesLibraries"]=sorted(set(res["usesLibraries"]+[x["name"] for x in props["usesLibraries"] if x["name"]]))
        else:res["xmltreeError"]=tree["stderr"][:300]
        cert=run(["apksigner","verify","--print-certs",str(path)],timeout=90)
        res["certVerified"]=(cert["code"]==0)
        found=re.search(r"Signer #1 certificate SHA-256 digest:\s*([0-9a-f]{64})",cert["stdout"],re.IGNORECASE)
        if found:res["certSha256"]=found.group(1).lower()
        if cert["code"]!=0:res["certCheckError"]=cert["stderr"][:350]
    return res

def reference_inventory(records):
    """Look for explicit package-name references in XML/config/init (does not prove dynamic dependency absence)."""
    packages={r["packageName"] for r in records if r["isPriority"] and r["packageName"]}
    subset=set(packages)|set(TARGET_PACKAGES)
    pattern=re.compile("|".join(re.escape(x) for x in sorted(subset,key=len,reverse=True))) if subset else None
    evidence=defaultdict(list)
    indexed_files=0
    config_total=0
    for group,root in SOURCE_ROOTS.items():
        for sub in ("etc","framework"):
            dir=root/sub
            if not dir.is_dir():continue
            for f in find_files(dir,(".xml",".rc",".prop",".conf",".json")):
                if f.stat().st_size>4*1024*1024:continue
                indexed_files+=1
                data=f.read_bytes()
                # skip opaque binary (CIL/compiled XML not considered usable as text)
                if b"\x00" in data[:4096]:continue
                text=data.decode("utf-8","replace")
                config_total+=1
                if not pattern:continue
                terms=set(pattern.findall(text))
                rel=str(f.relative_to(root)).replace("\\","/")
                for term in terms:
                    if len(evidence[term])<80:
                        evidence[term].append({"partition":group,"path":rel})
    return {"configFilesVisited":indexed_files,"textFilesScanned":config_total,
            "referencesByPackage":dict(evidence),
            "limitations":["Text-only exact package-name matches, not DEX or native-ELF dependency analysis",
                           "Compiled Android binary XML and missing vendor/odm extraction excluded",
                           "No hit is NOT proof app is safe to delete"]}

def format_report(out):
    lines=["# HyperOS 4 munch — APK manifest and internationalization inventory (offline)","",
      "**Read-only source audit: no APK executed, no APK removed, no image rebuilt or flashed.**","",
      "## Coverage","","| Partition source | APK files | Parsed packages | Has vi resource config |",
      "|---|---:|---:|---:|"]
    for group in SOURCE_ROOTS:
        items=[x for x in out["apkFiles"] if x["partition"]==group]
        lines.append(f"| {group} | {len(items)} | {sum(x['manifestParsed'] for x in items)} | {sum(x['hasViResourceConfig'] for x in items)} |")
    t=out["totals"]
    lines.extend(["",f"**Total:** {t['apkFiles']} APK files, {t['parsed']} parsed, {t['failed']} failures, {t['priority']} priority candidates.", "",
      "**Important:** vi locale configuration only signals potential string resources; it is not proof of complete Vietnamese UI or working Android 17 service integration.",
      "","## Google components in inventoried partitions","",
      "| Package | Purpose | Donor APK matches | Stock matches |",
      "|---|---|---|---|"])
    for name,desc in TARGET_PACKAGES.items():
        matches=[x for x in out["apkFiles"] if x["packageName"]==name]
        donor=[x["partition"]+"/"+x["relativePath"] for x in matches if x["partition"].startswith("donor-")]
        stock=[x["partition"]+"/"+x["relativePath"] for x in matches if x["partition"].startswith("stock-")]
        lines.append("| "+name+" | "+desc+" | "+(", ".join(donor) if donor else "**not found within scoped partitions**")+" | "+(", ".join(stock) if stock else "not found")+" |")
    lines.extend(["","## Risk-ranked preliminary candidates (donor)","",
       "These are candidates for further investigation, **not a removal manifest**.","",
       "| Folder | APK package | Partition | vi config | sharedUserId | Manifest XML exact package references | Triage |",
       "|---|---|---|---|---|---:|---|"])
    for x in out["priority"]:
        refs=out["references"]["referencesByPackage"].get(x["packageName"],[]) if x["packageName"] else []
        lines.append("| "+x["container"].replace("|","/")+" | "+str(x["packageName"] or "UNKNOWN")+" | "+
                     x["partition"]+" | "+("yes" if x["hasViResourceConfig"] else "no/unknown")+" | "+
                     str(x["sharedUserId"] or "—")+" | "+str(len(refs))+" | "+x["triage"]+" |")
    lines.extend(["","## Safety limitations","",
        "- aapt badging yields package, SDK, permission and language configuration metadata, not proof of complete translation.",
        "- aapt xmltree was analyzed for priority APKs only; apksigner certificate verification was limited to priority APKs.",
        "- Manifest declaration and static XML references are insufficient to prove removal safety; DEX/native code, system server, implicit intents, services, binders and update paths may depend on the package.",
        "- This scope covers donor and stock system/system_ext/product plus donor mi_ext extracted sources, **not** stock vendor/odm or updated APEX, nor runtime /data. An absent package is absent only in the scanned scope.",
        "- Signer SHA256 identifies a key/certificate; Xiaomi key match does not make a lower-API global APK compatible with donor HyperOS 4.",
        "- Source product volume is from original verified donor image; rebuilt product v3 was not changed or independently unpacked by this inventory.",
        "- No installer, boot image, super image or flash permission has been created.",
        "","## Next","",
        "1. Inspect any APKs in original stock vendor/odm, and confirm Google Services Framework/Play Store availability from trustworthy legally redistributable international sources.",
        "2. Resolve replacements for SecurityCenter and ThemeManager with matching package, SDK, privileged permissions and signing chain.",
        "3. Build deeper dependency evidence (XML/DEX/ELF), curate locale and replacements, keep UNKNOWN packages installed.",
        "4. Only then produce a reversible non-flashable test image v4. Physical test requires separate approval and backup/restore plan.",""])
    return "\n".join(lines)

def main():
    for group,root in SOURCE_ROOTS.items():
        if not root.is_dir():raise RuntimeError("Missing source extraction "+group+" "+str(root))
    sources=[]
    for group,root in SOURCE_ROOTS.items():
        # APK content only; original EROFS images mounted RO and untouched.
        matches=find_files(root,(".apk",))
        print("DISCOVERY",group,"APKs",len(matches),flush=True)
        for path in matches:
            sources.append((group,root,path))
    sources.sort(key=lambda x:(x[0],str(x[2])))
    print("DISCOVERED",len(sources),"APKs across",len(SOURCE_ROOTS),"source partitions",flush=True)
    records=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures=[pool.submit(parse_apk,*item) for item in sources]
        for i,f in enumerate(futures,1):
            records.append(f.result())
            if i%75==0:print("PARSED",i,"/",len(sources),flush=True)
    records.sort(key=lambda x:(x["partition"],x["relativePath"]))
    extra=reference_inventory(records)
    priority=[]
    for r in records:
        if not r["partition"].startswith("donor-") or not r["isPriority"]:continue
        refs=extra["referencesByPackage"].get(r["packageName"],[])
        if not r["manifestParsed"] or r.get("xmltreeExitCode")!=0 or not r["certVerified"]:
            triage="UNKNOWN - metadata/signature"
        elif r["sharedUserId"]:
            triage="KEEP REVIEW - shared UID"
        elif refs:
            triage="KEEP REVIEW - text reference"
        elif r["relativePath"].startswith("data-app/"):
            triage="CANDIDATE ONLY - no source XML match"
        else:
            triage="KEEP REVIEW - system app"
        priority.append({**r,"triage":triage})
    priority.sort(key=lambda x:(x["container"],x["partition"],x["relativePath"]))
    counts={"apkFiles":len(records),"parsed":sum(x["manifestParsed"] for x in records),
            "failed":sum(not x["manifestParsed"] for x in records),"priority":len(priority),
            "signedPriorityPass":sum(x["certVerified"] is True for x in priority)}
    output={"status":"SOURCE_APK_MANIFEST_INVENTORY_ONLY_NOT_REMOVAL_APPROVAL",
            "sourceModified":False,"imagesModified":False,"phoneModified":False,
            "scope":list(SOURCE_ROOTS.keys()),"totals":counts,"apkFiles":records,
            "priority":priority,"references":extra}
    txt=format_report(output)
    out=Path("/out")
    if not out.is_dir():raise RuntimeError("Report output path not mounted")
    json_path=out/"globalization-apk-inventory-v1.json"
    md_path=out/"globalization-apk-inventory-v1.md"
    if "--verify" in sys.argv:
        old=json.loads(json_path.read_text(encoding="utf-8"))
        if output!=old or md_path.read_text(encoding="utf-8")!=txt:
            raise RuntimeError("Repeat source APK inventory differs from persisted result")
        print("PASS repeat APK SHA256 and metadata inventory",flush=True)
        return
    if json_path.exists() or md_path.exists():raise RuntimeError("Refuse overwrite prior inventory")
    with json_path.open("x",encoding="utf-8") as f:
        json.dump(output,f,indent=2,ensure_ascii=False);f.write("\n")
    with md_path.open("x",encoding="utf-8") as f:f.write(txt)
    print("REPORT SAVED",json_path,"counts",counts,"refs",extra["textFilesScanned"],flush=True)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
