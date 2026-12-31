#!/usr/bin/env python3
"""Research-only resumable downloader for a MATCHED Xiaomi 17 China/Xiaomi.eu HyperOS 3 pair.

No flash, shell archive scripts or installer execution. Every segment must return
HTTP 206 with exact Content-Range; assembled ZIP is released only on matching
size and published whole-file digest. Partial and failed files are UNTRUSTED.
"""
import argparse
import concurrent.futures
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "downloads" / "third-party" / "hyperos3-pudding-reference"
DATA = {
    "china": {
        "name": "pudding-ota_full-OS3.0.319.0.WPCCNXM-user-16.0-95932c9372.zip",
        "url": "https://cdnorg.d.miui.com/OS3.0.319.0.WPCCNXM/pudding-ota_full-OS3.0.319.0.WPCCNXM-user-16.0-95932c9372.zip",
        "size": 8076213155,
        "algorithm": "md5",
        "digest": "95932c93728a7c883375278e52dc9402",
        "origin": "Official Xiaomi China OTA",
    },
    "eu": {
        "name": "xiaomi.eu_PUDDING_OS3.0.319.0.WPCCNXM_16_b571666022.zip",
        "url": "https://sourceforge.net/projects/xiaomi-eu-multilang-miui-roms/files/xiaomi.eu/HyperOS-STABLE-RELEASES/HyperOS3.0/xiaomi.eu_PUDDING_OS3.0.319.0.WPCCNXM_16_b571666022.zip/download",
        "size": 8434839207,
        "algorithm": "sha256",
        "digest": "1e8683e584689da58c4b83cfce775b4500ad1a6458461b8efc1167228154ceb5",
        "origin": "Xiaomi.eu official SourceForge mirror",
    },
}
PARTS = 16
UA = "HyperOS4-munch offline reference audit / read-only ROM research"

def insist(test, detail):
    if not test:
        raise RuntimeError(detail)

def request(url, start=None, end=None, method=None):
    headers = {"User-Agent": UA}
    if start is not None:
        headers["Range"] = "bytes=%d-%d" % (start, end)
    return urllib.request.Request(url, headers=headers, method=method)

def verify_head(info):
    with urllib.request.urlopen(request(info["url"], method="HEAD"), timeout=45) as response:
        insist(response.status == 200, "HEAD must return HTTP 200")
        observed = int(response.headers.get("Content-Length", "0"))
        insist(observed == info["size"], "Unexpected source size: %d" % observed)
        insist(response.headers.get("Accept-Ranges", "").lower() == "bytes", "Source does not support byte ranges")
    print("HEAD_PASS", info["size"], flush=True)

def part_path(name, i):
    return DIR / (name + ".parts") / ("part-%02d.bin.part" % i)

def download_part(name, info, i, retries):
    size = info["size"]
    width = math.ceil(size / PARTS)
    start = i * width
    end = min(size - 1, (i + 1) * width - 1)
    expected = end - start + 1
    path = part_path(name, i)
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(retries):
        present = path.stat().st_size if path.exists() else 0
        insist(present <= expected, "Oversized partial segment %d" % i)
        if present == expected:
            return i, expected
        lo = start + present
        try:
            with urllib.request.urlopen(request(info["url"], lo, end), timeout=95) as response:
                insist(response.status == 206, "Range request must return HTTP 206")
                length = int(response.headers.get("Content-Length", "-1"))
                content_range = response.headers.get("Content-Range", "")
                insist(content_range == "bytes %d-%d/%d" % (lo, end, size),
                       "Unexpected Content-Range " + content_range)
                insist(length == end - lo + 1, "Unexpected range length")
                with path.open("ab") as out:
                    while True:
                        data = response.read(1024 * 1024)
                        if not data:
                            break
                        out.write(data)
            insist(path.stat().st_size <= expected, "Received extra content")
            if path.stat().st_size == expected:
                return i, expected
        except Exception as exc:
            print("RETRY", name, i, attempt + 1, repr(exc)[:160], flush=True)
        time.sleep(min(3 * (attempt + 1), 20))
    raise RuntimeError("%s segment %d incomplete" % (name, i))

def digest_file(path, algorithm):
    obj = hashlib.new(algorithm)
    with path.open("rb") as inp:
        while True:
            block = inp.read(4 * 1024 * 1024)
            if not block:
                break
            obj.update(block)
    return obj.hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True, choices=list(DATA))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--retries", type=int, default=8)
    args = parser.parse_args()
    insist(1 <= args.workers <= 12, "workers must be 1..12")
    insist(1 <= args.retries <= 20, "retries must be 1..20")
    info = DATA[args.target]
    DIR.mkdir(parents=True, exist_ok=True)
    output = DIR / info["name"]
    receipt = DIR / (args.target + "-source.json")
    if output.exists():
        insist(output.stat().st_size == info["size"], "Existing ZIP size mismatch")
        observed = digest_file(output, info["algorithm"])
        insist(observed == info["digest"], "Existing ZIP digest mismatch")
        print("ALREADY_VERIFIED", args.target, observed, flush=True)
        return
    verify_head(info)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(download_part, args.target, info, i, args.retries) for i in range(PARTS)]
        for future in concurrent.futures.as_completed(futures):
            i, count = future.result()
            print("SEGMENT_PASS", args.target, i + 1, PARTS, count, flush=True)
    temp = DIR / (info["name"] + ".assembled.part")
    insist(not temp.exists(), "Refusing to overwrite existing assembled partial ZIP")
    obj = hashlib.new(info["algorithm"])
    total = 0
    chunk_size = math.ceil(info["size"] / PARTS)
    with temp.open("xb") as dest:
        for i in range(PARTS):
            part = part_path(args.target, i)
            expect = min(info["size"], (i+1)*chunk_size) - i*chunk_size
            insist(part.stat().st_size == expect, "Segment changed before assembly")
            with part.open("rb") as src:
                while True:
                    data = src.read(4*1024*1024)
                    if not data: break
                    dest.write(data)
                    obj.update(data)
                    total += len(data)
            print("ASSEMBLED", args.target, i + 1, PARTS, flush=True)
    got = obj.hexdigest()
    insist(total == info["size"] and got == info["digest"],
           "Full ZIP digest/size mismatch observed %s %d" % (got, total))
    os.replace(temp, output)
    record = {
        "status": "VERIFIED_RESEARCH_ONLY",
        "target": args.target,
        "device": "pudding",
        "build": "OS3.0.319.0.WPCCNXM",
        "android": 16,
        "origin": info["origin"],
        "url": info["url"],
        "file": info["name"],
        "size": total,
        "algorithm": info["algorithm"],
        "expected": info["digest"],
        "actual": got,
        "partialFilesUntrusted": True,
        "noFlashOrROMImageModification": True,
    }
    with receipt.open("w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print("FULL_DIGEST_PASS", args.target, got, total, flush=True)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAILED", type(exc).__name__, str(exc), file=sys.stderr, flush=True)
        sys.exit(1)
