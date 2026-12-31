#!/usr/bin/env python3
"""Offline source-level CN-app dependency matrix; NO APK/image changes or delete approvals.

Cross-check existing checksum-provenanced manifests and package-name references.
Manifest counts and text refs do NOT cover dynamic DEX/IPC/native dependencies.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "logs" / "compat-lab"
SRC = "globalization-apk-inventory-v1.json"
TRIAGE = "globalization-triage-v1.json"
DATA = "cn-debloat-dependency-audit-v2.json"
REPORT = "cn-debloat-dependency-audit-v2.md"
IME = {"BaiduIME", "SogouIME", "iFlytekIME"}
CORE_REVIEW = {"MIUIFindDeviceCN", "MIUIHuanji", "MIUIVirtualSim", "MIUIYellowPage",
               "MIUIBrowser", "MIUIEmail", "MIUIThemeStore", "SmartHome", "MIUISuperMarket"}
PRIVILEGED_PARTS = ("/priv-app/", "priv-app/")
INTERNATIONAL_IME_IDS = {
    "com.google.android.inputmethod.latin",
    "com.android.inputmethod.latin",
    "com.google.android.inputmethod.latinime",
}
def require(cond, msg):
    if not cond:
        raise RuntimeError(msg)
def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))
def checksum(path):
    obj = hashlib.sha256()
    with path.open("rb") as source:
        while True:
            buf = source.read(1024 * 1024)
            if not buf:break
            obj.update(buf)
    return obj.hexdigest()
def ref_strength(path):
    low = path.lower()
    if "/sysconfig/" in low or "/permissions/" in low or "/init/" in low or low.endswith(".rc"):
        return "POLICY_CONFIG_REFERENCE"
    if "/overlay/" in low or "/framework/" in low or "systemui" in low:
        return "CONFIG_OR_OVERLAY_REFERENCE"
    return "OTHER_TEXT_REFERENCE"

def run():
    raw = load(SRC)
    triage = load(TRIAGE)
    require(raw["totals"]["apkFiles"] == 745, "Source inventory count changed")
    require(triage["counts"]["packageIdsRecovered"] == 743, "Recovered count changed")
    require(triage["counts"]["debloatReviewOnly"] == 21, "Candidate count changed")
    require(triage["counts"]["approvedDeletion"] == 0, "Removal approvals must be zero")
    all_apks = raw["apkFiles"]
    manifest = {(x["partition"], x["relativePath"]):x for x in all_apks}
    refs = raw["references"]["referencesByPackage"]
    candidates = [c for c in triage["candidates"]
                  if c["classification"] == "CHINA_MARKET_DEBLOAT_REVIEW_ONLY"]
    require(len(candidates) == 21, "Candidate list drift")
    known_ids = [x["packageName"] for x in all_apks if x["partition"].startswith("donor-")
                 and x.get("packageName")]
    intl_ime = sorted(INTERNATIONAL_IME_IDS & set(known_ids))
    rows = []
    for c in candidates:
        m = manifest.get((c["partition"], c["path"]))
        require(m and m.get("packageName") == c["packageName"], "Source manifest drift: " + c["folder"])
        require(c.get("certSha256") == m.get("certSha256"), "Signing-audit evidence drift: " + c["folder"])
        require(c["removeApproved"] is False, "Unexpected approval: " + c["folder"])
        links = refs.get(c["packageName"], [])
        donor = [dict(partition=x["partition"], path=x["path"],
                      kind=ref_strength("/" + x["path"]))
                 for x in links if x["partition"].startswith("donor-")]
        stock = [dict(partition=x["partition"], path=x["path"],
                      kind=ref_strength("/" + x["path"]))
                 for x in links if x["partition"].startswith("stock-")]
        counts = m.get("componentCounts") or {}
        public_services = sum(int(counts.get(k, 0)) for k in ("service","provider","receiver"))
        shared = m.get("sharedUserId")
        priv = (m["relativePath"].startswith("priv-app/")
                or "/priv-app/" in m["relativePath"])
        important_refs = [x for x in donor if x["kind"] != "OTHER_TEXT_REFERENCE"]
        notes = []
        if shared: notes.append("Shared UID requires signer/other packages and account/runtime checks")
        if priv: notes.append("Privileged package: verify all permissions and framework service callers")
        if important_refs: notes.append("Donor policy/overlay/config references must be resolved first")
        if public_services: notes.append("Manifest has service/provider/receiver components; inbound IPC not yet traced")
        if c["folder"] in IME:
            notes.append("Input method: no known standard international IME package in scanned donor; replacement/default IME must be tested first")
        if c["folder"] in CORE_REVIEW:
            notes.append("Possible account, payment, restore, browser, theme or other user-facing integration")
        if not donor:
            notes.append("No *textual donor config* match; absence does not rule out DEX/native/runtime use")
        if shared or priv:
            tier="P0_HOLD_PRIVILEGE_OR_SHARED_UID"
        elif c["folder"] in IME or important_refs or c["folder"] in CORE_REVIEW:
            tier="P1_HOLD_DEPENDENCY_OR_REPLACEMENT"
        else:
            tier="P2_REVIEW_STATIC_GAP"
        rows.append({
            "folder": c["folder"], "package":c["packageName"],
            "partition": c["partition"], "path":c["path"],
            "sourceApkSha256": m.get("sha256"),
            "apkBytes":m.get("apkBytes"),"targetSdk":m.get("targetSdk"),
            "signerVerifiedFromPriorInventory":m.get("certVerified"),
            "sharedUserId":shared,"privApp":priv,
            "components":counts,"componentCountServiceProviderReceiver":public_services,
            "usesLibraries":m.get("usesLibraries") or [],
            "requestedPermissionsCount":len(m.get("permissions") or []),
            "donorTextReferences":donor,"stockTextReferences":stock,
            "donorPolicyOrOverlayRefs":len(important_refs),
            "reviewTier":tier,"reasonNotes":notes,
            "reversibleRemovalApproval":False,"runtimeDependencyCleared":False,
        })
    rows.sort(key=lambda r:(r["reviewTier"],r["folder"]))
    tiers=dict(sorted(Counter(r["reviewTier"] for r in rows).items()))
    source_hashes={name:checksum(OUT/name) for name in (SRC, TRIAGE)}
    result={
      "status":"SOURCE_ONLY_DRY_RUN_NO_REMOVALS",
      "basis":source_hashes,
      "donorApks":triage["counts"]["donorApkFiles"],
      "candidates":len(rows),
      "tierCounts":tiers,
      "approvedRemoveCount":0,
      "approvedReplaceCount":0,
      "appVersionsUntouched":True,
      "deviceTouched":False,"imageModified":False,
      "knownInternationalImePackageMatches":intl_ime,
      "imeCoverageUnknown":"Manifest package-ID scan only; dynamic/default/secure IME provisioning unverified",
      "scopeLimits":[
         "Only original APK inventories and textual package references, not new raw APK scanning",
         "No DEX call graph, runtime IPC, linker/native library dependency or AVC denials",
         "Compiled binary XML may not be represented; exported components not proven",
         "No textual references never means deletion is safe",
         "Vendor/odm hardware services and all shared UID app groups retained",
      ],
      "rows":rows
    }
    lines=[
      "# HyperOS4 munch — CN debloat dependencies, source-level v2",
      "",
      "**NO APK approved for deletion or replacement. This is a read-only metadata analysis, not runtime proof.**",
      "",
      "Input provenance: existing source APK inventory and 21-item fail-closed triage; SHA256 of each input recorded in JSON report.",
      "",
      "## Summary",
      "",
      "- Donor APKs already inventoried: " + str(result["donorApks"]),
      "- CN-market review candidates: " + str(len(rows)),
      "- Known international IME package names in donor: " +
      (", ".join(intl_ime) if intl_ime else "none of the three known Latin/Google IME IDs; completeness not proven"),
      "- Review tier counts: " + ", ".join(k+"="+str(v) for k,v in tiers.items()),
      "- Approved removals: **0**.",
      "",
      "| Candidate folder | Real package | Privileged/shared UID | Donor config refs | Manifest services+providers+receivers | Tier |",
      "|---|---|---|---:|---:|---|",
    ]
    for r in rows:
        risk = ("priv-app" if r["privApp"] else "") + (
            "; sharedUID" if r["sharedUserId"] else "")
        lines.append("| "+r["folder"]+" | "+r["package"]+" | "+
                     (risk or "—")+" | "+str(len(r["donorTextReferences"]))+
                     " | "+str(r["componentCountServiceProviderReceiver"])+
                     " | "+r["reviewTier"]+" |")
    lines+=["","## Source-level text references requiring review",""]
    for r in rows:
        if not r["donorTextReferences"]:
            continue
        lines.append("### "+r["folder"]+" — "+r["package"])
        for ref in r["donorTextReferences"][:15]:
            lines.append("- "+ref["partition"]+"/"+ref["path"]+" ("+ref["kind"]+")")
    lines+=["","## Triage consequences","",
      "- P0: shared UID/priv-app — retain; check linked UID packages, signatures, privileged permission grants, providers/services, app ops and security dependencies.",
      "- P1: explicit donor configuration, IME replacement prerequisite, or user-facing integration — retain until an Android17-compatible alternative and DEX/IPC evidence exist.",
      "- P2: no obvious privileged/config dependency in this evidence — still KEEP; requires DEX/native linkage, dynamic intents and boot/runtime testing before any delete.",
      "- All three donor Chinese keyboards remain in place; no safe removal without an installed, defaultable Vietnamese-capable keyboard plus secure input compatibility.",
      "- App-free text search is not a dependency proof: stock refs are shown separately and do not prove the Android17 donor uses them.",
      "- Later compare findings against matched HyperOS3 China/Xiaomi.eu source pair; never blindly port Android16 APKs to Android17.",
      "",
      "## Limits",
      *["- "+x for x in result["scopeLimits"]],
      "",
      "Next: inspect Android17 donor package/DEX integration and necessary replacement IME/Google packages; do not modify ROM images.",
    ]
    path_json = OUT / DATA
    path_md = OUT / REPORT
    if "--verify" in sys.argv:
        require(json.loads(path_json.read_text(encoding="utf-8"))==result,
                "Dependency audit JSON drift")
        require(path_md.read_text(encoding="utf-8")=="\n".join(lines)+"\n",
                "Dependency audit Markdown drift")
        print("PASS_DEBLOAT_DEPENDENCY_SOURCE_AUDIT", tiers, flush=True)
    else:
        require(not path_json.exists() and not path_md.exists(),
                "Refusing to overwrite source audit reports")
        with path_json.open("x", encoding="utf-8") as dest:
            json.dump(result, dest, ensure_ascii=False, indent=2)
            dest.write("\n")
        with path_md.open("x", encoding="utf-8") as dest:
            dest.write("\n".join(lines)+"\n")
        print("SAVED_DEBLOAT_DEPENDENCY_SOURCE_AUDIT", tiers, flush=True)

if __name__=="__main__":
    try:
        run()
    except Exception as e:
        print("FAILED", type(e).__name__, str(e), file=sys.stderr, flush=True)
        sys.exit(1)
