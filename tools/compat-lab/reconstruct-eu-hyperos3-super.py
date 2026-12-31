#!/usr/bin/env python3
"""Research-only Xiaomi.eu split sparse super reconstruction; never flash/install.

Consumes ONLY the 13 images/super.img.N entries from a previously whole-file
SHA256-verified official Xiaomi.eu source ZIP. Streams each independently valid
Android sparse image as an ordered overlay onto one PC-only raw super image.
ZIP entry CRC is checked by zipfile at EOF. NO executable installer files run.
Outputs stay in work/compat-lab/hyperos3-ref/eu and original sources untouched.

This does not prove the reconstructed partitions are compatible with munch.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "downloads" / "third-party" / "hyperos3-pudding-reference"
SOURCE = BASE / "xiaomi.eu_PUDDING_OS3.0.319.0.WPCCNXM_16_b571666022.zip"
RECEIPT = BASE / "eu-source.json"
OUT = ROOT / "work" / "compat-lab" / "hyperos3-ref" / "eu"
DEST = OUT / "super.raw.img"
PARTIAL = OUT / "super.raw.img.partial"
REPORT = OUT / "super.raw.img.report.json"
SRC_BYTES = 8434839207
SRC_SHA = "1e8683e584689da58c4b83cfce775b4500ad1a6458461b8efc1167228154ceb5"
MAGIC = 0xED26FF3A
RAW, FILL, SKIP, CRC = 0xCAC1, 0xCAC2, 0xCAC3, 0xCAC4
BLOCK_BYTES = 4 * 1024 * 1024

def check(test, desc):
    if not test: raise RuntimeError(desc)

def exact(src, n):
    b = src.read(n)
    check(len(b) == n, "Unexpected end of source stream")
    return b

def checksum(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        while True:
            b = file.read(BLOCK_BYTES)
            if not b: break
            h.update(b)
    return h.hexdigest()

def main():
    check(SOURCE.is_file() and SOURCE.stat().st_size == SRC_BYTES, "Original Xiaomi.eu ZIP missing or wrong size")
    check(RECEIPT.is_file(), "Verified source SHA256 receipt missing")
    r = json.loads(RECEIPT.read_text(encoding="utf-8"))
    check(r.get("status") == "VERIFIED_RESEARCH_ONLY"
          and r.get("actual") == SRC_SHA and r.get("size") == SRC_BYTES,
          "Source SHA256 receipt mismatch")
    check(not DEST.exists() and not PARTIAL.exists() and not REPORT.exists(),
          "Refusing to overwrite any existing reconstruction artifact")
    check(shutil.disk_usage(OUT.parent if OUT.parent.exists() else ROOT).free >= 24 * 1024**3,
          "Refuse reconstruct with less than 24 GiB free")
    OUT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(SOURCE, "r") as archive:
        entries = {x.filename: x for x in archive.infolist()}
        names = [("images/super.img.%d" % i) for i in range(13)]
        check(all(name in entries for name in names), "Expected contiguous 13 Xiaomi.eu sparse chunks")
        check(len([n for n in entries if n.startswith("images/super.img.")]) == 13,
              "Unexpected additional super chunk name")
        check(all(entries[n].file_size > 100_000_000 and not entries[n].is_dir() for n in names),
              "Unexpected sparse part size")
        total_blocks = None
        block_size = None
        infos = []
        with PARTIAL.open("xb") as target:
            for i, name in enumerate(names):
                with archive.open(entries[name], "r") as src:
                    h = struct.unpack("<IHHHHIIII", exact(src, 28))
                    magic, major, minor, file_hdr, chunk_hdr, blk, blocks, count, image_crc = h
                    check(magic == MAGIC and major == 1 and minor == 0,
                          "Sparse magic/version mismatch: " + name)
                    check(file_hdr == 28 and chunk_hdr == 12 and blk == 4096,
                          "Unreviewed sparse header layout: " + name)
                    check(1 <= count <= 100000 and blocks < 10000000, "Impossible sparse block count")
                    if i == 0:
                        block_size, total_blocks = blk, blocks
                        target.truncate(block_size * total_blocks)
                    check(blocks == total_blocks and blk == block_size, "Mismatched super logical geometry")
                    logical = 0
                    raw = 0
                    data_size = 28
                    types = {}
                    for j in range(count):
                        chunk_type, reserved, chunk_blocks, total_size = struct.unpack("<HHII", exact(src, 12))
                        check(reserved == 0 and total_size >= 12, "Invalid sparse chunk header")
                        n = chunk_blocks * blk
                        payload = total_size - 12
                        check(logical + n <= blk * blocks, "Sparse chunk extends beyond super")
                        types[hex(chunk_type)] = types.get(hex(chunk_type), 0) + 1
                        data_size += 12 + payload
                        if chunk_type == RAW:
                            check(payload == n, "RAW data size mismatch")
                            target.seek(logical)
                            remain = n
                            while remain:
                                b = exact(src, min(remain, BLOCK_BYTES))
                                target.write(b)
                                remain -= len(b)
                            raw += n
                            logical += n
                        elif chunk_type == FILL:
                            check(payload == 4, "Invalid sparse FILL size")
                            pattern = exact(src, 4)
                            target.seek(logical)
                            one = pattern * (BLOCK_BYTES // 4)
                            remain = n
                            while remain:
                                piece = one[:min(remain, BLOCK_BYTES)]
                                target.write(piece)
                                remain -= len(piece)
                            logical += n
                        elif chunk_type == SKIP:
                            check(payload == 0, "Invalid DONT_CARE chunk")
                            logical += n
                        elif chunk_type == CRC:
                            check(payload == 4 and chunk_blocks == 0, "Unexpected CRC chunk")
                            exact(src, 4)
                        else:
                            raise RuntimeError("Unsupported sparse type: %s" % hex(chunk_type))
                    check(logical == blk * blocks, "Sparse block coverage incomplete for " + name)
                    check(data_size == entries[name].file_size,
                          "Sparse source bytes mismatch for " + name)
                    check(src.read(1) == b"", "Trailing sparse bytes: " + name)
                    # Reaching ZipExtFile EOF verifies its original CRC32.
                    info = {
                      "path":name, "zipEntryBytes":entries[name].file_size,
                      "zipCRC32":"%08x" % entries[name].CRC,
                      "rawPayloadBytes":raw,"totalBlocks":blocks,
                      "chunkCount":count,"chunkTypes":types
                    }
                    infos.append(info)
                    print("SPARSE_CHUNK_VERIFIED", i + 1, "/",len(names),
                          "rawBytes",raw,"CRC32",info["zipCRC32"],flush=True)
            target.flush()
            os.fsync(target.fileno())
    with PARTIAL.open("rb") as source:
        source.seek(4096)
        geo = source.read(4096)
        if geo[:4] != b"gDla":
            source.seek(8192)
            geo = source.read(4096)
        check(geo[:4] == b"gDla", "No liblp geometry magic; reconstructed super rejected")
    sha = checksum(PARTIAL)
    os.replace(PARTIAL, DEST)
    result = {
      "status":"SOURCE_ONLY_RECONSTRUCTED_REQUIRE_LIBLP_VALIDATION",
      "wholeEuZipSHA256SourcePreviouslyVerified":SRC_SHA,
      "sourceZipEntriesCRCVerified":True,
      "sourceZipSize":SRC_BYTES,
      "rawSuperBytes":DEST.stat().st_size,
      "rawSuperSha256":sha,
      "sparseParts":infos,
      "noInstallerExecuted":True,"phoneModified":False,
      "notFlashable":True,
      "next":"Validate liblp geometry+header+partition metadata checksums; extract selected partition images read-only; inspect EROFS; do not run any installer."
    }
    with REPORT.open("x",encoding="utf-8") as report:
        json.dump(result,report,ensure_ascii=False,indent=2)
        report.write("\n")
    print("EU_SUPER_RAW_RESEARCH_READY", result["rawSuperBytes"], sha, flush=True)

if __name__=="__main__":
    try: main()
    except Exception as exc:
        print("FAILED",type(exc).__name__,str(exc),file=sys.stderr,flush=True)
        sys.exit(1)
