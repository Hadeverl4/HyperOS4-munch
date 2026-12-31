#!/usr/bin/env python3
"""Read-only full VNDK30 APEX shared-library ABI and NEEDED inventory.

Source APEX mounted read-only at /ref; analysis JSON emitted to /out.
Never executes a binary from the APEX, never modifies any ROM image.
"""
import collections
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import tempfile
import zipfile

argp=argparse.ArgumentParser(description="Read-only ext4 ELF inventory inside an APEX file")
argp.add_argument("--source",default="/ref/com.android.vndk.v30.apex")
argp.add_argument("--output",default="/out/vndk30-elf-audit.json")
argp.add_argument("--label",default="KiProject VNDK30 APEX from verified reference image")
args=argp.parse_args()
SOURCE = pathlib.Path(args.source)
OUTPUT = pathlib.Path(args.output)

def call(args, *, timeout=30):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)

def dump_file(image, from_path, destination):
    proc=call(["debugfs","-R",f"dump -p {from_path} {destination}",str(image)])
    if not destination.is_file() or destination.stat().st_size < 4:
        raise RuntimeError(f"debugfs dump failed: {from_path}: {proc.stderr[:240]}")
    return destination

def list_libs(image, folder):
    proc=call(["debugfs","-R",f"ls -p /{folder}",str(image)])
    if proc.returncode:
        raise RuntimeError("Unable to list "+folder+": "+proc.stderr[:300])
    result=[]
    for line in proc.stdout.splitlines():
        parts=line.split("/")
        if len(parts)<7: continue
        name=parts[5]
        if name.endswith(".so") and re.fullmatch(r"[-a-zA-Z0-9_.+@]+",name):
            result.append(name)
    return sorted(set(result))

def parse_elf(file):
    first=file.read_bytes()[:20]
    if first[:4] != b"\x7fELF": raise RuntimeError(f"Not ELF: {file}")
    cls={1:"ELF32",2:"ELF64"}.get(first[4],"UNKNOWN")
    machine=int.from_bytes(first[18:20],"little")
    proc=call(["readelf","-d",str(file)])
    if proc.returncode: raise RuntimeError("readelf failed: "+proc.stderr[:150])
    needed=re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",proc.stdout)
    soname=re.findall(r"\(SONAME\).*?\[([^\]]+)\]",proc.stdout)
    return {"elfClass":cls,"eMachine":machine,"needed":sorted(set(needed)),"soname":soname[0] if soname else None}

if not SOURCE.is_file(): raise RuntimeError("Missing read-only source APEX")
with tempfile.TemporaryDirectory(prefix="hyperos-vndk-") as work:
    base=pathlib.Path(work)
    payload=base/"payload.img"
    with zipfile.ZipFile(SOURCE,"r") as z:
        bad=z.testzip()
        if bad:raise RuntimeError("APEX ZIP CRC error: "+bad)
        with z.open("apex_payload.img") as src, payload.open("wb") as dst:
            while True:
                part=src.read(1048576)
                if not part:break
                dst.write(part)
    with payload.open("rb") as f:
        f.seek(1080)
        if f.read(2)!=b"\x53\xef":raise RuntimeError("Expected ext4 payload superblock")
    directories={}
    warnings=[]
    for arch in ["lib","lib64"]:
        files=list_libs(payload,arch)
        records={}
        for i,name in enumerate(files):
            extracted=base/("extracted_"+arch+"_"+str(i)+".so")
            try:
                dump_file(payload,"/"+arch+"/"+name,extracted)
                records[name]=parse_elf(extracted)
            except Exception as e:
                warnings.append(f"{arch}/{name}: {e}")
            finally:
                if extracted.exists():extracted.unlink()
        for name,v in records.items():
            v["notInSameApex"]=sorted(set(x for x in v["needed"] if x not in files))
        machines=collections.Counter(x["eMachine"] for x in records.values())
        cls=collections.Counter(x["elfClass"] for x in records.values())
        outside=collections.Counter(dep for v in records.values() for dep in v["notInSameApex"])
        directories[arch]={
            "filesListed":len(files),"filesParsed":len(records),
            "classes":dict(cls),"machines":dict(machines),
            "externalNeededTop":outside.most_common(30),
            "libraries":records
        }
        print(f"{arch}: listed={len(files)} parsed={len(records)} ELF={dict(cls)} MACHINE={dict(machines)}",flush=True)
    report={
        "source":args.label,
        "sourceApexSha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "payloadBytes":payload.stat().st_size,
        "architectures":directories,
        "errors":warnings,
        "limits":["Structural dependency audit only, not an Android linker/namespace or APEX signature validation.",
                  "Libraries absent within this APEX may intentionally come from platform LLNDK or other APEX modules.",
                  "Nothing inside the source APEX was executed."]
    }
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print("report="+str(OUTPUT)+" warningCount="+str(len(warnings)))
