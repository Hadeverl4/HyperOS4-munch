#!/usr/bin/env python3
"""Reproducibly stage ONLY Google Play services base + scoped privileged allowlist + vi-VN property.
This is a SOURCE-ONLY PC test overlay, not for flashing/installing.
Do not execute installer.sh or import blanket Pixel sysconfig / framework / overlays.
"""
from pathlib import Path
import hashlib,io,json,os,re,subprocess,sys,tempfile,xml.etree.ElementTree as ET,zipfile
SRC=Path("/src/downloads/third-party/NikGapps-core-arm64-17-20261119-signed.zip")
AUD=Path("/out/nikgapps-core-apk-source-audit.json")
A0=Path("/out/globalization-apk-inventory-v1.json")
PREFLIGHT=Path("/out/globalization-gmscore-preflight-v1.json")
PROP=Path("/src/work/compat-lab/test-images-v3/overlay-product/etc/build.prop")
STAGE=Path("/work/globalization-v4/overlay-product")
MANIFEST=Path("/out/globalization-v4-overlay-manifest.json")
REPORT=Path("/out/globalization-v4-overlay-report.md")
EXPECTED="bad7cc1627bc10388023bc61b016e6dc49cc68057e525aa93997b2681a4624ba"
MODULE="AppSet/Core/GmsCore.zip"
APK_ENTRY="___priv-app___PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk"
APK_REL="priv-app/PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk"
XML_REL="etc/permissions/privapp-permissions-gmscore-munch.xml"
PROP_REL="etc/build.prop"
XML_SOURCES=(
    "___etc___permissions/com.google.android.gms.xml",
    "___etc___permissions/NikGapps-privapp-permissions-google-p.xml",
    "___etc___permissions/NikGapps-privapp-permissions-google.xml",
)
def need(b,msg):
    if not b:raise RuntimeError(msg)
def digest(f):
    h=hashlib.sha256()
    for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def hash_file(p):
    with p.open("rb") as f:return digest(f)
def serial_xml(elem):
    ET.indent(elem,space="  ")
    return b'<?xml version="1.0" encoding="utf-8"?>\n'+ET.tostring(elem,encoding="utf-8") + b"\n"
def read_props():
    data=PROP.read_bytes()
    need(data.count(b"ro.product.locale=zh-CN")==1 and
         len(re.findall(rb"^ro\.product\.locale=",data,re.M))==1,
         "Cannot safely make locale vi-VN in original preserved v3 product build.prop")
    need(data.count(b"ro.sf.lcd_density=440")==1 and
         data.count(b"persist.miui.density_v2=440")==1,
         "Munch hardware density baseline changed")
    return data.replace(b"ro.product.locale=zh-CN",b"ro.product.locale=vi-VN",1)
def requested_permissions(apk):
    try:
        p=subprocess.run(["aapt","dump","badging",str(apk)],capture_output=True,
                         text=True,encoding="utf-8",errors="replace",timeout=125)
    except Exception as e:raise RuntimeError("aapt AndroidManifest permission scan failed "+str(e))
    need(p.returncode==0,"Google Play services APK aapt returned nonzero")
    m=re.search(r"^package: name='([^']+)'",p.stdout,re.M)
    need(m and m.group(1)=="com.google.android.gms","GMS package identity unexpectedly changed")
    return set(re.findall(r"^uses-permission: name='([^']+)'",p.stdout,re.M))
