#!/usr/bin/env python3
"""Read-only ZIP entry comparison for matched Xiaomi17 HyperOS3 China vs Xiaomi.eu.

Requires immutable, full-digest-verified original ZIPs and research receipts.
This is NOT an app, partition, patch or compatibility diff. Never execute scripts.
"""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "downloads" / "third-party" / "hyperos3-pudding-reference"
OUT = ROOT / "logs" / "compat-lab"
EXPECTED = {
    "china": {
        "name": "pudding-ota_full-OS3.0.319.0.WPCCNXM-user-16.0-95932c9372.zip",
        "size": 8076213155,
        "algorithm": "md5",
        "digest": "95932c93728a7c883375278e52dc9402",
    },
    "eu": {
        "name": "xiaomi.eu_PUDDING_OS3.0.319.0.WPCCNXM_16_b571666022.zip",
        "size": 8434839207,
        "algorithm": "sha256",
        "digest": "1e8683e584689da58c4b83cfce775b4500ad1a6458461b8efc1167228154ceb5",
    },
}

def verify(key, info):
    file = SOURCES / info["name"]
    receipt = SOURCES / (key + "-source.json")
    if not file.is_file() or not receipt.is_file():
        raise RuntimeError(key + ": missing source ZIP or verified receipt")
    evidence = json.loads(receipt.read_text(encoding="utf-8"))
    if (evidence.get("status") != "VERIFIED_RESEARCH_ONLY"
            or evidence.get("size") != info["size"]
            or evidence.get("actual") != info["digest"]
            or file.stat().st_size != info["size"]):
        raise RuntimeError(key + ": source/receipt inconsistency")
    h = hashlib.new(info["algorithm"])
    with file.open("rb") as stream:
        while True:
            block = stream.read(4 * 1024 * 1024)
            if not block:
                break
            h.update(block)
    if h.hexdigest() != info["digest"]:
        raise RuntimeError(key + ": whole ZIP digest mismatch")
    print("FULL_DIGEST_PASS", key, h.hexdigest(), flush=True)
    return file

def kind(path):
    name = path.lower()
    if name == "payload.bin" or name.endswith("/payload.bin"):
        return "ota_payload"
    if name.endswith((".img", ".img.zst", ".new.dat.br", ".dat.br")):
        return "partition_image"
    if name.endswith((".apk", ".apex", ".capex")):
        return "android_package"
    if name.endswith((".bat", ".sh", ".ps1", ".command", "updater-script")):
        return "executable_script_DO_NOT_RUN"
    if name.endswith(("build.prop", "payload_properties.txt", "metadata", "android-info.txt")):
        return "rom_metadata"
    if name.endswith((".xml", ".json", ".prop")):
        return "configuration"
    return "other"

def index_zip(path):
    with zipfile.ZipFile(path, "r") as archive:
        infos = archive.infolist()
        if len(infos) > 100000:
            raise RuntimeError("Unexpectedly many ZIP entries")
        entries = {}
        snippets = {}
        for info in infos:
            name = info.filename
            parts = name.replace("\\", "/").split("/")
            if (name.startswith("/") or name.startswith("\\")
                    or "\\" in name or ".." in parts or "\x00" in name
                    or (info.flag_bits & 1)):
                raise RuntimeError("Unsafe or encrypted ZIP entry: " + name)
            if info.is_dir():
                continue
            if name in entries:
                raise RuntimeError("Duplicate ZIP entry: " + name)
            category = kind(name)
            entries[name] = {
                "category": category,
                "uncompressed": info.file_size,
                "compressed": info.compress_size,
                "crc32": "%08x" % info.CRC,
            }
            if category == "rom_metadata" and info.file_size <= 32768:
                snippets[name] = archive.read(info)[:8192].decode("utf-8", errors="replace")
        return entries, snippets

def main():
    indexes = {}
    samples = {}
    for key, info in EXPECTED.items():
        filename = verify(key, info)
        indexes[key], samples[key] = index_zip(filename)
    china = indexes["china"]
    eu = indexes["eu"]
    common = sorted(set(china) & set(eu))
    unchanged = [name for name in common if
                 (china[name]["uncompressed"], china[name]["crc32"])
                 == (eu[name]["uncompressed"], eu[name]["crc32"])]
    changed = sorted(set(common) - set(unchanged))
    unique_cn = sorted(set(china) - set(eu))
    unique_eu = sorted(set(eu) - set(china))
    counts = {key: dict(sorted(Counter(v["category"] for v in index.values()).items()))
              for key, index in indexes.items()}
    report = {
        "status": "ARCHIVE_METADATA_ONLY_NO_PARTITION_DIFF",
        "device": "pudding",
        "build": "OS3.0.319.0.WPCCNXM",
        "android": 16,
        "fullZipSourceDigestsPass": True,
        "entryCounts": {key: len(value) for key, value in indexes.items()},
        "categories": counts,
        "metadataSnippets": samples,
        "onlyChina": unique_cn,
        "onlyXiaomiEu": unique_eu,
        "changedCommonEntries": changed,
        "unchangedCommonEntryCount": len(unchanged),
        "entries": indexes,
        "scope": "ZIP directory metadata only; payload/image binary differences and Android app/debloat/resource differences NOT established.",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    json_out = OUT / "hyperos3-pudding-china-vs-eu-zip-audit.json"
    md_out = OUT / "hyperos3-pudding-china-vs-eu-zip-audit.md"
    json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        "# Matched Xiaomi 17 HyperOS3 China vs Xiaomi.eu — ZIP inventory",
        "",
        "Both original ZIP digests: PASS. Device: pudding; version: OS3.0.319.0.WPCCNXM; Android 16.",
        "",
        "| Metric | China | Xiaomi.eu |",
        "| --- | ---: | ---: |",
        "| ZIP file entries | %d | %d |" % (len(china), len(eu)),
    ]
    for category in sorted(set(counts["china"]) | set(counts["eu"])):
        lines.append("| %s | %d | %d |" % (
            category, counts["china"].get(category, 0), counts["eu"].get(category, 0)))
    lines.extend([
        "",
        "Identical paths: %d, identical CRC32+uncompressed length: %d, changed path entries: %d." %
        (len(common), len(unchanged), len(changed)),
        "",
        "Only China (first 30): " + ", ".join(unique_cn[:30]),
        "",
        "Only Xiaomi.eu (first 30): " + ", ".join(unique_eu[:30]),
        "",
        "Changed common ZIP paths (first 30): " + ", ".join(changed[:30]),
        "",
        "## Interpretation",
        "",
        "ZIP-level entry differences are NOT evidence of app removals, Vietnamese resource completeness or runtime GMS.",
        "A China OTA may contain payload.bin whereas Xiaomi.eu is packaged as an installer with different layout.",
        "Next: read-only partition-level inventories (APK package IDs, signatures, language resources, permissions, config, services) and compare deltas.",
        "Do not run installers. Do not copy Android16 framework, Settings, SystemUI, or privileged APKs into Android17 CNXM.",
    ])
    md_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("AUDIT_REPORTS_PASS", str(json_out), str(md_out), flush=True)

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("FAIL", type(error).__name__, error, file=sys.stderr, flush=True)
        sys.exit(1)
