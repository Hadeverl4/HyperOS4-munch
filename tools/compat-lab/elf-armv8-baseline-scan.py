#!/usr/bin/env python3
"""Read-only scan of AArch64 ELF files for instructions outside the ARMv8.2-A baseline of munch
(Cortex-A77 / A55): non-hint pointer-authentication branches (RETAA/RETAB, BRAA/BLRAA families,
ARMv8.3) which are UNDEFINED on CPUs without PAC. Hint-space PACIASP/AUTIASP/BTI are NOPs and fine.
A library built for an ARMv8.3+/ARMv9 baseline with branch protection uses RETAA in most functions,
so a per-file count is a strong signal. Does not decode SVE/SME/MTE (data in text gives false hits).
Usage: elf-armv8-baseline-scan.py <out.json> <root>...
"""
import json, os, struct, sys
out = sys.argv[1]; roots = sys.argv[2:]
res = {'status': 'READ_ONLY_SCAN', 'files': 0, 'aarch64Elf': 0, 'withNonHintPac': [], 'errors': 0}
for root in roots:
    for dp, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            res['files'] += 1
            try:
                with open(p, 'rb') as fh:
                    h = fh.read(64)
                    if h[:4] != b'\x7fELF' or h[4] != 2 or struct.unpack_from('<H', h, 18)[0] != 183: continue
                    d = h + fh.read()
                res['aarch64Elf'] += 1
                phoff = struct.unpack_from('<Q', d, 0x20)[0]; phentsize, phnum = struct.unpack_from('<HH', d, 0x36)
                n = ret = br = hint = 0
                for i in range(phnum):
                    t, fl, off, va, pa, fsz, msz, al = struct.unpack_from('<IIQQQQQQ', d, phoff + i * phentsize)
                    if t == 1 and fl & 1:
                        seg = d[off:off + fsz - (fsz % 4)]
                        n += len(seg) // 4
                        ret += seg.count(b'\xff\x0b\x5f\xd6') + seg.count(b'\xff\x0f\x5f\xd6')
                        hint += seg.count(b'\x3f\x23\x03\xd5')
                        for (w,) in struct.iter_unpack('<I', seg):
                            # BRAAZ/BRABZ/BLRAAZ/BLRABZ: D61F081F|D61F0C1F|D63F081F|D63F0C1F (Rn in bits 5-9); BRAA/BRAB/BLRAA/BLRAB: D71F0800|D71F0C00|D73F0800|D73F0C00
                            if (w & 0xFFDFF81F) == 0xD61F081F or (w & 0xFFDFF800) == 0xD71F0800:
                                br += 1
                # count() can match unaligned byte runs; keep only when it is not negligible
                if ret or br:
                    res['withNonHintPac'].append({'file': p, 'instructions': n, 'retaa_retab': ret, 'braa_blraa': br, 'paciasp_hint': hint})
            except Exception:
                res['errors'] += 1
res['withNonHintPac'].sort(key=lambda x: -x['retaa_retab'])
json.dump(res, open(out, 'w'), indent=1)
print('files', res['files'], 'aarch64 ELF', res['aarch64Elf'], 'with non-hint PAC', len(res['withNonHintPac']), 'errors', res['errors'])
for x in res['withNonHintPac'][:25]: print(x)
