#!/usr/bin/env python3
"""Read-only stock munch vendor kernel-module and init load audit (no installation)."""
import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SOURCE=Path("/in/vendor_a.img")
CONFIG=Path("/kernel/config")
INFO=Path("/kernel/build-info.txt")
OUT=Path("/out")
JSON=OUT/"munch-vendor-kmod-boot-v1.json"
MD=OUT/"munch-vendor-kmod-boot-v1.md"
VENDOR_SHA="8c2e52e2fe2aee06b252ae822b23ff2b7bc5b0a525c74cf0a29d9fb0a26f10d2"
KERNEL_SHA="e2000f338360093cbad68533c1787c5fe78b22709fb977851387314ba23b9553"

def check(condition,message):
    if not condition:raise RuntimeError(message)

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while block:=f.read(4*1024*1024):h.update(block)
    return h.hexdigest()

def modinfo(data,key):
    m=re.search(rb"(?:^|\x00)"+key.encode()+rb"=([^\x00]{1,512})\x00",data)
    return m.group(1).decode("ascii","replace") if m else None

def main():
    check(SOURCE.is_file() and SOURCE.stat().st_size==1127686144,"Missing/unexpected vendor EROFS")
    check(CONFIG.is_file() and INFO.is_file(),"Missing trial kernel metadata")
    check(OUT.is_dir() and not JSON.exists() and not MD.exists(),"Refuse output overwrite")
    check(sha(SOURCE)==VENDOR_SHA,"Stock vendor source SHA256 mismatch")
    cfg=CONFIG.read_text(encoding="utf8")
    info=INFO.read_text(encoding="utf8")
    check("CONFIG_MODVERSIONS=y" in cfg and "CONFIG_QCA_CLD_WLAN=y" in cfg,"Trial kernel config not recognized")
    check("image_sha256="+KERNEL_SHA in info and "PC_TRIAL_BUILD_NOT_FOR_FLASHING" in info,"Trial kernel source mismatch")
    check(shutil.disk_usage("/tmp").free>7*1024**3,"Docker scratch less than 7 GiB")
    print("STOCK_VENDOR_AND_KERNEL_BUILD_METADATA_PASS",flush=True)
    with tempfile.TemporaryDirectory(prefix="munch-kmod-",dir="/tmp") as td:
        root=Path(td)/"vendor"
        root.mkdir()
        job=subprocess.run(["fsck.erofs","--extract="+str(root),"--xattrs","--preserve",str(SOURCE)],
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,timeout=1800)
        check(job.returncode==0,"Vendor EROFS extraction failed "+job.stderr[-800:])
        print("VENDOR_EROFS_EXTRACT_PASS",flush=True)
        moddir=root/"lib/modules"
        check(moddir.is_dir(),"Stock vendor lib/modules missing")
        paths=sorted(moddir.glob("*.ko"))
        check(len(paths)==44,f"Stock vendor .ko count expected 44, got {len(paths)}")
        modules=[]
        for path in paths:
            check(path.is_file() and not path.is_symlink(),"Unexpected module path/symlink")
            data=path.read_bytes()
            modules.append({
                "name":path.name,
                "bytes":len(data),
                "sha256":hashlib.sha256(data).hexdigest(),
                "vermagic":modinfo(data,"vermagic"),
                "depends":modinfo(data,"depends"),
                "modname":modinfo(data,"name"),
                "initRefs":[]
            })
        refs=[]
        for path in sorted((root/"etc").rglob("*.rc")):
            for line_num,line in enumerate(path.read_text(encoding="utf8",errors="replace").splitlines(),1):
                s=line.strip()
                if s.startswith("#") or not re.search(r"\b(?:insmod|modprobe)\b",s):continue
                refs.append({"file":str(path.relative_to(root)).replace("\\","/"),
                             "line":line_num,"command":s})
        for mod in modules:
            names=[re.escape(mod["name"]),re.escape(mod["name"][:-3])]
            matcher=re.compile(r"(?<![A-Za-z0-9_.-])(?:"+"|".join(names)+r")(?![A-Za-z0-9_.-])")
            mod["initRefs"]=[{"file":x["file"],"line":x["line"]} for x in refs if matcher.search(x["command"])]
        lists=[]
        for path in sorted(moddir.iterdir()):
            if path.is_file() and path.name.startswith(("modules.load","modules.dep")):
                lines=path.read_text(encoding="utf8",errors="replace").splitlines()
                lists.append({"name":path.name,"lineCount":len(lines),"preview":lines[:45]})
        vm=dict(collections.Counter(x["vermagic"] or "UNKNOWN" for x in modules))
        flagged=[x for x in modules if x["name"] in {
            "fragmentize.ko","sla.ko","audio_cs35l41.ko","llcc_perfmon.ko",
            "gspca_main.ko","lcd.ko","rdbg.ko","mpq-adapter.ko","mpq-dmx.ko"}]
        report={
            "status":"READ_ONLY_VENDOR_KERNEL_MODULE_BOOT_PREFLIGHT_BLOCKED",
            "sourceSha256":VENDOR_SHA,
            "stockVendorBytes":SOURCE.stat().st_size,
            "trialKernelImageSha256":KERNEL_SHA,
            "stockKernelReleasePrefix":"4.19.157-perf",
            "trialKernelReleasePrefix":"4.19.325",
            "trialConfigModversionsEnabled":True,
            "moduleCount":len(modules),
            "vermagicCounts":vm,
            "allModulesVermagicTrialCompatible":all("4.19.325" in (x["vermagic"] or "") for x in modules),
            "initCommands":refs,
            "moduleLists":lists,
            "modules":modules,
            "attentionModuleNames":[x["name"] for x in flagged],
            "limits":["Module loading failure may be optional; this does not prove bootloop",
                      "Kernel image symbol match does not prove hardware function",
                      "Not a module rebuilding operation and not a device boot test"],
            "notFlashable":True,"phoneModified":False
        }
        with JSON.open("x",encoding="utf8") as f:json.dump(report,f,indent=2);f.write("\n")
        lines=["# Munch stock vendor modules versus experimental kernel",
               "","READ-ONLY PC evidence, no flash/driver module loaded.",
               "",f"- Original vendor .ko: {len(modules)}",
               "- Trial kernel: 4.19.325, original vendor compiled for stock 4.19.157.",
               f"- Vendor init insmod/modprobe commands scanned: {len(refs)}",
               "", "## Observed .ko vermagic", "| vermagic | count |","|---|---:|"]
        lines += [f"| {v} | {n} |" for v,n in sorted(vm.items())]
        lines += ["","## Init module-loading commands",
                  "| File | Line | Command |","|---|---:|---|"]
        lines += [f"| {x['file']} | {x['line']} | {x['command'].replace(chr(124),chr(47))} |" for x in refs]
        lines += ["","## Missing-driver candidates from prior kernel report",
                  "| Name | Explicit init refs |","|---|---:|"]
        lines += [f"| {x['name']} | {len(x['initRefs'])} |" for x in flagged]
        lines += ["","**WARNING:** Not evidence of a bootable ROM, working charger or working hardware. Do not remove modules or disable verification without consent and a restore plan."]
        with MD.open("x",encoding="utf8") as f:f.write("\n".join(lines)+"\n")
        print("MODULES",len(modules),"INIT_REFERENCES",len(refs),"VERMAGIC",vm,flush=True)
    print("EPHEMERAL_VENDOR_ROOT_DELETED",flush=True)

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("AUDIT_FAILED",type(e).__name__,str(e),file=sys.stderr,flush=True)
        sys.exit(1)
