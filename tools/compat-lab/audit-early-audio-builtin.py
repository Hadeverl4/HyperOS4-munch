#!/usr/bin/env python3
"""Read-only candidate built-in audio driver audit for munch early-init stock modules.

Maps compiled kernel v2 Kbuild built-in.a members to source candidates, NOT
ABI/runtime equivalence proof. Does not edit kernel/vendor/phone.
"""
import hashlib,json,subprocess,re
from pathlib import Path

ROOT=Path("/src")
K=Path("/k/out-v2")
SOURCE=Path("/k/bsrc-v2")
OUT=Path("/out")
TRIG=ROOT/"logs/compat-lab/kernel/init-module-trigger-context-v1.json"
MODS=ROOT/"logs/compat-lab/kernel/munch-vendor-kmod-boot-v1.json"
KERNEL=ROOT/"work/compat-lab/kernel-build-v2/Image"
SYSMAP=ROOT/"work/compat-lab/kernel-build-v2/System.map"
INFO=ROOT/"work/compat-lab/kernel-build-v2/build-info.txt"
REPORT=OUT/"audio-early-init-kernel-v2-v1.json"
MD=OUT/"audio-early-init-kernel-v2-v1.md"
SHA="3041c9fe551858e1e601fa8e492162acb17ed6ad23e30f611c6ccbf0cedd2bc5"

ALIASES={
 "audio_q6_pdr": ("techpack/audio/dsp/audio_pdr.o",None),
 "audio_q6_notifier": ("techpack/audio/dsp/audio_notifier.o",None),
 "audio_snd_event": ("techpack/audio/soc/snd_event.o",None),
 "audio_apr": ("techpack/audio/ipc/apr.o",None),
 "audio_adsp_loader": ("techpack/audio/dsp/adsp-loader.o",None),
 "audio_q6": ("techpack/audio/dsp/q6audio-v2.o",None),
 "audio_native": ("techpack/audio/dsp/codecs/audio_native.o",None),
 "audio_usf": ("techpack/audio/dsp/usf.o",None),
 "audio_pinctrl_wcd": ("techpack/audio/soc/pinctrl-wcd.o",None),
 "audio_pinctrl_lpi": ("techpack/audio/soc/pinctrl-lpi.o",None),
 "audio_swr": ("techpack/audio/soc/soundwire.o",None),
 "audio_platform": ("techpack/audio/asoc/platform_init.o",None),
 "audio_hdmi": ("techpack/audio/asoc/codecs/msm_hdmi_codec_rx.o",None),
 "audio_stub": ("techpack/audio/asoc/codecs/msm_stub.o",None),
 "audio_wcd_core": ("techpack/audio/asoc/codecs/wcd9xxx-core-init.o",None),
 "audio_wsa881x": ("techpack/audio/asoc/codecs/wsa881x.o",None),
 "audio_bolero_cdc": ("techpack/audio/asoc/codecs/bolero/bolero-cdc.o",None),
 "audio_wsa_macro": ("techpack/audio/asoc/codecs/bolero/wsa-macro.o",None),
 "audio_va_macro": ("techpack/audio/asoc/codecs/bolero/va-macro.o",None),
 "audio_rx_macro": ("techpack/audio/asoc/codecs/bolero/rx-macro.o",None),
 "audio_tx_macro": ("techpack/audio/asoc/codecs/bolero/tx-macro.o",None),
 "audio_wcd938x": ("techpack/audio/asoc/codecs/wcd938x/wcd938x.o",None),
 "audio_wcd938x_slave": ("techpack/audio/asoc/codecs/wcd938x/wcd938x-slave.o",None),
 "audio_cs35l41": ("techpack/audio/asoc/kona.o","cs35l41_init"),
 "audio_tfa98xx": ("techpack/audio/asoc/codecs/tfa9874/src/tfa98xx.o",None),
 "audio_machine_kona": ("techpack/audio/asoc/kona.o","kona_asoc_machine_driver_init"),
}

def check(v,msg):
 if not v:raise RuntimeError(msg)

def sha256(f):
 h=hashlib.sha256()
 with f.open("rb") as inp:
  while chunk:=inp.read(4194304):h.update(chunk)
 return h.hexdigest()

