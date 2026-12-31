#!/bin/bash
# M3 Q4: rebuild system / system_ext / product v2-gl from the M4 v1-gl images, replacing only the KiProject-derived
# files (K9 mapping 30.0 -> Q3 composed mapping; K10 product build.prop -> Q4 build.prop). PC TEST IMAGES, NOT FOR FLASHING.
# One container at a time (the Docker VM is shared). Usage: q4-build-upper.sh [system] [system_ext] [product]
set -u
cd /d/HyperOS4-munch || exit 1
L=logs/compat-lab/m3
declare -A UUID=([system]=f18bd630-c101-5bcb-b6f6-55f99b5d4d0d [system_ext]=7e755919-221a-5e68-95f3-78a357c59ed8 [product]=b5f20179-7d47-5db9-9c1a-362bd3163268)
for p in "${@:-system system_ext product}"; do
  for part in $p; do
    out=work/compat-lab/m3-q4/$part-v2-gl/out
    mkdir -p $out
    echo "=== $part $(date -Iseconds)"
    MSYS_NO_PATHCONV=1 docker run --rm --network none --cap-add SYS_ADMIN --name hyperos4-q4-$part \
      -v "D:/HyperOS4-munch/work/compat-lab/$part-v1-gl/out:/img:ro" \
      -v "D:/HyperOS4-munch/work/compat-lab/m3-q4/$part-overlay:/overlay:ro" \
      -v "D:/HyperOS4-munch/$out:/out" \
      -v "D:/HyperOS4-munch/tools/compat-lab/m3:/s:ro" \
      hyperos4-imgbuild:local python3 /s/q3-build-vendor.py $part-v2-gl /img/$part.img ${UUID[$part]} > $L/q4-build-$part.log 2>&1
    rc=$?
    echo "EXIT $rc" >> $L/q4-build-$part.log
    echo "=== $part EXIT $rc $(date -Iseconds)"
    [ $rc -eq 0 ] || exit $rc
    (cd $out && sha256sum $part-v2-gl.img > SHA256SUMS)
  done
done
echo Q4_BUILD_DONE