def create(stage):
    audits=json.loads(AUD.read_text(encoding="utf-8"))
    base=json.loads(A0.read_text(encoding="utf-8"))
    pre=json.loads(PREFLIGHT.read_text(encoding="utf-8"))
    need(audits["officialSha256"]==EXPECTED and pre["officialOuterSha256"]==EXPECTED,
         "Source audit mismatch")
    need(pre["imageModified"]==False and pre["approvedGmsCoreIntegration"]==False,
         "Preflight status changed")
    need(base["totals"]["apkFiles"]==745,"Donor source identity changed")
    need(not any(x["partition"].startswith("donor-") and x["packageName"]=="com.google.android.gms"
                 for x in base["apkFiles"]),"Donor GMS base already exists")
    need(SRC.is_file() and hash_file(SRC)==EXPECTED,"Official source outer ZIP hash mismatch")
    expected_apk=next(x for x in audits["apks"] if x["package"]=="com.google.android.gms")
    need(expected_apk["signed"] and expected_apk["targetSdk"]=="36","GMS APK signer or target SDK not verified")
    targetapk=stage/APK_REL
    targetprop=stage/PROP_REL
    targetxml=stage/XML_REL
    need(not any(p.exists() for p in (targetapk,targetprop,targetxml)),"Refuse overwrite existing overlay")
    need(not MANIFEST.exists() and not REPORT.exists(),"Refuse overwrite existing manifest")
    xml_nodes=[]
    source_evidence={}
    with zipfile.ZipFile(SRC) as outer:
        need(outer.testzip() is None,"Outer source ZIP CRC failed")
        nested=outer.read(MODULE)
        with zipfile.ZipFile(io.BytesIO(nested)) as z:
            need(z.testzip() is None,"Nested source ZIP CRC failed")
            for x in XML_SOURCES:
                raw=z.read(x)
                source_evidence[x]=hashlib.sha256(raw).hexdigest()
                root=ET.fromstring(raw)
                need(root.tag=="permissions","Unexpected source privileged permission XML root")
                for node in root.findall("privapp-permissions"):
                    if node.get("package")!="com.google.android.gms":continue
                    for child in node:
                        need(child.tag in ("permission","deny-permission") and child.get("name"),
                             "Unexpected permission grant tag in original source")
                        xml_nodes.append({"tag":child.tag,"name":child.get("name"),"source":x})
            targetapk.parent.mkdir(parents=True,exist_ok=True)
            with z.open(APK_ENTRY) as src, targetapk.open("xb") as dst:
                h=hashlib.sha256()
                while True:
                    part=src.read(1024*1024)
                    if not part:break
                    dst.write(part);h.update(part)
            need(h.hexdigest()==expected_apk["sha256"],"GmsCore APK differs from signed official source")
    requested=requested_permissions(targetapk)
    # Only permissions actually requested by this APK may receive a privilege grant.
    allowed={}
    for x in xml_nodes:
        if x["name"] not in requested:continue
        old=allowed.get(x["name"])
        need(old is None or old==x["tag"],"Conflicting grant/deny "+x["name"])
        allowed[x["name"]]=x["tag"]
    need(len(allowed)>=20,"Unexpectedly few Google requested privileged grants")
    xml=ET.Element("permissions")
    block=ET.SubElement(xml,"privapp-permissions",{"package":"com.google.android.gms"})
    for name,tag in sorted(allowed.items()):
        ET.SubElement(block,tag,{"name":name})
    rawxml=serial_xml(xml)
    prop=read_props()
    targetxml.parent.mkdir(parents=True,exist_ok=True)
    targetprop.parent.mkdir(parents=True,exist_ok=True)
    with targetxml.open("xb") as f:f.write(rawxml)
    with targetprop.open("xb") as f:f.write(prop)
    files=[]
    for r in (APK_REL,XML_REL,PROP_REL):
        path=stage/r
        files.append({"path":r,"sha256":hash_file(path),"bytes":path.stat().st_size})
    report={"status":"OFFLINE_GLOBALIZATION_V4_OVERLAY_ONLY_NOT_FLASHABLE",
            "sourceOfficialZipSha256":EXPECTED,
            "sourceGmsCoreSignerSha256":expected_apk["certSha256"],
            "sourceApkSha256":expected_apk["sha256"],
            "sourcePermissionXmlSha256":source_evidence,
            "sourcePermissionsAcross3Xml":len(xml_nodes),
            "appRequestedPermissionCount":len(requested),
            "scopedGrants":len(allowed),
            "allowlistAllGrantsRequestedByApk":True,
            "propertyLocale":"vi-VN",
            "regionalPropertyUnchanged":"ro.miui.build.region=cn in mi_ext v2 (NOT adapted yet)",
            "originalImageModified":False,"deviceModified":False,
            "newImageBuilt":False,"apksInstalled":False,
            "apkSignedSourceVerified":True,
            "excludedGappsComponents":["GooglePlayStore","GoogleServicesFramework","Pixel-specific sysconfig",
                "Unrelated NikGapps default permissions","NikGapps installer scripts",
                "GmsCoreOverlay APK signed with independent overlay certificate"],
            "files":files}
    md=["# Experimental v4 globalization source overlay — NOT an image or flashable ROM","",
       "Staged official sha256-verified Google Play services base APK (only) and a scoped single-package privileged-permissions XML. Existing donor Play Store, GSF, GmsCore policy sidecar and original certs are not touched.",
       "Added desired initial product property ro.product.locale=vi-VN; system build.prop still zh-CN, mi_ext region still cn; full Vietnamese UX is NOT proven.",
       "","## Files","",
       "| Relative path in product | Bytes | SHA256 |","|---|---:|---|"]
    md.extend("| "+f["path"]+" | "+str(f["bytes"])+" | "+f["sha256"]+" |" for f in files)
    md.extend(["","GMS requests "+str(len(requested))+" permissions; filtered XML contains "+
        str(len(allowed))+" unique requested grant/deny entries (selected from "+str(len(xml_nodes))+
        " official-source grants). Only target com.google.android.gms is granted.",
        "Do not copy broad Pixel/Nexus sysconfig or overwrite original google.xml/fs-verity certs.",
        "**Unverified:** runtime Play sign-in, exact Android17 privileged classification, Qualcomm HAL interaction, Android locale precedence, full vi UI, app store updates, camera, CTS.",
        "Image v2/v3 and original donor remain unchanged; app not installed and no phone modifications.",""])
    return report,"\n".join(md)
def main():
    if "--verify" in sys.argv:
        data=json.loads(MANIFEST.read_text(encoding="utf-8"))
        need(data["status"]=="OFFLINE_GLOBALIZATION_V4_OVERLAY_ONLY_NOT_FLASHABLE",
             "Overlay provenance state unexpected")
        need(data["sourceOfficialZipSha256"]==hash_file(SRC),"Official source ZIP drift")
        for row in data["files"]:
            p=STAGE/row["path"]
            need(p.is_file() and p.stat().st_size==row["bytes"] and hash_file(p)==row["sha256"],
                 "Staged file changed "+row["path"])
        need((STAGE/PROP_REL).read_bytes().count(b"ro.product.locale=vi-VN")==1,
             "Locale stage drift")
        node=ET.parse(STAGE/XML_REL).getroot()
        blocks=node.findall("privapp-permissions")
        need(len(blocks)==1 and blocks[0].get("package")=="com.google.android.gms",
             "Allowlist may grant unrelated packages")
        need(len(blocks[0])==data["scopedGrants"],"Scoped grant count changed")
        print("PASS immutable GMS APK and vi-VN source-only stage",len(data["files"]),flush=True)
        return
    need(not STAGE.exists(),"Refuse stage directory overwrite")
    data,md=create(STAGE)
    with MANIFEST.open("x",encoding="utf-8") as f:json.dump(data,f,indent=2,ensure_ascii=False);f.write("\n")
    with REPORT.open("x",encoding="utf-8") as f:f.write(md)
    print("STAGED GLOBALIZATION v4 source",data["scopedGrants"],"grants",
          [f["path"] for f in data["files"]],flush=True)
if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
