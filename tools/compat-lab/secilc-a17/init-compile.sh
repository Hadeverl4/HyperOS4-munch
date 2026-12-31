#!/usr/bin/env bash
# Reproduce the split-policy compile that Android 17 init runs on device
# (system/core/init/selinux.cpp OpenSplitPolicy, pinned evidence file):
#   secilc <plat> -m -M true -G -N -v -c 30 <plat mapping> -o <out> -f /dev/null
#          [plat compat] [system_ext] [system_ext mapping] [system_ext compat]
#          [product] [product mapping] plat_pub_versioned vendor [odm] [genfs]
# Mounts (ro): /tool/secilc /plat /ext /prod /map_sys /map_ext /map_prod /vendor
# $1 = label. The compiled policy stays in the container's /tmp and is discarded.
# STRICT=1 additionally runs the same command without -N (neverallow diagnostics;
# init does NOT do this on device).
set -uo pipefail
V=$(cat /vendor/plat_sepolicy_vers.txt)
args=(/plat/plat_sepolicy.cil -m -M true -G -N -v -c 30 /map_sys/$V.cil -o /tmp/policy -f /dev/null)
opt(){ if [[ -f "$1" ]]; then args+=("$1"); else echo "ABSENT (optional): $1"; fi; }
opt /map_sys/$V.compat.cil
opt /ext/system_ext_sepolicy.cil; opt /map_ext/$V.cil; opt /map_ext/$V.compat.cil
opt /prod/product_sepolicy.cil; opt /map_prod/$V.cil
args+=(/vendor/plat_pub_versioned.cil /vendor/vendor_sepolicy.cil)
echo "VENDOR_POLICY_VERSION=$V"
echo "TOOL_SHA256: $(sha256sum /tool/secilc | cut -d' ' -f1)"
for f in "${args[@]}"; do [[ -f "$f" && "$f" != /tmp/* && "$f" != /dev/null ]] && echo "INPUT $(sha256sum "$f")"; done
echo "CMD: secilc ${args[*]}"
/tool/secilc "${args[@]}" > /tmp/out.txt 2> /tmp/err.txt; rc=$?
echo "INIT_EQUIVALENT_EXIT=$rc"
grep -v "^Building\|^Parsing\|^Compiling\|^Resolving\|^Pre process\|^Post process\|^Destroying\|^Running\|^Creating\|^Writing\|^Qualifying" /tmp/err.txt | head -40
[[ $rc -eq 0 ]] && echo "POLICY_BYTES=$(stat -c %s /tmp/policy) POLICY_SHA256=$(sha256sum /tmp/policy | cut -d' ' -f1)"
if [[ "${STRICT:-0}" == 1 ]]; then
  sargs=(); for a in "${args[@]}"; do [[ "$a" == "-N" || "$a" == "-v" ]] || sargs+=("$a"); done
  /tool/secilc "${sargs[@]}" > /dev/null 2> /tmp/strict.txt; echo "STRICT_NEVERALLOW_EXIT=$?"
  echo "STRICT_NEVERALLOW_DIAGNOSTIC_BLOCKS=$(grep -c "^neverallow check failed" /tmp/strict.txt)"
fi
