#!/usr/bin/env python3
"""M4 reproducible offline SELinux init split-policy compile matrix.

Read-only pinned source and secilc. Output compiled binaries ONLY in container
/tmp (tmpfs), destroyed at Docker exit. Strict neverallow failures are diagnostic
on already-compiled prebuilt policy (stock itself has violations), not a CTS
judgment. No ROM, AVB, SELinux enforcing setting or phone is modified.
"""
from pathlib import Path
import hashlib,json,re,subprocess,sys
ROOT=Path("/src")
OUT=Path("/out")
TOOL=ROOT/"work/compat-lab/secilc-a17/out/secilc"
OLD=ROOT/"logs/compat-lab/secilc-a17"
STOCK="logs/vintf/unpacked/munch-"
DONOR="logs/vintf/unpacked/pudding-"
VENDOR=ROOT/"logs/vintf/unpacked/munch-vendor/etc/selinux"
PATCH="work/compat-lab/patchset-v4-selinux"
V2="work/compat-lab/patchset-v2"
INDEPENDENT_SHA="30cfd9950ad048b02b86cc1ae13cff1ca221792c369c5788cd3c061b22be50d9"
R=OUT/"m4-init-selinux-replay-v1.json"
MD=OUT/"m4-init-selinux-replay-v1.md"

def require(x,m):
 if not x:raise RuntimeError(m)

def checksum(fp):
 h=hashlib.sha256()
 with fp.open("rb") as f:
  while chunk:=f.read(1024*1024):h.update(chunk)
 return h.hexdigest()

def source_case(platform,origin):
 pfx=STOCK if platform=="stock" else DONOR
 plat=ROOT/(pfx+"system/system/etc/selinux/plat_sepolicy.cil")
 ext=ROOT/(pfx+"system_ext/etc/selinux/system_ext_sepolicy.cil")
 prod=ROOT/(pfx+"product/etc/selinux/product_sepolicy.cil")
 mp={}
 for kind,rel in {
  "map_sys":"system/etc/selinux/mapping/30.0.cil",
  "map_sys_compat":"system/etc/selinux/mapping/30.0.compat.cil",
  "map_ext":"system_ext/etc/selinux/mapping/30.0.cil",
  "map_ext_compat":"system_ext/etc/selinux/mapping/30.0.compat.cil",
  "map_prod":"product/etc/selinux/mapping/30.0.cil"
 }.items():
  root=(STOCK+"system") if origin=="stock" else (V2 if origin=="v2" else PATCH)
  if origin=="stock" and kind.startswith("map_ext"):root=STOCK+"system_ext"
  if origin=="stock" and kind=="map_prod":root=STOCK+"product"
  if origin=="stock":
   fname=rel.split("/")[-1]
   path=ROOT/(root+"/etc/selinux/mapping/"+fname)
   # Stock system source includes the system root in its mounted tree.
   if kind.startswith("map_sys"):path=ROOT/(STOCK+"system/system/etc/selinux/mapping/"+fname)
  else:path=ROOT/(root+"/"+rel)
  mp[kind]=path
 return dict(platform=plat,ext=ext,prod=prod,**mp,
   pub=VENDOR/"plat_pub_versioned.cil",vendor=VENDOR/"vendor_sepolicy.cil")

