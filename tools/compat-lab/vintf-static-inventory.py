#!/usr/bin/env python3
"""Static XML VINTF gap inventory, NOT equivalent to checkvintf/libvintf."""
import collections
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

LABEL=sys.argv[1] if len(sys.argv)>1 else "v1"
if LABEL not in ("v1","v2"): raise ValueError("Expected v1 or v2 stage label")
BASE=pathlib.Path("/src")
OUT=pathlib.Path("/out")
def files(kind):
    root=BASE/kind/"etc"/"vintf"
    return sorted(root.rglob("*.xml")) if root.exists() else []
def read_file(p):
    try: return ET.parse(p).getroot()
    except ET.ParseError as e: raise ValueError("Invalid XML "+str(p)+": "+str(e))
def local_path(p):return p.relative_to(BASE).as_posix()
def hal_names(root):
    names=[]
    for node in root.findall("hal"):
        name=(node.findtext("name") or "").strip()
        if name:
            names.append({
                "name":name,"format":node.attrib.get("format","hidl"),
                "versions":[(x.text or "").strip() for x in node.findall("version")],
                "fqnames":[(x.text or "").strip() for x in node.findall("fqname")],
                "optional":node.attrib.get("optional","false")=="true"
            })
    return names
inventory={"input":"work/compat-lab/vintf-staging-"+LABEL,"tool":"STATIC XML INVENTORY; not checkvintf",
           "manifests":[],"frameworkMatrices":[],"errors":[],
           "missingParts":["No full kernel config; no runtime APEX device fragments; no AOSP checkvintf result"]}
for partition in ["system","system_ext","product","vendor","odm"]:
    for xml in files(partition):
        root=read_file(xml)
        if root.tag=="manifest":
            inventory["manifests"].append({"source":local_path(xml),"type":root.get("type"),
               "targetLevel":root.get("target-level"),"halEntries":hal_names(root)})
        elif root.tag=="compatibility-matrix" and root.get("type")=="framework":
            inventory["frameworkMatrices"].append({"source":local_path(xml),"level":root.get("level"),
                "requiredHals":[x for x in hal_names(root) if not x["optional"]],
                "optionalHalNames":[x["name"] for x in hal_names(root) if x["optional"]],
                "kernels":sorted({k.attrib.get("version") for k in root.findall("kernel") if k.attrib.get("version")})})
vendorMain=next((x for x in inventory["manifests"] if x["source"]=="vendor/etc/vintf/manifest.xml"),None)
if not vendorMain: raise ValueError("Missing primary device manifest")
target=vendorMain.get("targetLevel")
if not target: raise ValueError("Missing device target-level")
donorMatches=[x for x in inventory["frameworkMatrices"] if x.get("level")==target]
deviceHals={}
for entry in inventory["manifests"]:
    if entry["source"].startswith(("vendor/","odm/")):
        for hal in entry["halEntries"]:
            deviceHals.setdefault(hal["name"],[]).append(hal)
inventory["deviceTargetLevel"]=target
inventory["matchingFrameworkMatrixNames"]=[x["source"] for x in donorMatches]
inventory["matrixAvailable"]=bool(donorMatches)
inventory["vendorHalsCount"]=len(deviceHals)
inventory["levelsPresent"]=sorted(set(x.get("level") or "(unspecified)" for x in inventory["frameworkMatrices"]))
inventory["frameworkMatrixGaps"]=[]
for matrix in inventory["frameworkMatrices"]:
    level=matrix.get("level") or "(unspecified)"
    needed={x["name"] for x in matrix["requiredHals"]}
    optional=set(matrix["optionalHalNames"])
    lacking=sorted(needed-set(deviceHals))
    optional_lacking=sorted(optional-set(deviceHals))
    inventory["frameworkMatrixGaps"].append({
        "level":level,"source":matrix["source"],"requiredPackageNames":len(needed),
        "absentFromStagedDeviceManifest":lacking,"absentCount":len(lacking),
        "optionalPackageNames":len(optional),
        "optionalNotDeclaredByDeviceCount":len(optional_lacking),
        "optionalNotDeclaredByDevice":optional_lacking,
        "kernels":matrix["kernels"]
    })
