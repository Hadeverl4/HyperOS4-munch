#!/usr/bin/env bash
# Milestone 3 v2 / Q1: kernel v6 = v5 (LineageOS sm8250 @ 6b34d247 + BPF-loader uname patch + munch_profile)
# + disp_param sysfs node for the stock Xiaomi displayfeature HAL (tools/compat-lab/kbuild/disp_param/apply-disp-param.py).
# Base copy: /k/bsrc-v5 (/k/bsrc-v2 was deleted in the Q0 cleanup; bsrc-v5 = bsrc-v2 + munch_profile). PC build only.
# Outputs to /out: Image, dtb/, config, System.map, disp_param.patch, build-info.txt.
set -euo pipefail
test -d /k/bsrc-v5/kernel || { echo SOURCE_MISSING >&2; exit 1; }
grep -q '^config BPFLOADER_UNAME_OVERRIDE' /k/bsrc-v5/init/Kconfig || { echo UNAME_PATCH_MISSING >&2; exit 1; }
grep -q MUNCH_PROFILE /k/bsrc-v5/drivers/soc/qcom/Kconfig || { echo MUNCH_PROFILE_MISSING >&2; exit 1; }
rm -rf /k/out-v6 /k/bsrc-v6; mkdir -p /k/out-v6 /out
rsync -a /k/bsrc-v5/ /k/bsrc-v6/
python3 /scripts/disp_param/apply-disp-param.py /k/bsrc-v6
(cd /k && diff -ruN bsrc-v5/drivers/gpu/drm/drm_sysfs.c bsrc-v6/drivers/gpu/drm/drm_sysfs.c; diff -ruN bsrc-v5/techpack/display/msm/dsi/dsi_display_mi.c bsrc-v6/techpack/display/msm/dsi/dsi_display_mi.c; diff -ruN bsrc-v5/techpack/display/msm/dsi/dsi_display.h bsrc-v6/techpack/display/msm/dsi/dsi_display.h) > /out/disp_param.patch || true
M="make O=/k/out-v6 ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j12"
cd /k/bsrc-v6
$M vendor/kona-perf_defconfig
ARCH=arm64 scripts/kconfig/merge_config.sh -m -O /k/out-v6 /k/out-v6/.config \
  arch/arm64/configs/vendor/xiaomi/sm8250-common.config arch/arm64/configs/vendor/xiaomi/munch.config /scripts/hyperos4-a17-v2.config /scripts/hyperos4-m3-base.config /scripts/munch-profile.config
$M olddefconfig
for k in CONFIG_MUNCH_PROFILE=y CONFIG_DEVTMPFS=y CONFIG_CGROUP_PIDS=y CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y CONFIG_F2FS_FS_COMPRESSION=y CONFIG_CNSS_QCA6390=y CONFIG_QCA_CLD_WLAN=y CONFIG_RMNET_PERF=y CONFIG_RMNET_SHS=y CONFIG_EXFAT_FS=y CONFIG_FINGERPRINT_FPC=y CONFIG_FINGERPRINT_GOODIX=y CONFIG_BPFLOADER_UNAME_OVERRIDE=y; do
  grep -Fxq "$k" /k/out-v6/.config || { echo "CONFIG_GATE_FAILED $k" >&2; exit 1; }
done
cp /k/out-v6/.config /out/config
$M Image dtbs 2>&1 | tail -n 300
cp /k/out-v6/arch/arm64/boot/Image /out/Image
cp /k/out-v6/System.map /out/System.map
for sym in dsi_display_get_disp_param dsi_display_set_disp_param dev_attr_disp_param munch_profile_init; do grep -qw "$sym" /out/System.map || { echo "SYMBOL_GATE_FAILED $sym" >&2; exit 1; }; done
mkdir -p /out/dtb
find /k/out-v6/arch/arm64/boot/dts/vendor/qcom -maxdepth 1 \( -name 'kona*.dtb' -o -name 'munch*.dtbo' \) -exec cp {} /out/dtb/ \;
{
 echo "built_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
 echo "source=LineageOS/android_kernel_xiaomi_sm8250 @ 6b34d24765327d746074c8e53b5ad0d24a51acc7 (lineage-24.0) + BPF-loader uname patch"
 echo "compiler=$(clang --version | head -1)"
 echo "extra=munch_profile driver + disp_param sysfs node"
 echo "style=lineage (drivers built in; vendor insmod lines to be removed in the vendor adaptation)"
 echo "kernelrelease=$(cat /k/out-v6/include/config/kernel.release)"
 echo "image_sha256=$(sha256sum /out/Image | cut -d' ' -f1)"
 echo "image_bytes=$(stat -c %s /out/Image)"
 echo "config_sha256=$(sha256sum /out/config | cut -d' ' -f1)"
 echo "dtb_files=$(ls /out/dtb | tr '\n' ' ')"
 echo "status=PC_BUILD_V6_NOT_FOR_FLASHING (no boot.img/vendor_boot/dtbo image yet)"
} > /out/build-info.txt
cat /out/build-info.txt
echo BUILD_V6_DONE