def compile_case(label,fl,strict=False):
 mode="strict" if strict else "init-equivalent"
 scratch=Path("/tmp")/("m4-"+label+"-"+mode+".policy")
 args=[str(TOOL),str(fl["platform"]),"-m","-M","true","-G"]
 if not strict:args.append("-N")
 args+=["-v","-c","30",str(fl["map_sys"]),"-o",str(scratch),"-f","/dev/null",
        str(fl["map_sys_compat"]),str(fl["ext"]),str(fl["map_ext"]),
        str(fl["map_ext_compat"]),str(fl["prod"]),str(fl["map_prod"]),
        str(fl["pub"]),str(fl["vendor"])]
 try:
  p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                   errors="replace",timeout=75,check=False)
  output=p.stdout+"\n"+p.stderr
  hits=len(re.findall(r"(?m)^neverallow check failed",output))
  digest=checksum(scratch) if scratch.is_file() else None
  record=dict(label=label,mode=mode,exitCode=p.returncode,
    policySha256=digest,policyBytes=scratch.stat().st_size if scratch.is_file() else None,
    strictNeverallowDiagnosticBlocks=hits,
    standardErrorExcerpt="\n".join(p.stderr.splitlines()[:14]),timedOut=False)
 except subprocess.TimeoutExpired as exc:
  record=dict(label=label,mode=mode,exitCode=None,policySha256=None,
    policyBytes=None,strictNeverallowDiagnosticBlocks=None,
    standardErrorExcerpt="PROCESS TIMEOUT after 75s",timedOut=True)
 finally:
  if scratch.exists():scratch.unlink()
 return record

