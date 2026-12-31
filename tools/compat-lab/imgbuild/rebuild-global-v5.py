#!/usr/bin/env python3
"""Rebuild test-only product v5 from the existing product v4 EROFS plus 1 Google-signed Gboard APK.

Safety: offline only, no super, no boot, no AVB and no device modifications.
Do not execute Gboard. Do not overwrite product v4 or any original source.
"""
import hashlib, json, os, shutil, stat, subprocess, sys
from pathlib import Path

ROOT = Path("/b/product-v5")
SOURCE = Path("/in/product.img")
OVERLAY = Path("/overlay/app/LatinImeGoogle/LatinImeGoogle.apk")
STAGE = Path("/stage/gboard-stage-v1.json")
OUT = Path("/out/product.img")
REPORT = Path("/out/product.report.json")
BEFORE = Path("/out/product.manifest-before.json")
AFTER = Path("/out/product.manifest-after.json")
TS = 1230768000
UUID = "7db39a7c-bc3d-5265-abb0-af89e190c252"
SOURCE_SHA = "5e3549df531115de6c08ad9ca70be0f8d4d93223fb8a0dee77f99963ef2cf1e1"
GBOARD_SHA = "3099262121a201dcb2ae7e185bee6b2057287a5aeffae4be0e30f537e505e5b3"

def check(v, reason):
    if not v: raise RuntimeError(reason)

def run(*command):
    p=subprocess.run(command,capture_output=True,text=True,timeout=3600)
    if p.returncode:
        raise RuntimeError("command failed "+str(command)+"\n"+(p.stdout+p.stderr)[-1400:])
    return p.stdout+p.stderr

def sha256(file):
    h=hashlib.sha256()
    with open(file,"rb") as f:
        while True:
            data=f.read(4*1024*1024)
            if not data:break
            h.update(data)
    return h.hexdigest()

def safe(root,relative):
    parts=relative.split("/")
    check(parts and all(x not in ("",".","..") and "\\" not in x for x in parts),"Unsafe relative path "+relative)
    path=os.path.realpath(os.path.join(root,relative))
    check(os.path.commonpath((os.path.realpath(root),path))==os.path.realpath(root),"Escaping root")
    return path

