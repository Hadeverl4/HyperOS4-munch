#!/usr/bin/env bash
# M3 Q4: checkvintf on the v2-gl set. Input = copy of the Q3 staged tree (work/compat-lab/m3-q3/vintf-q3/p) with the
# Q4 system_ext manifest.xml; used only after q4-vintf-input-check.py proves every staged VINTF file equals the built
# images (v2-gl, vendor-q3-v1, stock odm). Host side (Git Bash). Output logs/compat-lab/m3/q4-checkvintf-*.txt
set -uo pipefail
cd /d/HyperOS4-munch || exit 1
P=work/compat-lab/m3-q4/vintf-q4/p
rm -rf work/compat-lab/m3-q4/vintf-q4 && mkdir -p $P && cp -a work/compat-lab/m3-q3/vintf-q3/p/. $P/ \
  && cp work/compat-lab/m3-q4/system_ext-overlay/etc/vintf/manifest.xml $P/system_ext/etc/vintf/manifest.xml || exit 1
python -I tools/compat-lab/m3/q4-vintf-input-check.py logs/compat-lab/m3/q4-vintf-input-check.json || { echo VINTF_INPUT_CHECK_FAILED; exit 1; }
T=work/compat-lab/checkvintf-a17/out
bash tools/compat-lab/checkvintf-a17/run-host.sh $T logs/compat-lab/m3/q4-checkvintf-nokernel.txt \
  system=$P/system vendor=$P/vendor odm=$P/odm product=$P/product system_ext=$P/system_ext apex=$P/apex \
  -- --property ro.product.first_api_level=31 | tail -4
bash tools/compat-lab/checkvintf-a17/run-host.sh $T logs/compat-lab/m3/q4-checkvintf-kernel-v6.txt \
  kernel=4.19.325:work/compat-lab/kernel-build-v6/config \
  system=$P/system vendor=$P/vendor odm=$P/odm product=$P/product system_ext=$P/system_ext apex=$P/apex \
  -- --property ro.product.first_api_level=31 | tail -12
echo Q4_VINTF_DONE