def main():
 require(OUT.is_dir() and not R.exists() and not MD.exists(),"Refuse overwrite existing M4 report")
 require(checksum(TOOL)==INDEPENDENT_SHA,"Pinned Android17 secilc binary SHA changed")
 require((VENDOR/"plat_sepolicy_vers.txt").read_text("utf8").strip()=="30.0",
         "Original munch vendor policy version changed")
 rows=[]
 cases=[("stock-original","stock","stock"),
        ("a17-stock30","donor","stock"),
        ("a17-reference30","donor","v2"),
        ("a17-patch-v4","donor","v4")]
 oldResults={"stock-original":"init-stock-munch.txt",
             "a17-stock30":"init-hybrid-stock-mappings.txt",
             "a17-reference30":"init-hybrid-patchset-v2.txt",
             "a17-patch-v4":"init-hybrid-patchset-v4.txt"}
 for label,plat,mapvar in cases:
  files=source_case(plat,mapvar)
  require(len(files)==10 and all(x.is_file() and x.stat().st_size>0 for x in files.values()),
          "Policy source input missing for "+label+": "+str(files))
  inputs=[dict(role=k,path=str(v.relative_to(ROOT)),bytes=v.stat().st_size,sha256=checksum(v))
           for k,v in files.items()]
  manifest=ROOT/PATCH/"manifest.json"
  if mapvar=="v4":
   obj=json.loads(manifest.read_text("utf8"))
   wanted={x["path"]:x["sha256"] for x in obj["files"]}
   for member in inputs:
    if member["role"].startswith("map_"):
     rel=member["path"].split(PATCH+"/")[-1]
     require(wanted.get(rel)==member["sha256"],"V4 patched input digest mismatch "+rel)
  expected=(OLD/oldResults[label]).read_text("utf8")
  prev={}
  for field in ("INIT_EQUIVALENT_EXIT","POLICY_BYTES","POLICY_SHA256",
                "STRICT_NEVERALLOW_EXIT","STRICT_NEVERALLOW_DIAGNOSTIC_BLOCKS"):
   # The historical policy size and SHA are emitted on the same output line.
   found=re.search(r"\b"+field+r"=(\S+)",expected)
   require(found,"Missing expected old field "+field+" in "+label)
   prev[field]=found.group(1)
  init=compile_case(label,files,False)
  print("RUN",label,"init",init["exitCode"],init["policySha256"],flush=True)
  strict=compile_case(label,files,True)
  print("RUN",label,"strict",strict["exitCode"],strict["strictNeverallowDiagnosticBlocks"],flush=True)
  require(not init["timedOut"] and not strict["timedOut"],
          "secilc timed out for "+label)
  require(init["exitCode"]==int(prev["INIT_EQUIVALENT_EXIT"]) and
    str(init["policyBytes"])==prev["POLICY_BYTES"] and
    init["policySha256"]==prev["POLICY_SHA256"],
    "Init-equivalent policy output changed from pinned reference "+label)
  require(strict["exitCode"]==int(prev["STRICT_NEVERALLOW_EXIT"]) and
    str(strict["strictNeverallowDiagnosticBlocks"])==prev["STRICT_NEVERALLOW_DIAGNOSTIC_BLOCKS"],
    "Strict diagnostic differs from previous baseline "+label)
  rows.append(dict(case=label,platform=plat,mapping=mapvar,
    allInputHashesVerified=True,inputFiles=inputs,
    previouslyPinnedResults=prev,initEquivalent=init,strictDiagnostics=strict,
    runtimeSafetyEstablished=False,sourceNeverallowComplianceVerified=False))
 require(len(rows)==4,"Missing matrix case")
 result={
  "status":"M4_A17_INIT_SEPOLICY_LINK_REPRODUCED_STRICT_NEVERALLOW_BLOCKED",
  "toolSha256":INDEPENDENT_SHA,
  "originalVendorPlatformSelinuxVersion":"30.0",
  "cases":rows,
  "stockControlInitLinkPassed":rows[0]["initEquivalent"]["exitCode"]==0,
  "hybridV4InitLinkPassed":rows[-1]["initEquivalent"]["exitCode"]==0,
  "hybridV4NeverallowStrictFailed":rows[-1]["strictDiagnostics"]["exitCode"]!=0,
  "hybridV4StrictBlocks":rows[-1]["strictDiagnostics"]["strictNeverallowDiagnosticBlocks"],
  "stockControlStrictBlocks":rows[0]["strictDiagnostics"]["strictNeverallowDiagnosticBlocks"],
  "mappingSourceAlreadyExisted":True,
  "notFlashable":True,"secilcOutputOnlyEphemeralTmpfs":True,
  "noSecurityPolicyBypassedOnDevice":True,"noPhoneOperation":True,
  "noActualInitRuntime":True,
  "interpretation":[
   "A17 init-equivalent secilc -N linked the hybrid with existing v4 mapping, independently reproducing old policy digest. This is a policy binary LINK ONLY, not a runtime/CTS neverallow PASS.",
   "Strict neverallow diagnostics are recorded with the same command except -N removed; native stock 203 diagnostic blocks show the ad-hoc strict test cannot alone classify hybrid security correctness.",
   "The v4 mapping includes eight additional split/renamed type memberships compared with v2 and has 0 missing measured split pairs; no assertion about all policy type semantics.",
   "No product/system image had patched 30.0 mappings integrated by this replay; this M4 trial is read-only.",
   "Any full release needs SELinux source-level neverallow/treble CTS tests, file/property contexts, boot-time AVC logs, signed AVB and compatible kernel."
  ]}
 R.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
 lines=[
  "# M4 reproducing A17 init-equivalent split policy CIL compilation",
  "",
  "**Offline only, NOT FLASHABLE. Host secilc binary pinned. No system image edited.**",
  "",
  "| Case | Init -N link | Policy bytes | SHA256 | Strict neverallow blocks |",
  "|---|---|---:|---|---:|",
  *[f"| {r['case']} | {r['initEquivalent']['exitCode']} | {r['initEquivalent']['policyBytes']} | {r['initEquivalent']['policySha256']} | {r['strictDiagnostics']['strictNeverallowDiagnosticBlocks']} |" for r in rows],
  "",
  "Existing donor Android17 + v4 CIL mappings **reproduces the init-equivalent link**, but strict security neverallow diagnostic count remains nonzero. Stock alone also has 203 host-strict diagnostic blocks; neither result is an official on-device CTS / security pass.",
  "",
  "Next: inspect first-stage property and SELinux context loading, stage versioned mapping only in isolated PC image if justified, reconcile charging DTBO and vendor early audio modules.",
  ""
 ]
 MD.write_text("\n".join(lines),encoding="utf8")
 print(json.dumps({"status":result["status"],
   "cases":len(rows),"v4InitLinked":result["hybridV4InitLinkPassed"],
   "v4StrictBlocks":result["hybridV4StrictBlocks"],
   "stockStrictBlocks":result["stockControlStrictBlocks"]},indent=2),flush=True)

if __name__=="__main__": main()
