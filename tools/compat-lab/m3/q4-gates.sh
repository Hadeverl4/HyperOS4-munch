#!/bin/bash
# M3 Q4: rerun the gates on the v2-gl set, one container at a time (shared Docker VM). Read-only on all images.
# Order: manifest delta (host) -> secilc from built images -> P0 32-bit (stock vendor q3) -> runtime libc
#        -> static gate stock-vs-built -> image inventories (Ki x5, CN system, stock odm/system/system_ext/product) -> Q-K gate (host)
set -u
R=/d/HyperOS4-munch; RW=D:/HyperOS4-munch
cd $R || exit 1
Q=work/compat-lab/m3-q4; L=logs/compat-lab/m3
step(){ echo "=== $1 $(date -Iseconds)"; }
step manifest-delta;  python -I tools/compat-lab/m3/q4-manifest-delta.py $L/q4-manifest-delta.json
step selinux;         bash tools/compat-lab/m3/q4-selinux-gate.sh
step p0-lib32
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$RW/work/pudding/partitions:/cn:ro" -v "$RW/$Q/system-v2-gl/out/system-v2-gl.img:/gl/system.img:ro" \
  -v "$RW/work/compat-lab/m3-q3/vendor-q3/out/vendor-q3-v1.img:/ven/vendor_a.img:ro" \
  -v "$RW/work/compat-lab/vndk30-uw-v1/out:/vndk:ro" -v "$RW/$L:/o" -v "$RW/tools/compat-lab/m4:/t:ro" \
  hyperos4-elf-lab:local python3 /t/p0-lib32-gate.py q4-v2gl-stockvendor > $L/q4-p0-lib32.run.txt 2>&1; echo "p0 exit $?"
tail -25 $L/q4-p0-lib32.run.txt
step runtime-libc
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$RW/work/pudding/partitions:/cn:ro" -v "$RW/$Q/system-v2-gl/out/system-v2-gl.img:/gl/system.img:ro" \
  -v "$RW/$L:/o" -v "$RW/tools/compat-lab/m4:/t:ro" \
  hyperos4-elf-lab:local python3 /t/runtime-libc-gate.py q4-cn-vs-v2gl > $L/q4-runtime-libc.run.txt 2>&1; echo "libc exit $?"
tail -15 $L/q4-runtime-libc.run.txt
step static
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$RW/$Q/system-v2-gl/out/system-v2-gl.img:/built/system.img:ro" \
  -v "$RW/$Q/system_ext-v2-gl/out/system_ext-v2-gl.img:/built/system_ext.img:ro" \
  -v "$RW/$Q/product-v2-gl/out/product-v2-gl.img:/built/product.img:ro" \
  -v "$RW/work/compat-lab/mi_ext-v1-gl/out/mi_ext.img:/built/mi_ext.img:ro" \
  -v "$RW/work/pudding-global-404/partitions:/stock:ro" -v "$RW/$L:/o" -v "$RW/tools/compat-lab/m4:/t:ro" \
  hyperos4-apk:local python3 /t/static-gate-v1gl.py q4-v2gl > $L/q4-static.run.txt 2>&1; echo "static exit $?"
tail -30 $L/q4-static.run.txt
step inventories
mkdir -p $Q/inv
inv(){ MSYS_NO_PATHCONV=1 docker run --rm --network none -v "$RW/$1:/img:ro" -v "$RW/$Q/inv:/o" \
  -v "$RW/tools/compat-lab/m3:/s:ro" hyperos4-elf-lab:local python3 /s/image-inventory.py "${@:2}"; }
inv work/reference-ki/partitions system_a.img=ki-system system_ext_a.img=ki-system_ext product_a.img=ki-product \
  mi_ext_a.img=ki-mi_ext vendor_a.img=ki-vendor > $L/q4-inventory.log 2>&1; echo "inv ki exit $?"
inv work/pudding/partitions system.img=cn-system >> $L/q4-inventory.log 2>&1; echo "inv cn exit $?"
inv work/munch/partitions odm_a.img=stock-odm >> $L/q4-inventory.log 2>&1; echo "inv odm exit $?"
inv work/compat-lab/m3-q3/stock-super/parts system_a.img=stock-system system_ext_a.img=stock-system_ext   product_a.img=stock-product >> $L/q4-inventory.log 2>&1; echo "inv stock upper exit $?"
cat $L/q4-inventory.log
step qk;              python -I tools/compat-lab/m3/q4-qk-gate.py $L/q4-qk-gate.json
echo Q4_GATES_DONE
