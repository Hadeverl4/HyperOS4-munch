#!/usr/bin/env python3
"""Repack an EXISTING test EROFS product image with one additive privileged-app directory.

PC sandbox only: one new directory in target image, files from read-only overlay,
explicit SELinux labels copied from existing sibling in source image; original
donor, prior v2/v3 product images and real device are untouched. NOT FLASHABLE.

Usage:
 python3 /src/tools/compat-lab/imgbuild/rebuild-global-v4.py product /img/product.img <UUID> \
  --mkdir priv-app/PrebuiltGmsCoreVic=priv-app/GmsCore \
  --ref priv-app/PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk=priv-app/GmsCore/m/independent/AndroidPlatformServices.apk \
  --ref etc/permissions/privapp-permissions-gmscore-munch.xml=etc/permissions/privapp-permissions-product.xml
"""
import hashlib,json,os,shutil,stat,subprocess,sys
if len(sys.argv)<4:raise RuntimeError("usage: rebuild-global-v4.py name src uuid [--mkdir x=y] [--ref x=y]...")
name,src,uuid=sys.argv[1:4]
args=sys.argv[4:]
if len(args)%2:raise RuntimeError("options must have paired values")
refs={}
mkdirs={}
for flag,spec in zip(args[::2],args[1::2]):
    if flag not in ("--ref","--mkdir") or "=" not in spec:raise RuntimeError("unsupported option "+flag)
    key,val=spec.split("=",1)
    if key in refs or key in mkdirs:raise RuntimeError("duplicate file/dir reference")
    (refs if flag=="--ref" else mkdirs)[key]=val
W="/b/"+name
TS=1230768000
def run(*cmd):
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode:raise RuntimeError("command failed: "+" ".join(cmd)+"\n"+(r.stdout+r.stderr)[-1100:])
    return r.stdout+r.stderr
def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    return h.hexdigest()
def safe(root,rel):
    if rel.startswith("/") or rel.startswith("\\") or ".." in rel.split("/") or "\\" in rel:
        raise RuntimeError("reject unsafe image relative path: "+rel)
    p=os.path.realpath(os.path.join(root,rel))
    if os.path.commonpath([p,os.path.realpath(root)])!=os.path.realpath(root):
        raise RuntimeError("reject image path traversal")
    return p
