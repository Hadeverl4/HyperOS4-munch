#!/usr/bin/env bash
set -u
# Read-only SELinux policy compilation experiment. DO NOT flash or copy generated policy to ROM.
# All sources are bind mounted read-only; binary output is under ephemeral /tmp.
set -o pipefail
platform_variant="${PLATFORM_VARIANT:-donor}"
case "$platform_variant" in
  donor)
    plat=/src/donor_system/system/etc/selinux
    ext=/src/donor_ext/etc/selinux
    prod=/src/donor_product/etc/selinux
    ;;
  stock)
    plat=/src/stock_system/system/etc/selinux
    ext=/src/stock_ext/etc/selinux
    prod=/src/stock_product/etc/selinux
    ;;
  *)
    echo "Invalid platform variant: $platform_variant"
    exit 2
    ;;
esac
vendor_variant="${VENDOR_VARIANT:-china}"
case "$vendor_variant" in
  china) vendor=/src/target_vendor/etc/selinux ;;
  reference) vendor=/src/ref_vendor/etc/selinux ;;
  *) echo "Invalid vendor variant: $vendor_variant"; exit 2 ;;
esac
ref_sys=/src/ref_system/system/etc/selinux
ref_ext=/src/ref_ext/etc/selinux
ref_prod=/src/ref_prod/etc/selinux
mapping_variant="${MAPPING_VARIANT:-kiproject}"
case "$mapping_variant" in
  kiproject) map_sys=$ref_sys; map_ext=$ref_ext; map_prod=$ref_prod ;;
  stock) map_sys=/src/stock_system/system/etc/selinux; map_ext=/src/stock_ext/etc/selinux; map_prod=/src/stock_product/etc/selinux ;;
  *) echo "Invalid mapping variant: $mapping_variant"; exit 2 ;;
esac
out=/out/selinux
mkdir -p "$out"
files=(
 "$plat/plat_sepolicy.cil"
 "$map_sys/mapping/30.0.cil"
 "$map_sys/mapping/30.0.compat.cil"
 "$ext/system_ext_sepolicy.cil"
 "$map_ext/mapping/30.0.cil"
 "$map_ext/mapping/30.0.compat.cil"
 "$prod/product_sepolicy.cil"
 "$map_prod/mapping/30.0.cil"
 "$vendor/plat_pub_versioned.cil"
 "$vendor/vendor_sepolicy.cil"
)
echo "Candidate: platform=$platform_variant mapping=$mapping_variant vendor=$vendor_variant"
echo 'This is a host-only CIL compiler trial; it DOES NOT establish full boot, VINTF, or kernel compatibility.'
printf 'SELinux input files: %d\n' "${#files[@]}"
for f in "${files[@]}"; do
 if [[ ! -s "$f" ]]; then
   echo "ERROR missing CIL input: $f"
   exit 3
 fi
 printf 'INPUT %s\n' "$f"
done
secilc --help 2>&1 | grep 'default:' | head -1 || true
run_test() {
 local label="$1"
 shift
 echo "BEGIN $label policyvers=30"
 # -o /tmp is intentional: never emit a deployable compiled policy.
 # Save stderr only for reproducible diagnostics.
 local started=$SECONDS
 if secilc -m -M true -G -c 30 "$@" -o "/tmp/${label}.policy" -f /dev/null "${files[@]}" > "$out/${label}.stdout.log" 2> "$out/${label}.stderr.log"; then
    echo "RESULT $label PASS duration_s=$((SECONDS-started))"
    if [[ -f "/tmp/${label}.policy" ]]; then
      sha256sum "/tmp/${label}.policy" | sed "s# /tmp/.*# [ephemeral policy output]#"
    fi
 else
    local rc=$?
    echo "RESULT $label FAIL exit=$rc duration_s=$((SECONDS-started))"
    head -45 "$out/${label}.stderr.log"
 fi
}
run_test strict
run_test runtime_like -N
echo 'SECILC_LAB_END'
