#!/usr/bin/env python3
"""Offline WHAT-IF experiment (scratch copy only, NOT a ROM patch).

Takes the package names that checkvintf reported as "in the device manifest
but not specified in framework compatibility matrix" and copies the matching
<hal> blocks verbatim from the ORIGINAL stock munch framework device matrix
into a scratch copy of the donor compatibility_matrix.device.xml (inserted
before <sepolicy>). Usage:
  make-whatif-b.py <checkvintf-log> <stock-device-matrix> <scratch-device-matrix> <report.json>
"""
import hashlib, json, re, sys

log, stock, scratch, report = sys.argv[1:5]
pkgs = sorted({m.group(1) for m in re.finditer(r'^\s{4}([A-Za-z0-9_.]+)@[0-9.]+::', open(log, encoding='utf-8', errors='replace').read(), re.M)})
stock_xml = open(stock, encoding='utf-8', newline='').read()
blocks = re.findall(r'[ \t]*<hal\b.*?</hal>[ \t]*\r?\n', stock_xml, re.S)
picked, missing = [], []
for p in pkgs:
    hit = [b for b in blocks if re.search(r'<name>%s</name>' % re.escape(p), b)]
    (picked.extend(hit) if hit else missing.append(p))
s = open(scratch, encoding='utf-8', newline='').read()
before = hashlib.sha256(s.encode()).hexdigest()
idx = s.index('    <sepolicy>')
s = s[:idx] + '    <!-- WHAT-IF: stock munch device-matrix HAL entries (offline experiment) -->\n' + ''.join(b.replace('\r\n', '\n') for b in picked) + s[idx:]
open(scratch, 'w', encoding='utf-8', newline='').write(s)
json.dump({'packages': pkgs, 'blocksCopied': len(picked), 'packagesNotInStockMatrix': missing,
           'scratchSha256Before': before, 'scratchSha256After': hashlib.sha256(s.encode()).hexdigest(),
           'stockMatrixSha256': hashlib.sha256(stock_xml.encode()).hexdigest()},
          open(report, 'w', encoding='utf-8'), indent=1)
print('packages', len(pkgs), 'blocks', len(picked), 'missing', missing)
