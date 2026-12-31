#!/usr/bin/env bash
# Milestone 3 / P2: kernel v5 (= v4 + munch_profile CPU profile driver in a separate build copy /k/bsrc-v5), Lineage-style (drivers built in, no module ABI to match), PC build only.
# Base: the patched build copy /k/bsrc-v2 (LineageOS sm8250 lineage-24.0 @ 6b34d247 + the BPF-loader uname patch).
# Config: kona-perf_defconfig + xiaomi/sm8250-common + xiaomi/munch + hyperos4-a17-v2 (same as v2).
# No CPU frequency profile driver: the hardware maximum is available, thermal limits stay with LMh/thermal framework + mi_thermald.
# Outputs to /out: Image, dtb files (kona*.dtb), munch-sm8250-overlay.dtbo, config, System.map, build-info.txt.
set -euo pipefail
test -d /k/bsrc-v2/kernel || { echo SOURCE_MISSING >&2; exit 1; }
grep -q '^config BPFLOADER_UNAME_OVERRIDE' /k/bsrc-v2/init/Kconfig || { echo UNAME_PATCH_MISSING >&2; exit 1; }
rm -rf /k/out-v5 /k/bsrc-v5; mkdir -p /k/out-v5 /out
rsync -a /k/bsrc-v2/ /k/bsrc-v5/
cp /scripts/munch_profile/munch_profile.c /k/bsrc-v5/drivers/soc/qcom/munch_profile.c
grep -q MUNCH_PROFILE /k/bsrc-v5/drivers/soc/qcom/Kconfig || printf '
config MUNCH_PROFILE
	bool "HyperOS4-munch CPU performance profiles"
	depends on CPU_FREQ
	help
	  battery / balanced / performance cpufreq limits per cluster, sysfs /sys/kernel/munch_profile.
' >> /k/bsrc-v5/drivers/soc/qcom/Kconfig
grep -q munch_profile.o /k/bsrc-v5/drivers/soc/qcom/Makefile || echo 'obj-$(CONFIG_MUNCH_PROFILE) += munch_profile.o' >> /k/bsrc-v5/drivers/soc/qcom/Makefile
(cd /k && diff -ruN bsrc-v2/drivers/soc/qcom bsrc-v5/drivers/soc/qcom) > /out/munch_profile.patch || true
M="make O=/k/out-v5 ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j12"
cd /k/bsrc-v5
$M vendor/kona-perf_defconfig
ARCH=arm64 scripts/kconfig/merge_config.sh -m -O /k/out-v5 /k/out-v5/.config \
  arch/arm64/configs/vendor/xiaomi/sm8250-common.config arch/arm64/configs/vendor/xiaomi/munch.config /scripts/hyperos4-a17-v2.config /scripts/hyperos4-m3-base.config /scripts/munch-profile.config
$M olddefconfig
for k in CONFIG_MUNCH_PROFILE=y CONFIG_DEVTMPFS=y CONFIG_CGROUP_PIDS=y CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y CONFIG_F2FS_FS_COMPRESSION=y CONFIG_CNSS_QCA6390=y CONFIG_QCA_CLD_WLAN=y CONFIG_RMNET_PERF=y CONFIG_RMNET_SHS=y CONFIG_EXFAT_FS=y CONFIG_FINGERPRINT_FPC=y CONFIG_FINGERPRINT_GOODIX=y CONFIG_BPFLOADER_UNAME_OVERRIDE=y; do
  grep -Fxq "$k" /k/out-v5/.config || { echo "CONFIG_GATE_FAILED $k" >&2; exit 1; }
done
cp /k/out-v5/.config /out/config
$M Image dtbs 2>&1 | tail -n 300
cp /k/out-v5/arch/arm64/boot/Image /out/Image
cp /k/out-v5/System.map /out/System.map
mkdir -p /out/dtb
find /k/out-v5/arch/arm64/boot/dts/vendor/qcom -maxdepth 1 \( -name 'kona*.dtb' -o -name 'munch*.dtbo' \) -exec cp {} /out/dtb/ \;
{
 echo "built_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
 echo "source=LineageOS/android_kernel_xiaomi_sm8250 @ 6b34d24765327d746074c8e53b5ad0d24a51acc7 (lineage-24.0) + BPF-loader uname patch"
 echo "compiler=$(clang --version | head -1)"
 echo "extra=munch_profile driver (default balanced, no cap)"
 echo "style=lineage (drivers built in; vendor insmod lines to be removed in the vendor adaptation)"
 echo "kernelrelease=$(cat /k/out-v5/include/config/kernel.release)"
 echo "image_sha256=$(sha256sum /out/Image | cut -d' ' -f1)"
 echo "image_bytes=$(stat -c %s /out/Image)"
 echo "config_sha256=$(sha256sum /out/config | cut -d' ' -f1)"
 echo "dtb_files=$(ls /out/dtb | tr '\n' ' ')"
 echo "status=PC_BUILD_V5_NOT_FOR_FLASHING (no boot.img/vendor_boot/dtbo image yet)"
} > /out/build-info.txt
cat /out/build-info.txt
echo BUILD_V5_DONE
