#!/usr/bin/env python3
"""Produce fail-closed app-by-app globalization triage from SHA256-provenanced source audits."""
import json
from pathlib import Path
from collections import Counter
import sys

OUT=Path("/out")
CORE_REPLACE={"MIUISecurityCenter","MIUIThemeManager"}
REVIEW_CN={"BaiduIME","iFlytekIME","SogouIME","MIUISuperMarket",
    "HyperGalleryPluginCn","MIUIXiaoAiSpeechEngine","VoiceAssistProxy",
    "MIUIVirtualSim","MIUIYellowPage","MIUIBrowser","MSA","AnalyticsCore",
    "MINextpay","PaymentService","MIUIFindDeviceCN","MIUIHuanji",
    "OS4VipAccount","MIUIThemeStore","SmartHome","XMSFKeeperCN","MIUIEmail"}
CORE_KEEP={"MIUISecurityAdd","MIUICloudService","MIUIXiaomiAccount",
    "MIUICloudBackup","GmsCore","GooglePlayServicesUpdater","MiuiCamera",
    "MIUICamera","MISettings","MIUIContactsT","MIUIFileExplorer"}
GOOGLE={"com.android.vending","com.google.android.gsf","com.google.android.gms",
    "com.google.android.gsf.login"}
UI_FOLDERS={"MIUISecurityCenter","MIUIThemeManager","MiuiHome","MISettings",
    "MiuiSystemUI","Settings","MiuiCamera","MIUICamera","MIUIContactsT",
    "MIUIFileExplorer","MIUIBrowser"}
def required(x,msg):
    if not x:raise RuntimeError(msg)
