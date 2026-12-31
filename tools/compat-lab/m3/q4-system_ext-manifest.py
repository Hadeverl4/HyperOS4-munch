#!/usr/bin/env python3
"""M3 Q4: generate system_ext/etc/vintf/manifest.xml for munch from the donor Global file, without KiProject bytes.

Reason (own evidence): the stock munch vendor device matrix (vendor/etc/vintf/compatibility_matrix.xml) requires
<vendor-ndk> versions that the donor framework manifest does not declare (donor: 34 only, stock vendor: 30). The
project ships the stock munch VNDK v30 APEX (patched, com.android.vndk.v30) in /system_ext/apex, so system_ext declares
every vendor-ndk version the vendor matrix asks for, after the donor's own block, with a provenance comment.
Usage: q4-system_ext-manifest.py <donor manifest.xml> <stock vendor compatibility_matrix.xml> <vndk apex> <out> <report.json>
"""
import hashlib, json, sys, zipfile
import xml.etree.ElementTree as ET

donor, vmatrix, apex, out, rep_path = sys.argv[1:6]
src = open(donor, encoding='utf-8').read()
have = [e.findtext('version').strip() for e in ET.fromstring(src).iter('vendor-ndk')]
need = [e.findtext('version').strip() for e in ET.parse(vmatrix).getroot().iter('vendor-ndk')]
missing = [v for v in need if v not in have]
if not missing:
    sys.exit('donor manifest already declares every vendor-ndk version the vendor matrix requires: nothing to do')
apex_name = zipfile.ZipFile(apex).read('apex_manifest.pb')
for v in missing:
    if ('com.android.vndk.v' + v).encode() not in apex_name:
        sys.exit('VNDK APEX %s does not provide com.android.vndk.v%s' % (apex, v))
end = src.rindex('</manifest>')
block = ''.join(
    '    <!-- hyperos4-munch: stock munch vendor matrix requires vendor-ndk %s;'
    ' provided by /system_ext/apex/com.android.vndk.v%s.apex -->\n'
    '    <vendor-ndk>\n        <version>%s</version>\n    </vendor-ndk>\n' % (v, v, v) for v in missing)
new = src[:end] + block + src[end:]
got = [e.findtext('version').strip() for e in ET.fromstring(new).iter('vendor-ndk')]
assert got == have + missing, got
open(out, 'w', encoding='utf-8', newline='\n').write(new)
rep = {'donor': donor, 'donorSha256': hashlib.sha256(src.encode()).hexdigest(), 'vendorMatrix': vmatrix,
       'vendorMatrixRequires': need, 'donorDeclares': have, 'added': missing, 'apex': apex,
       'out': out, 'outSha256': hashlib.sha256(new.encode()).hexdigest(), 'outBytes': len(new.encode()),
       'declaresAfter': got}
json.dump(rep, open(rep_path, 'w'), indent=1)
print(json.dumps(rep, indent=1))
