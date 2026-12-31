#!/usr/bin/env bash
# M3 Q3 SELinux gate (host side): build the K9-free 30.0 mappings with compose-mapping-30.py and compile the
# Android 17 init-equivalent split policy against the STOCK OS1.0.15.0 vendor policy, in three variants:
#   A  project mapping (composed, no KiProject)           + stock vendor     <- the Q3 target
#   B  current M4 mapping (KiProject + 8 project types)   + stock vendor     <- reference
#   C  project mapping                                    + KiProject vendor <- shows the mapping is vendor-agnostic
# Inputs (all local, read-only):
#   work/compat-lab/m3-q3/stock-upper/{system,system_ext,product}/etc/selinux/mapping/30.0*.cil  (munch Android 14)
#   work/compat-lab/m3-q3/donor-upper/{system,system_ext,product}/etc/selinux/mapping/{34.0,31.0,31.0.compat}.cil (donor A17)
#   work/compat-lab/m4-gates/sel/{plat,ext,prod}                 (Android 17 policy of the M4 v1-gl images)
#   work/compat-lab/m3-q3/stock-vendor/etc/selinux               (stock vendor policy)
# Output: work/compat-lab/m3-q3/sel/{map_sys,map_ext,map_prod}/ + logs/compat-lab/m3/q3-selinux-*.txt/json
set -euo pipefail
R=$(cd "$(dirname "$0")/../../.." && pwd -W)   # D:/... form for docker -v and Windows python
Q=$R/work/compat-lab/m3-q3; L=$R/logs/compat-lab/m3; G=$R/work/compat-lab/m4-gates/sel
C="python -I $R/tools/compat-lab/m3/compose-mapping-30.py"
mkdir -p $Q/sel/map_sys $Q/sel/map_ext $Q/sel/map_prod $Q/sel/vendor $L
P_SYS=$G/plat/plat_sepolicy.cil; P_EXT=$G/ext/system_ext_sepolicy.cil; P_PROD=$G/prod/product_sepolicy.cil
S=$Q/stock-upper; D=$Q/donor-upper
$C --also31 $D/system/etc/selinux/mapping/31.0.cil $S/system/etc/selinux/mapping/30.0.cil        $D/system/etc/selinux/mapping/34.0.cil     $Q/sel/map_sys/30.0.cil        $L/q3-map-sys.json        $P_SYS
$C --also31 $D/system/etc/selinux/mapping/31.0.cil --compat31 $D/system/etc/selinux/mapping/31.0.compat.cil $S/system/etc/selinux/mapping/30.0.compat.cil $D/system/etc/selinux/mapping/34.0.cil     $Q/sel/map_sys/30.0.compat.cil $L/q3-map-sys-compat.json $P_SYS
$C --also31 $D/system_ext/etc/selinux/mapping/31.0.cil $S/system_ext/etc/selinux/mapping/30.0.cil    $D/system_ext/etc/selinux/mapping/34.0.cil $Q/sel/map_ext/30.0.cil        $L/q3-map-ext.json        $P_SYS $P_EXT
$C --also31 $D/system_ext/etc/selinux/mapping/31.0.cil --compat31 $D/system_ext/etc/selinux/mapping/31.0.compat.cil $S/system_ext/etc/selinux/mapping/30.0.compat.cil $D/system_ext/etc/selinux/mapping/34.0.cil $Q/sel/map_ext/30.0.compat.cil $L/q3-map-ext-compat.json $P_SYS $P_EXT
$C --also31 $D/product/etc/selinux/mapping/31.0.cil $S/product/etc/selinux/mapping/30.0.cil       $D/product/etc/selinux/mapping/34.0.cil    $Q/sel/map_prod/30.0.cil       $L/q3-map-prod.json       $P_SYS $P_EXT $P_PROD
V=$Q/stock-vendor/etc/selinux
cp $V/plat_pub_versioned.cil $V/vendor_sepolicy.cil $V/plat_sepolicy_vers.txt $Q/sel/vendor/
run() {  # $1 label  $2 map_sys  $3 map_ext  $4 map_prod  $5 vendor dir
  MSYS_NO_PATHCONV=1 docker run --rm --network none \
    -v "$R/work/compat-lab/secilc-a17/out/secilc:/tool/secilc:ro" -v "$R/tools/compat-lab/secilc-a17:/s:ro" \
    -v "$G/plat:/plat:ro" -v "$G/ext:/ext:ro" -v "$G/prod:/prod:ro" \
    -v "$2:/map_sys:ro" -v "$3:/map_ext:ro" -v "$4:/map_prod:ro" -v "$5:/vendor:ro" \
    -e STRICT=1 hyperos4-elf-lab:local bash /s/init-compile.sh "$1" > $L/q3-selinux-$1.txt 2>&1 || true
  echo "$1: $(grep -h 'INIT_EQUIVALENT_EXIT\|STRICT_NEVERALLOW_EXIT\|STRICT_NEVERALLOW_DIAGNOSTIC_BLOCKS' $L/q3-selinux-$1.txt | tr '\n' ' ')"
}
run A-project-map-stock-vendor $Q/sel/map_sys $Q/sel/map_ext $Q/sel/map_prod $Q/sel/vendor
run B-m4-map-stock-vendor      $G/map_sys     $G/map_ext     $G/map_prod     $Q/sel/vendor
run C-project-map-ki-vendor    $Q/sel/map_sys $Q/sel/map_ext $Q/sel/map_prod $G/vendor
python -I $R/tools/compat-lab/secilc-a17/mapping-split-check.py $D/system/etc/selinux/mapping/34.0.cil \
  project=$Q/sel/map_sys/30.0.cil m4=$G/map_sys/30.0.cil stockA14=$S/system/etc/selinux/mapping/30.0.cil $L/q3-mapping-split-check.json | tail -5
echo Q3_SELINUX_GATE_DONE
