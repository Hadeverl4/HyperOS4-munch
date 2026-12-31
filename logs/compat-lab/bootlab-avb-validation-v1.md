# Independent original AVB vs PC-only trial boot verification

**Status: stock verified; trial image deliberately NOT FLASHABLE and NOT OEM trusted.**

- Original stock boot vbmeta descriptor size: 69308416
- Original vendor-signed salted boot digest: 360f95d9f4c02b14b95600cbfd34891c60babf1cef964eeafd6dab1d467eacf3
- Independent original boot digest: 360f95d9f4c02b14b95600cbfd34891c60babf1cef964eeafd6dab1d467eacf3 — MATCH
- Trial image length: 72216576 — differs from stock descriptor
- Trial digest at original signed length: 3f9469398b569b59374d2ddb4e2b4d0900524e6b8cf518c85e3aef9e9715f1a0 — MISMATCH expected
- Trial digest at trial length: 93990ed7b9c306b4db7e054cf6d7f4417c1ba0d6c909f582d912b03424b26c5e — NO OEM SIGNATURE
- AVB stock flags remain 0; no vbmeta bytes changed and no bypass supplied.

This validation is offline data-integrity evidence only. The lab image cannot boot under the existing stock verification chain and must not be flashed.
