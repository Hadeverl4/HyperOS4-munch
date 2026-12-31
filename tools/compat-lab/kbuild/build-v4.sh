#!/usr/bin/env bash
# Milestone 3 / P2: kernel v4 (= v3 + hyperos4-m3-base.config), Lineage-style (drivers built in, no module ABI to match), PC build only.
# Base: the patched build copy /k/bsrc-v2 (LineageOS sm8250 lineage-24.0 @ 6b34d247 + the BPF-loader uname patch).
# Config: kona-perf_defconfig + xiaomi/sm8250-common + xiaomi/munch + hyperos4-a17-v2 (same as v2).
# No CPU frequency profile driver: the hardware maximum is available, thermal limits stay with LMh/thermal framework + mi_thermald.
# Outputs to /out: Image, dtb files (kona*.dtb), munch-sm8250-overlay.dtbo, config, System.map, build-info.txt.
set -euo pipefail
test -d /k/bsrc-v2/kernel || { echo SOURCE_MISSING >&2; exit 1; }
grep -q '^config BPFLOADER_UNAME_OVERRIDE' /k/bsrc-v2/init/Kconfig || { echo UNAME_PATCH_MISSING >&2; exit 1; }
rm -rf /k/out-v4; mkdir -p /k/out-v4 /out
M="make O=/k/out-v4 ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j12"
cd /k/bsrc-v2
$M vendor/kona-perf_defconfig
ARCH=arm64 scripts/kconfig/merge_config.sh -m -O /k/out-v4 /k/out-v4/.config \
  arch/arm64/configs/vendor/xiaomi/sm8250-common.config arch/arm64/configs/vendor/xiaomi/munch.config /scripts/hyperos4-a17-v2.config /scripts/hyperos4-m3-base.config
$M olddefconfig
for k in CONFIG_DEVTMPFS=y CONFIG_CGROUP_PIDS=y CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y CONFIG_F2FS_FS_COMPRESSION=y CONFIG_CNSS_QCA6390=y CONFIG_QCA_CLD_WLAN=y CONFIG_RMNET_PERF=y CONFIG_RMNET_SHS=y CONFIG_EXFAT_FS=y CONFIG_FINGERPRINT_FPC=y CONFIG_FINGERPRINT_GOODIX=y CONFIG_BPFLOADER_UNAME_OVERRIDE=y; do
  grep -Fxq "$k" /k/out-v4/.config || { echo "CONFIG_GATE_FAILED $k" >&2; exit 1; }
done
cp /k/out-v4/.config /out/config
$M Image dtbs 2>&1 | tail -n 300
cp /k/out-v4/arch/arm64/boot/Image /out/Image
cp /k/out-v4/System.map /out/System.map
mkdir -p /out/dtb
find /k/out-v4/arch/arm64/boot/dts/vendor/qcom -maxdepth 1 \( -name 'kona*.dtb' -o -name 'munch*.dtbo' \) -exec cp {} /out/dtb/ \;
{
 echo "built_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
 echo "source=LineageOS/android_kernel_xiaomi_sm8250 @ 6b34d24765327d746074c8e53b5ad0d24a51acc7 (lineage-24.0) + BPF-loader uname patch"
 echo "compiler=$(clang --version | head -1)"
 echo "style=lineage (drivers built in; vendor insmod lines to be removed in the vendor adaptation)"
 echo "kernelrelease=$(cat /k/out-v4/include/config/kernel.release)"
 echo "image_sha256=$(sha256sum /out/Image | cut -d' ' -f1)"
 echo "image_bytes=$(stat -c %s /out/Image)"
 echo "config_sha256=$(sha256sum /out/config | cut -d' ' -f1)"
 echo "dtb_files=$(ls /out/dtb | tr '\n' ' ')"
 echo "status=PC_BUILD_V4_NOT_FOR_FLASHING (no boot.img/vendor_boot/dtbo image yet)"
} > /out/build-info.txt
cat /out/build-info.txt
echo BUILD_V4_DONE