inventory["evidenceLimitations"]=[
 "HAL name presence is NOT version/instance/transport compatibility.",
 "This only tests XML files staged from filesystem archives; HAL fragments in APEXes, ODM and runtime overlays may be absent.",
 "Generic/optional matrices are not merged according to libvintf rules.",
 "AOSP checkvintf is required for authoritative VINTF compatibility; no fabricated PASS status."
]
OUT.mkdir(parents=True,exist_ok=True)
outfile="vintf-static-inventory"+("-v2" if LABEL=="v2" else "")+".json"
(OUT/outfile).write_text(json.dumps(inventory,indent=2)+"\n",encoding="utf8")
lines=[
 "# Android 17 pudding + munch China: offline VINTF XML inventory",
 "",
 "NOT an official libvintf check. Generated from immutable VINTF staging.",
 "",
 "## Device target FCM and matrices",
 "",
 "- Munch vendor target-level: **"+target+"**.",
 "- Available donor framework levels: "+", ".join(inventory["levelsPresent"])+".",
 "- Matching framework matrix for target-level "+target+": **"+("PRESENT" if donorMatches else "MISSING")+"**.",
 "- Unique device HAL package names in staged manifests: "+str(inventory["vendorHalsCount"])+".",
 "",
 "## Package-name-only comparison (incomplete, does not compare HAL versions)",
 "",
 "| Matrix | Required HAL names | Required names not in device manifest | Optional HAL names | Optional names not in device manifest | Kernel versions |",
 "|---|---:|---:|---:|---:|---|"
]
for row in inventory["frameworkMatrixGaps"]:
    lines.append("| "+row["level"]+" | "+str(row["requiredPackageNames"])+" | "+str(row["absentCount"])+" | "+str(row["optionalPackageNames"])+" | "+str(row["optionalNotDeclaredByDeviceCount"])+" | "+", ".join(str(k) for k in row["kernels"] if k)+" |")
lines += ["","Important: an optional HAL name not declared by a staged device manifest is NOT automatically a compatibility failure, and a present HAL name is NOT proof of matching format, version, instance, or kernel implementation."]
five=next((r for r in inventory["frameworkMatrixGaps"] if r["level"]=="5"),None)
if five:
    lines += ["","## FCM 5 optional HAL inventory",""]
    lines += ["- Optional HAL package names: "+str(five["optionalPackageNames"])+"; optional names not declared in staged device manifest: "+str(five["optionalNotDeclaredByDeviceCount"])+"."]
    lines += ["- These optional entries are informational only; FCM 5 presence does not establish runtime compatibility."]
    lines += ["- "+x for x in five["optionalNotDeclaredByDevice"][:20]]
lines+=["","## Sample missing required HAL names for FCM 7"]
seven=next((r for r in inventory["frameworkMatrixGaps"] if r["level"]=="7"),None)
if seven:
    lines += ["- "+x for x in seven["absentFromStagedDeviceManifest"][:45]]
lines +=["","## Limitations and next gates"]
lines += ["- "+w for w in inventory["evidenceLimitations"]]
lines += ["- Need authentic host checkvintf + complete kernel config and APEX/ODM manifests."]
(OUT/outfile.replace(".json",".md")).write_text("\n".join(lines)+"\n",encoding="utf8")
print("deviceTargetLevel",target,"matchingFrameworkMatrix",bool(donorMatches),"uniqueDeviceHALNames",len(deviceHals))
for row in inventory["frameworkMatrixGaps"]:
    print("FCM",row["level"],"requiredPackages",row["requiredPackageNames"],"missingNameOnly",row["absentCount"],"kernels",row["kernels"])
print("REPORT /out/"+outfile)
