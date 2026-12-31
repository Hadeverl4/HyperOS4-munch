#!/bin/bash
# M3 Q4: Android 17 init-equivalent split-policy compile using ONLY files read back from the built images
# (system/system_ext/product v2-gl + vendor-q3-v1), via dump.erofs --cat. Same secilc and flags as Q3
# (tools/compat-lab/secilc-a17/init-compile.sh: -m -M true -G -N -c 30, STRICT=1 neverallow diagnostics).
# Stock munch odm has no odm_sepolicy.cil (only precompiled_sepolicy, whose hashes do not match the A17 system,
# so init compiles). Output: work/compat-lab/m3-q4/sel/ + logs/compat-lab/m3/q4-selinux-built.txt
set -u
R=/d/HyperOS4-munch; RW=D:/HyperOS4-munch
cd $R || exit 1
Q=work/compat-lab/m3-q4; L=logs/compat-lab/m3
rm -rf $Q/sel && mkdir -p $Q/sel/{plat,ext,prod,map_sys,map_ext,map_prod,vendor}
MSYS_NO_PATHCONV=1 docker run --rm --network none --entrypoint sh \
  -v "$RW/$Q/system-v2-gl/out:/sys:ro" -v "$RW/$Q/system_ext-v2-gl/out:/ext:ro" -v "$RW/$Q/product-v2-gl/out:/prod:ro" \
  -v "$RW/work/compat-lab/m3-q3/vendor-q3/out:/ven:ro" -v "$RW/$Q/sel:/o" hyperos4-imgbuild:local -c '
set -e
cat1(){ dump.erofs --cat --path="$2" "$1" > "$3"; echo "$(sha256sum "$3" | cut -d" " -f1) $1:$2"; }
cat1 /sys/system-v2-gl.img      /system/etc/selinux/plat_sepolicy.cil        /o/plat/plat_sepolicy.cil
cat1 /sys/system-v2-gl.img      /system/etc/selinux/mapping/30.0.cil         /o/map_sys/30.0.cil
cat1 /sys/system-v2-gl.img      /system/etc/selinux/mapping/30.0.compat.cil  /o/map_sys/30.0.compat.cil
cat1 /ext/system_ext-v2-gl.img  /etc/selinux/system_ext_sepolicy.cil         /o/ext/system_ext_sepolicy.cil
cat1 /ext/system_ext-v2-gl.img  /etc/selinux/mapping/30.0.cil                /o/map_ext/30.0.cil
cat1 /ext/system_ext-v2-gl.img  /etc/selinux/mapping/30.0.compat.cil         /o/map_ext/30.0.compat.cil
cat1 /prod/product-v2-gl.img    /etc/selinux/product_sepolicy.cil            /o/prod/product_sepolicy.cil
cat1 /prod/product-v2-gl.img    /etc/selinux/mapping/30.0.cil                /o/map_prod/30.0.cil
cat1 /ven/vendor-q3-v1.img      /etc/selinux/plat_pub_versioned.cil          /o/vendor/plat_pub_versioned.cil
cat1 /ven/vendor-q3-v1.img      /etc/selinux/vendor_sepolicy.cil             /o/vendor/vendor_sepolicy.cil
cat1 /ven/vendor-q3-v1.img      /etc/selinux/plat_sepolicy_vers.txt          /o/vendor/plat_sepolicy_vers.txt
' > $L/q4-selinux-readback.txt 2>&1 || { echo READBACK_FAILED; cat $L/q4-selinux-readback.txt; exit 1; }
S=$RW/$Q/sel
MSYS_NO_PATHCONV=1 docker run --rm --network none \
  -v "$RW/work/compat-lab/secilc-a17/out/secilc:/tool/secilc:ro" -v "$RW/tools/compat-lab/secilc-a17:/s:ro" \
  -v "$S/plat:/plat:ro" -v "$S/ext:/ext:ro" -v "$S/prod:/prod:ro" \
  -v "$S/map_sys:/map_sys:ro" -v "$S/map_ext:/map_ext:ro" -v "$S/map_prod:/map_prod:ro" -v "$S/vendor:/vendor:ro" \
  -e STRICT=1 hyperos4-elf-lab:local bash /s/init-compile.sh Q4-built-images > $L/q4-selinux-built.txt 2>&1 || true
grep -h 'INIT_EQUIVALENT_EXIT\|STRICT_NEVERALLOW_EXIT\|STRICT_NEVERALLOW_DIAGNOSTIC_BLOCKS\|POLICY_SHA256' $L/q4-selinux-built.txt
echo Q4_SELINUX_GATE_DONE
