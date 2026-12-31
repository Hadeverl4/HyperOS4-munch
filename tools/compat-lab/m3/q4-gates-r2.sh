#!/bin/bash
# M3 Q4 r2: rerun the gates whose inputs changed when system_ext/product were rebuilt (r2: + own system_ext VINTF
# manifest, + stock munch displayconfig). P0 32-bit and runtime-libc read only system-v2-gl (unchanged), the stock
# vendor and the VNDK30 APEX dir, so their CP-0747 results stand. One container at a time (shared Docker VM).
set -u
R=/d/HyperOS4-munch; RW=D:/HyperOS4-munch
cd $R || exit 1
Q=work/compat-lab/m3-q4; L=logs/compat-lab/m3
step(){ echo "=== $1 $(date -Iseconds)"; }
step manifest-delta; python -I tools/compat-lab/m3/q4-manifest-delta.py $L/q4-manifest-delta.json
step selinux;        bash tools/compat-lab/m3/q4-selinux-gate.sh
step checkvintf;     bash tools/compat-lab/m3/q4-checkvintf.sh
step init-prop-order
MSYS_NO_PATHCONV=1 docker run --rm --network none --entrypoint sh -v "$RW/$Q/system-v2-gl/out:/sys:ro" \
  hyperos4-imgbuild:local -c 'dump.erofs --cat --path=/system/bin/init /sys/system-v2-gl.img > /tmp/init &&
  sha256sum /tmp/init && grep -c "Overriding previous property" /tmp/init &&
  grep -c "regardless of" /tmp/init; grep -ao "Overriding previous property[^\"]\{0,40\}" /tmp/init | head -2' \
  > $L/q4-init-prop-order.txt 2>&1; cat $L/q4-init-prop-order.txt
step static
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$RW/$Q/system-v2-gl/out/system-v2-gl.img:/built/system.img:ro" \
  -v "$RW/$Q/system_ext-v2-gl/out/system_ext-v2-gl.img:/built/system_ext.img:ro" \
  -v "$RW/$Q/product-v2-gl/out/product-v2-gl.img:/built/product.img:ro" \
  -v "$RW/work/compat-lab/mi_ext-v1-gl/out/mi_ext.img:/built/mi_ext.img:ro" \
  -v "$RW/work/pudding-global-404/partitions:/stock:ro" -v "$RW/$L:/o" -v "$RW/tools/compat-lab/m4:/t:ro" \
  hyperos4-apk:local python3 /t/static-gate-v1gl.py q4-v2gl-r2 > $L/q4-static-r2.run.txt 2>&1; echo "static exit $?"
python -I -c "import json; d=json.load(open('$L/static-gate-q4-v2gl-r2.json')); print({k: d[k] for k in d if not isinstance(d[k], (list, dict))})"
step qk;             python -I tools/compat-lab/m3/q4-qk-gate.py $L/q4-qk-gate.json
echo Q4_GATES_R2_DONE