def snapshot(root):
    found={}
    for dirpath,dirs,files in os.walk(root):
        for name in dirs+files+["."]:
            path=os.path.normpath(os.path.join(dirpath,name))
            if name=="." and path != os.path.normpath(root): continue
            st=os.lstat(path)
            rel=os.path.relpath(path,root)
            entry={"mode":oct(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,
                   "xattr":{x:os.getxattr(path,x,follow_symlinks=False).hex()
                            for x in sorted(os.listxattr(path,follow_symlinks=False))}}
            if stat.S_ISREG(st.st_mode):
                entry["size"]=st.st_size
                entry["sha256"]=sha256(path)
            elif stat.S_ISLNK(st.st_mode):
                entry["link"]=os.readlink(path)
            found[rel]=entry
    return found

def xattr_meta(path):
    return {"label":os.getxattr(path,"security.selinux"),
            "stat":os.lstat(path)}

def apply_meta(dest,template):
    m=xattr_meta(template)
    st=m["stat"]
    os.chown(dest,st.st_uid,st.st_gid)
    os.chmod(dest,stat.S_IMODE(st.st_mode))
    os.setxattr(dest,"security.selinux",m["label"])
    os.utime(dest,(TS,TS))
    return m["label"].rstrip(b"\0").decode()

def main():
    for f in (SOURCE,OVERLAY,STAGE):check(f.is_file(),f"Missing input: {f}")
    for f in (OUT,REPORT,BEFORE,AFTER):check(not f.exists(),f"Refuse overwrite: {f}")
    check(SOURCE.stat().st_size==4426354688,"Unexpected product v4 image size")
    source_sha=sha256(SOURCE)
    check(source_sha==SOURCE_SHA,"Source product v4 SHA256 changed")
    stage=json.loads(STAGE.read_text(encoding="utf8"))
    check(stage.get("status")=="NON_FLASHABLE_GBOARD_ONLY_STAGED_PC_RESEARCH","Invalid Gboard staging status")
    check(stage.get("stagedSha256")==GBOARD_SHA and stage.get("sourceSha256")==GBOARD_SHA,"Staged Gboard manifest mismatch")
    check(OVERLAY.stat().st_size==81035948 and sha256(OVERLAY)==GBOARD_SHA,"Staged Gboard source corrupted")
    print("SOURCE_HASH_PASS",source_sha,flush=True)
    print("GBOARD_HASH_PASS",GBOARD_SHA,flush=True)
    check(not ROOT.exists(),"Refuse pre-existing scratch dir")
    ROOT.mkdir(parents=True)
    base=ROOT/"root"
    run("fsck.erofs","--extract="+str(base),"--xattrs","--preserve",str(SOURCE))
    before=snapshot(base)
    check(len(before)>=2284,"Unexpected v4 inode inventory")
    check(sum("security.selinux" in v["xattr"] for v in before.values())>len(before)*0.99,
          "EROFS extraction dropped SELinux xattrs")
    root=str(base)
    parent=safe(root,"app")
    labeldir=safe(root,"app/MIUISecurityInputMethod")
    labelfile=safe(root,"app/MIUISecurityInputMethod/MIUISecurityInputMethod.apk")
    newdir=safe(root,"app/LatinImeGoogle")
    newfile=safe(root,"app/LatinImeGoogle/LatinImeGoogle.apk")
    check(os.path.isdir(parent) and os.path.isdir(labeldir) and os.path.isfile(labelfile),
          "Cannot find matching original product app label sources")
    check(not os.path.lexists(newdir) and not os.path.lexists(newfile),"Target APK already in v4")
    os.mkdir(newdir)
    dlabel=apply_meta(newdir,labeldir)
    shutil.copyfile(OVERLAY,newfile)
    flabel=apply_meta(newfile,labelfile)
    check(sha256(newfile)==GBOARD_SHA,"Unpacked staged APK does not match")
    print("SOURCE_INODE_SNAPSHOT_DONE",len(before),flush=True)
    run("mkfs.erofs","-zlz4hc","-b4096","-T",str(TS),"-U",UUID,
        "-E","^xattr-name-filter",str(OUT),root)
    run("fsck.erofs",str(OUT))
    print("PRODUCT_V5_FSCK_PASS",flush=True)
    checked=ROOT/"verify"
    run("fsck.erofs","--extract="+str(checked),"--xattrs","--preserve",str(OUT))
    after=snapshot(checked)
    added={"app/LatinImeGoogle","app/LatinImeGoogle/LatinImeGoogle.apk"}
    allpaths=set(before)|set(after)
    unexpected=sorted(x for x in allpaths if before.get(x)!=after.get(x) and x not in added)
    missing=sorted(x for x in added if x not in after)
    bad=after.get("app/LatinImeGoogle/LatinImeGoogle.apk",{}).get("sha256")!=GBOARD_SHA
    diff={"expectedNewPaths":sorted(added),"unexpectedDifferences":unexpected[:100],
          "unexpectedDifferenceCount":len(unexpected),"missingApprovedPaths":missing,
          "gboardHashMismatch":bad}
    report={
      "status":"NON_FLASHABLE_V5_PRODUCT_IMAGE_PC_ONLY",
      "sourceProductV4":str(SOURCE),"sourceBytes":SOURCE.stat().st_size,
      "sourceSha256":source_sha,
      "outputBytes":OUT.stat().st_size,"outputSha256":sha256(OUT),
      "sourceInodes":len(before),"resultInodes":len(after),
      "gboardPackage":"com.google.android.inputmethod.latin",
      "gboardSignerApi37":"7ce83c1b71f3d572fed04c8d40c5cb10ff75e6d87d9df6fbd53f0468c2905053",
      "gboardApkSha256":GBOARD_SHA,"gboardAppDirSelinux":dlabel,
      "gboardApkSelinux":flabel,
      "changes":diff,"noAppRemoval":True,"notFlashable":True,"unsigned":True,
      "noBootImage":True,"deviceModified":False,
      "limitations":["Does not validate Android17 runtime or signing privileges",
                     "No Gboard enabled as default input method",
                     "Not a ROM ZIP/super image; 8 release blockers remain",
                     "Public redistribution rights for Google proprietary APK not evaluated"]
    }
    for f, obj in [(BEFORE,before),(AFTER,after),(REPORT,report)]:
        with f.open("x",encoding="utf8") as output:
            json.dump(obj,output,sort_keys=True,indent=2 if f==REPORT else None)
            output.write("\n")
    print("REPORT_WRITTEN",REPORT,flush=True)
    print(json.dumps({"sourceInodes":len(before),"resultInodes":len(after),
        "outputBytes":report["outputBytes"],"outputSha256":report["outputSha256"],
        **diff},indent=2),flush=True)
    check(not unexpected and not missing and not bad,"V5 image rejected: unexpected data drift")
    print("PASS PRODUCT V5 PC-ONLY IMAGE NOT FLASHABLE",flush=True)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