def main():
 for f in (TRIG,MODS,KERNEL,SYSMAP,INFO):check(f.is_file(),f"Missing {f}")
 check(OUT.is_dir() and not REPORT.exists() and not MD.exists(),"Refuse overwrite")
 check(sha256(KERNEL)==SHA and "image_sha256="+SHA in INFO.read_text("utf8"),"Wrong v2 Image")
 init=json.loads(TRIG.read_text("utf8"))
 vm=json.loads(MODS.read_text("utf8"))
 check(init["status"]=="READ_ONLY_VENDOR_INIT_TRIGGER_RECONCILIATION","Wrong source init report")
 audio=[x for x in init["cases"] if x["phase"]=="EARLY_INIT"]
 check(len(audio)==1 and len(audio[0]["modules"])==26,"Expected 26 EARLY_INIT module requests")
 names=audio[0]["modules"]
 check(set(names)==set(ALIASES),"Alias candidate set does not match stock early-init")
 stock={x["name"][:-3]:x for x in vm["modules"]}
 check(all(n in stock and stock[n]["vermagic"].startswith("4.19.157-perf") for n in names),
       "Stock module identity/ABI mismatch")
 conf=(SOURCE/"techpack/audio/config/konaauto.conf").read_text("utf8")
 check("export CONFIG_SND_SOC_KONA=y" in conf,"No Kona built-in audio config")
 archives=sorted((K/"techpack/audio").rglob("built-in.a"))
 check(len(archives)>=12,"Built-in archive coverage incomplete")
 included={}
 for archive in archives:
  run=subprocess.run(["llvm-ar","t",str(archive)],text=True,capture_output=True,timeout=60)
  check(run.returncode==0,"Cannot read Kbuild archive "+str(archive))
  for line in run.stdout.splitlines():
   member=line.strip()
   if not member.startswith(str(K)+"/") or not member.endswith(".o"):continue
   key=member[len(str(K))+1:]
   included.setdefault(key,[]).append(str(archive.relative_to(K)))
 symbols=SYSMAP.read_text("utf8")
 rows=[]
 for name in names:
  obj,symbol=ALIASES[name]
  matches=included.get(obj,[])
  obj_file=K/obj
  object_exists=obj_file.exists()
  symbol_found=bool(re.search(r"(?m)^[0-9a-f]+\s+[A-Za-z]\s+"+re.escape(symbol)+r"(?:\s|$)",symbols)) if symbol else None
  status="OBJECT_IN_BUILTIN_ARCHIVE" if matches and object_exists else "OBJECT_NOT_INCLUDED_OR_MISSING"
  if symbol and status=="OBJECT_IN_BUILTIN_ARCHIVE":
   status="INDIRECT_KONA_SYMBOL_AND_OBJECT_PRESENT" if symbol_found else "SYMBOL_MISSING_FROM_LINKED_KERNEL"
  rows.append({
    "stockModule":name+".ko",
    "stockVermagic":stock[name]["vermagic"],
    "stockSha256":stock[name]["sha256"],
    "candidateBuiltInObject":obj,
    "candidateExists":object_exists,
    "includedInArchive":bool(matches),
    "archiveNames":matches,
    "linkedKernelSymbolChecked":symbol,
    "linkedKernelSymbolFound":symbol_found,
    "auditStatus":status,
    "caution":"This candidate object/symbol is NOT proven equivalent to stock module API or firmware."
  })
 counts={s:sum(x["auditStatus"]==s for x in rows) for s in sorted(set(x["auditStatus"] for x in rows))}
 missing=[x["stockModule"] for x in rows if x["auditStatus"] in ("OBJECT_NOT_INCLUDED_OR_MISSING","SYMBOL_MISSING_FROM_LINKED_KERNEL")]
 result={
  "status":"KERNEL_V2_EARLY_AUDIO_BUILTIN_CANDIDATES_SOURCE_ONLY",
  "trialImageSha256":SHA,
  "originalAudioModuleCount":len(rows),
  "verifiedArchiveCount":len(archives),
  "candidateStatuses":counts,
  "candidateObjectOrSymbolMissing":missing,
  "stockModuleAbiStillIncompatible":True,
  "sourceCodeRuntimeEquivalent":False,
  "stockVendorInitLoadCommandsCompatible":False,
  "kernelBootedOnMunch":False,
  "noAVBOrSELinuxBypass":True,
  "notFlashable":True,
  "stockEarlyInitSource":audio[0]["file"]+":"+str(audio[0]["commandLine"]),
  "sourceKonaConfig":"techpack/audio/config/konaauto.conf",
  "rows":rows,
  "interpretation":[
   "A built-in object in the experimental kernel is source/link evidence only; not proof of ABI, firmware, device-tree or ALSA control compatibility.",
   "The original init still invokes modprobe for 26 4.19.157 modules. The command semantics and timeouts remain unresolved.",
   "The cs35l41 candidate is an indirect cs35l41_init function in compiled kona.o, not a standalone cs35l41.o replacement.",
   "Stock vendor audio HAL/ADSP calibration and module runtime must be compared independently before a hardware test.",
   "Do not drop init module commands, remove stock .ko, or force insecure AVB/SELinux during this study."
  ]
 }
 REPORT.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
 lines=["# Stock munch early-init audio vs kernel v2 compiled built-in candidates",
        "","**Source-only, not a runtime/ABI compatibility pass.**",
        "",f"- Stock audio module requests in early-init: {len(rows)}",
        f"- Kernel v2 techpack audio built-in archives inspected: {len(archives)}",
        f"- Candidate mapping without object/symbol: {len(missing)}",
        "- All original .ko still target 4.19.157, whereas kernel v2 is 4.19.325.",
        "",
        "| Stock .ko | Kernel v2 compiled object candidate | Evidence |",
        "|---|---|---|",
        *[f"| {x['stockModule']} | {x['candidateBuiltInObject']} | {x['auditStatus']} |" for x in rows],
        "",
        "## Important limitations",
        *["- "+x for x in result["interpretation"]],
        ""]
 MD.write_text("\n".join(lines),encoding="utf8")
 print(json.dumps({"status":result["status"],"archives":len(archives),"statuses":counts,
                   "missing":missing,"report":str(REPORT)},indent=2))
if __name__=="__main__":main()