def load(name):return json.loads((OUT/name).read_text(encoding="utf-8"))
def main():
    raw=load("globalization-apk-inventory-v1.json")
    aapt2=load("globalization-apk-recovery-v1.json")
    axml=load("globalization-axml-recovery-v1.json")
    vendor=load("stock-vendor-apk-audit-v1.json")
    required(raw["totals"]["apkFiles"]==745 and raw["totals"]["parsed"]==648,"APK baseline mismatch")
    required(aapt2["counts"]["aapt2Recovered"]==72 and
             axml["totals"]["axmlRecovered"]==23 and axml["totals"]["stillUnresolved"]==2,
             "XML recovery provenance mismatch")
    required(len(vendor["vendorApks"])==13 and len(vendor["odmApks"])==0,"Vendor source mismatch")
    meta={(x["partition"],x["relativePath"]):x for x in raw["apkFiles"]}
    for r in aapt2["fallback"]:
        if not r["manifest"] or not r["manifest"]["xmlManifestRecovered"]:continue
        base=meta[(r["partition"],r["relativePath"])]
        required(base["sha256"]==r["sourceSha256"],"aapt2 SHA mismatch")
        required(not base["packageName"],"attempt to override parsed manifest")
        base["packageName"]=r["manifest"]["packageName"]
        base["manifestParsed"]=True
        base["readMethod"]="aapt2"
        base["targetSdk"]=r["manifest"]["targetSdk"]
        base["sharedUserId"]=r["manifest"]["sharedUserId"]
        base["permissions"]=r["manifest"]["requestedPermissions"]
    for r in axml["results"]:
        if r["status"]!="AXML_RECOVERED":continue
        base=meta[(r["partition"],r["relativePath"])]
        required(base["sha256"]==r["sha256"] and not base["packageName"],"AXML provenance mismatch")
        base["packageName"]=r["manifest"]["packageName"]
        base["manifestParsed"]=True
        base["readMethod"]="binary-axml"
        base["sharedUserId"]=r["manifest"]["sharedUserId"]
        base["targetSdk"]=r["manifest"]["targetSdk"]
        base["permissions"]=r["manifest"]["permissions"]
    for r in meta.values():
        if "readMethod" not in r:r["readMethod"]="aapt1" if r["manifestParsed"] else "unresolved"
    required(sum(x["manifestParsed"] for x in meta.values())==743,"Unexpected package identification coverage")
    donor=[x for x in meta.values() if x["partition"].startswith("donor-")]
    stock=[x for x in meta.values() if x["partition"].startswith("stock-")]
    references=raw["references"]["referencesByPackage"]
    candidates=[]
    for x in donor:
        folder=x["container"]
        if folder in CORE_REPLACE:group="REPLACE_WITH_COMPATIBLE_INTERNATIONAL_BUILD"
        elif folder in REVIEW_CN:group="CHINA_MARKET_DEBLOAT_REVIEW_ONLY"
        elif folder in CORE_KEEP:group="KEEP_OR_VALIDATE"
        elif x["packageName"] in GOOGLE:group="GOOGLE_PACKAGE_VALIDATE"
        else:continue
        refs=references.get(x["packageName"],[])
        high_risk=bool(x.get("sharedUserId") or
                       "/priv-app/" in "/"+x["relativePath"] or
                       x["relativePath"].startswith("priv-app/") or
                       refs)
        candidates.append({"folder":folder,"partition":x["partition"],
            "path":x["relativePath"],"packageName":x["packageName"],
            "versionName":x.get("versionName"),"targetSdk":x.get("targetSdk"),
            "hasViResourceConfig":x.get("hasViResourceConfig") if x["readMethod"]=="aapt1" else None,
            "sharedUserId":x.get("sharedUserId"),"certSha256":x.get("certSha256"),
            "certVerified":x.get("certVerified"),"textReferences":len(refs),
            "manifestReadMethod":x["readMethod"],"classification":group,
            "requiresHighRiskReview":high_risk,
            "removeApproved":False,"replaceApproved":False,
            "reason":"Inventory and text references are not runtime dependency proof; no app deletion authorized"})
    candidates.sort(key=lambda x:(x["classification"],x["folder"],x["path"]))
    gms={}
    for pkg in GOOGLE:
        entries=[{"partition":x["partition"],"path":x["relativePath"],"parser":x["readMethod"]}
                 for x in donor if x["packageName"]==pkg]
        gms[pkg]=entries
    ui=[]
    for x in donor:
        if x["container"] not in UI_FOLDERS:continue
        ui.append({"folder":x["container"],"packageName":x["packageName"],
            "source":x["partition"]+"/"+x["relativePath"],
            "targetSdk":x.get("targetSdk"),
            "viConfig":x.get("hasViResourceConfig") if x["readMethod"]=="aapt1" else None,
            "checkedBy":x["readMethod"]})
    ui.sort(key=lambda x:x["folder"])
    counts={"originalApks":len(meta),"donorApkFiles":len(donor),
            "stockApkFiles":len(stock),"packageIdsRecovered":743,
            "unresolvedNonZip":2,"stockVendorApks":len(vendor["vendorApks"]),
            "odmApks":len(vendor["odmApks"]),"priorityCandidates":len(candidates),
            "debloatReviewOnly":sum(x["classification"]=="CHINA_MARKET_DEBLOAT_REVIEW_ONLY" for x in candidates),
            "approvedDeletion":0,"approvedReplacement":0}
    result={"status":"OFFLINE_PACKAGE_TRIAGE_NO_DELETE_NO_IMAGE_BUILD",
            "originalImagesModified":False,"deviceModified":False,
            "releaseGatesUnchanged":True,
            "sources":["globalization-apk-inventory-v1.json",
                       "globalization-apk-recovery-v1.json",
                       "globalization-axml-recovery-v1.json",
                       "stock-vendor-apk-audit-v1.json"],
            "counts":counts,"donorGoogle":gms,"uiCoverage":ui,"candidates":candidates,
            "stockVendorProtect":[{"source":x["source"],"packageName":x["package"]}
                                  for x in vendor["vendorApks"]]}
    lines=["# HyperOS4 munch — internationalization and CN debloat dependency triage v1","",
       "**Review-only report. Zero removals and zero app replacements approved. Not a flashable ROM.**","",
       "## Verified scope","",
       "Original 745 donor/stock APK files; 648 via aapt1, 72 via aapt2, 23 via bounded Android binary AXML => **743 identified package manifests**.",
       "Remaining two filenames in donor mi_ext are not ZIP APK archives. Stock munch vendor EROFS: 13 real APKs; ODM: zero.",
       "Only 42 priority APK files had certificate verification attempted in the first pass. Package identity alone is not trust or install compatibility.","",
       "## Google availability in donor Android17 offline extracts",""]
    for name,items in sorted(gms.items()):
        lines.append("- "+name+": "+("; ".join(y["partition"]+"/"+y["path"] for y in items)
                     if items else "**NO matching APK in scanned donor partitions**"))
    lines+=["",
      "Critical: donor contains a com.android.vending APK under GooglePlayServicesUpdater and GSF in system_ext, but only com.google.android.gms.policy_sidecar_aps in GmsCore folder — not proven complete com.google.android.gms base. Stock Android14 has a GmsCore base; do not transplant it without Android17 compatibility analysis.",
      "Validated Android17 GApps candidates outside firmware: official NikGapps and LineageOS MindTheGapps support API37 ARM64. No package downloaded, signature/installation test or firmware integration performed.",
      "","## Main UI Vietnamese resource configuration","",
      "| Folder | Real package | Source | vi resources metadata | Target SDK |",
      "|---|---|---|---|---|"]
    for x in ui:
        status=("yes" if x["viConfig"] is True else
                "no" if x["viConfig"] is False else "UNKNOWN: parser cannot inspect resources")
        lines.append("| "+x["folder"]+" | "+str(x["packageName"])+" | "+x["source"]+
                     " | "+status+" | "+str(x["targetSdk"])+" |")
    lines+=["","## App-level triage (dry-run only)","",
            "| Folder | Package | Class | Shared UID | Config references | Decision |",
            "|---|---|---|---|---:|---|"]
    for x in candidates:
        lines.append("| "+x["folder"]+" | "+str(x["packageName"])+
                     " | "+x["classification"]+" | "+str(x["sharedUserId"] or "—")+
                     " | "+str(x["textReferences"])+" | **KEEP until validated** |")
    lines+=["","## Protected stock vendor applications",""]
    for x in result["stockVendorProtect"]:
        lines.append("- "+x["source"]+" ("+str(x["packageName"])+") — **KEEP hardware component**")
    lines+=["","## Next engineering actions","",
      "1. Verify exact Android17 GApps source/signatures and compare packages with existing Play Store/GSF to avoid duplicate signature conflicts.",
      "2. Find and verify international SecurityCenter/ThemeManager same-package, API37-compatible builds; both donor originals have Xiaomi signer/shared UID, meaning naive third-party APK replacement is unsafe.",
      "3. Collect Android17-compatible Vietnamese translation resources and validate exact strings and activity-level UI; Settings/SystemUI resource presence still UNKNOWN because older aapt cannot read their resource tables.",
      "4. Perform DEX/ELF/IPC dependency checks before removing CN candidates. In a future separately staged v4, choose the smallest reversible set. Preserve v2/v3 product images.",
      "5. No app deletion/locale build/flash is authorized by this data. Runtime and existing seven hard release blockers remain.",""]
    md="\n".join(lines)
    jp=OUT/"globalization-triage-v1.json"
    mp=OUT/"globalization-triage-v1.md"
    if "--verify" in sys.argv:
        required(json.loads(jp.read_text(encoding="utf-8"))==result,"Triage JSON drift")
        required(mp.read_text(encoding="utf-8")==md,"Triage Markdown drift")
        print("PASS repeatable globalization triage",counts,flush=True)
    else:
        required(not jp.exists() and not mp.exists(),"Refuse to overwrite previous report")
        with jp.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,ensure_ascii=False);f.write("\n")
        with mp.open("x",encoding="utf-8") as f:f.write(md)
        print("SAVED fail-closed globalization triage",counts,flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
