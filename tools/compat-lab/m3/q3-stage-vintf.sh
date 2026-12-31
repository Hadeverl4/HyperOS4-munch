#!/usr/bin/env bash
# M3 Q3: checkvintf input = the M4 staged framework side (system/system_ext/product/apex of the v1-gl images,
# work/compat-lab/m4-gates/vintf-v1-prod/p) + STOCK vendor and odm VINTF freshly extracted by q3-extract-inputs.sh.
# Differences to the M4 run: odm VINTF included (M4 had an empty odm), kernel = kernel v6 config 4.19.325.
# Host side (Git Bash, project root). Output work/compat-lab/m3-q3/vintf-q3/p + logs/compat-lab/m3/q3-checkvintf-*.txt
set -euo pipefail
Q=work/compat-lab/m3-q3; P=$Q/vintf-q3/p
rm -rf $Q/vintf-q3; mkdir -p $P
for d in system system_ext product apex; do cp -a work/compat-lab/m4-gates/vintf-v1-prod/p/$d $P/; done
mkdir -p $P/vendor/etc $P/odm/etc
cp -a $Q/stock-vendor/etc/vintf $P/vendor/etc/; cp -a $Q/stock-vendor/build.prop $P/vendor/
[ -d $Q/stock-odm/etc/vintf ] && cp -a $Q/stock-odm/etc/vintf $P/odm/etc/ || echo "stock odm has no etc/vintf"
[ -f $Q/stock-odm/build.prop ] && cp -a $Q/stock-odm/build.prop $P/odm/ || true
if diff -rq work/compat-lab/m4-gates/vintf-v1-prod/p/vendor/etc/vintf $P/vendor/etc/vintf >/dev/null; then
  echo "vendor VINTF identical to the M4 gate input"; else echo "vendor VINTF DIFFERS from the M4 gate input"; fi
T=work/compat-lab/checkvintf-a17/out
bash tools/compat-lab/checkvintf-a17/run-host.sh $T logs/compat-lab/m3/q3-checkvintf-nokernel.txt \
  system=$P/system vendor=$P/vendor odm=$P/odm product=$P/product system_ext=$P/system_ext apex=$P/apex \
  -- --property ro.product.first_api_level=31 | tail -4
bash tools/compat-lab/checkvintf-a17/run-host.sh $T logs/compat-lab/m3/q3-checkvintf-kernel-v6.txt \
  kernel=4.19.325:work/compat-lab/kernel-build-v6/config \
  system=$P/system vendor=$P/vendor odm=$P/odm product=$P/product system_ext=$P/system_ext apex=$P/apex \
  -- --property ro.product.first_api_level=31 | tail -12
echo Q3_VINTF_DONE