def snapshot(root):
    result={}
    for dp,dns,fns in os.walk(root):
        for n in dns+fns+["."]:
            path=os.path.normpath(os.path.join(dp,n))
            if n=="." and path!=os.path.normpath(root):continue
            st=os.lstat(path)
            rel=os.path.relpath(path,root)
            entry={"mode":oct(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,
                   "xattr":{k:os.getxattr(path,k,follow_symlinks=False).hex()
                            for k in sorted(os.listxattr(path,follow_symlinks=False))}}
            if stat.S_ISREG(st.st_mode):
                entry["size"]=st.st_size;entry["sha256"]=digest(path)
            elif stat.S_ISLNK(st.st_mode):entry["link"]=os.readlink(path)
            result[rel]=entry
    return result
if name!="product":raise RuntimeError("This builder is limited to new product v4 test image")
if not src.endswith("/product.img"):raise RuntimeError("Source must be an existing product.img")
if len(mkdirs)!=1 or list(mkdirs)!=["priv-app/PrebuiltGmsCoreVic"] or list(mkdirs.values())!=["priv-app/GmsCore"]:
    raise RuntimeError("Only reviewed PrebuiltGmsCoreVic sibling-directory addition allowed")
shutil.rmtree(W,ignore_errors=True)
os.makedirs(W)
run("fsck.erofs","--extract="+W+"/root","--xattrs","--preserve",src)
base=W+"/root"
before=snapshot(base)
if sum("security.selinux" in v["xattr"] for v in before.values())<len(before)*0.99:
    raise RuntimeError("EROFS extraction lost source SELinux xattrs")
created=[]
for rel,refrel in mkdirs.items():
    d=safe(base,rel); ref=safe(base,refrel)
    if os.path.lexists(d) or not os.path.isdir(ref) or not os.path.isdir(os.path.dirname(d)):
        raise RuntimeError("Cannot safely create privileged app directory")
    st=os.lstat(ref)
    label=os.getxattr(ref,"security.selinux")
    os.mkdir(d)
    os.chown(d,st.st_uid,st.st_gid);os.chmod(d,stat.S_IMODE(st.st_mode))
    os.setxattr(d,"security.selinux",label)
    os.utime(d,(TS,TS))
    created.append({"path":rel,"labelFrom":refrel,
                    "selinux":label.rstrip(b"\0").decode(),"mode":oct(stat.S_IMODE(st.st_mode))})
overlay=[]
for dp,_,fns in os.walk("/overlay"):
    for fname in fns:
        s=os.path.join(dp,fname)
        rel=os.path.relpath(s,"/overlay").replace(os.sep,"/")
        d=safe(base,rel)
        existed=os.path.lexists(d)
        if not existed and rel not in refs:raise RuntimeError("New file without label source "+rel)
        ref=d if existed else safe(base,refs[rel])
        if not os.path.isfile(ref) or not os.path.isdir(os.path.dirname(d)):
            raise RuntimeError("File label source or parent missing for "+rel)
        st=os.stat(ref)
        label=os.getxattr(ref,"security.selinux")
        if existed:os.remove(d)
        shutil.copyfile(s,d)
        os.chown(d,st.st_uid,st.st_gid);os.chmod(d,stat.S_IMODE(st.st_mode))
        os.setxattr(d,"security.selinux",label)
        os.utime(d,(TS,TS))
        overlay.append({"path":rel,"replaced":existed,"labelFrom":os.path.relpath(ref,base),
                        "selinux":label.rstrip(b"\0").decode(),"bytes":os.path.getsize(d),
                        "sha256":digest(d)})
expected_files={"etc/build.prop",
    "etc/permissions/privapp-permissions-gmscore-munch.xml",
    "priv-app/PrebuiltGmsCoreVic/PrebuiltGmsCoreVic.apk"}
if {x["path"] for x in overlay}!=expected_files:raise RuntimeError("unexpected product v4 overlay input set")
dest="/out/product.img"
if os.path.exists(dest):raise RuntimeError("refusing overwrite existing product v4 image")
run("mkfs.erofs","-zlz4hc","-b4096","-T",str(TS),"-U",uuid,"-E","^xattr-name-filter",dest,base)
run("fsck.erofs",dest)
run("fsck.erofs","--extract="+W+"/verify","--xattrs","--preserve",dest)
after=snapshot(W+"/verify")
approved=expected_files|set(mkdirs)
diff=sorted(x for x in (set(before)|set(after)) if before.get(x)!=after.get(x) and x not in approved)
missing=sorted(x for x in approved if x not in after)
badfiles=sorted(x["path"] for x in overlay if after.get(x["path"],{}).get("sha256")!=x["sha256"])
report={"status":"NON_FLASHABLE_V4_PRODUCT_IMAGE_PC_ONLY","source":src,
  "sourceBytes":os.path.getsize(src),"sourceSha256":digest(src),
  "outputBytes":os.path.getsize(dest),"outputSha256":digest(dest),
  "inodesBefore":len(before),"inodesAfter":len(after),"createdDirectories":created,
  "overlay":sorted(overlay,key=lambda x:x["path"]),
  "unexpectedDifferences":diff[:50],"unexpectedDifferenceCount":len(diff),
  "missingApprovedPaths":missing,"badOverlayFiles":badfiles,
  "noBootImage":True,"unsigned":True,"phoneModified":False,"notFlashable":True,
  "features":run("dump.erofs","-s",dest)}
with open("/out/product.report.json","x",encoding="utf-8") as f:json.dump(report,f,indent=2);f.write("\n")
with open("/out/product.manifest-before.json","x",encoding="utf-8") as f:json.dump(before,f,sort_keys=True);f.write("\n")
with open("/out/product.manifest-after.json","x",encoding="utf-8") as f:json.dump(after,f,sort_keys=True);f.write("\n")
print(json.dumps({"sourceBytes":report["sourceBytes"],"outputBytes":report["outputBytes"],
  "outputSha256":report["outputSha256"],"inodesBefore":report["inodesBefore"],
  "inodesAfter":report["inodesAfter"],"unexpectedDifferenceCount":len(diff),
  "missingApprovedPaths":missing,"badOverlayFiles":badfiles},indent=2),flush=True)
if diff or missing or badfiles:raise RuntimeError("V4 IMAGE REJECTED due to unexpected image content drift")
print("PASS PRODUCT V4 SOURCE-ONLY IMAGE NOT FOR FLASH",flush=True)
