#!/usr/bin/env bash
# Offline kernel Image v2 build from pristine pinned Linux 4.19.325 sm8250.
# Uses dedicated bsrc-v2 and out-v2; never touches v1, original image or phone.
set -euo pipefail
test -d /k/src/kernel || { echo SOURCE_MISSING >&2; exit 1; }
test ! -e /k/bsrc-v2 && test ! -e /k/out-v2 || { echo EXISTING_V2_SCRATCH >&2; exit 1; }
test ! -e /out/Image && test ! -e /out/config || { echo EXISTING_V2_OUTPUT >&2; exit 1; }
mkdir /k/bsrc-v2 /k/out-v2
rsync -a /k/src/ /k/bsrc-v2/
python3 /scripts/apply-uname-patch.py /k/bsrc-v2
(cd /k && diff -u src/kernel/sys.c bsrc-v2/kernel/sys.c; diff -u src/init/Kconfig bsrc-v2/init/Kconfig) > /out/uname.patch || true
cd /k/bsrc-v2
make O=/k/out-v2 ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j4 vendor/kona-perf_defconfig
ARCH=arm64 scripts/kconfig/merge_config.sh -m -O /k/out-v2 /k/out-v2/.config \
  arch/arm64/configs/vendor/xiaomi/sm8250-common.config arch/arm64/configs/vendor/xiaomi/munch.config /scripts/hyperos4-a17-v2.config
make O=/k/out-v2 ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j4 olddefconfig
for k in CONFIG_RMNET_PERF=y CONFIG_RMNET_SHS=y CONFIG_QCA_CLD_WLAN=y CONFIG_MODVERSIONS=y CONFIG_BPFLOADER_UNAME_OVERRIDE=y; do
 grep -Fxq "$k" /k/out-v2/.config || { echo "CONFIG_GATE_FAILED $k" >&2; exit 1; }
done
echo V2_CONFIG_BUILTIN_RMNET_PASS
cp /k/out-v2/.config /out/config
make O=/k/out-v2 ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j4 Image 2>&1 | tail -n 400
cp /k/out-v2/arch/arm64/boot/Image /out/Image
cp /k/out-v2/System.map /out/System.map
{
 echo "built_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
 echo "source=LineageOS/android_kernel_xiaomi_sm8250 @ 6b34d24765327d746074c8e53b5ad0d24a51acc7 (lineage-24.0)"
 echo "compiler=$(clang --version | head -1)"
 echo "defconfig=vendor/kona-perf_defconfig + xiaomi/sm8250-common.config + xiaomi/munch.config + hyperos4-a17-v2.config"
 echo "kernelrelease=$(cat /k/out-v2/include/config/kernel.release)"
 echo "image_sha256=$(sha256sum /out/Image | cut -d' ' -f1)"
 echo "image_bytes=$(stat -c %s /out/Image)"
 echo "config_sha256=$(sha256sum /out/config | cut -d' ' -f1)"
 echo "config_rmnet_perf=$(grep '^CONFIG_RMNET_PERF=' /out/config)"
 echo "config_rmnet_shs=$(grep '^CONFIG_RMNET_SHS=' /out/config)"
 echo "status=PC_TRIAL_BUILD_V2_NOT_FOR_FLASHING (Image and System.map only; no boot.img/dtbo/modules)"
} > /out/build-info.txt
cat /out/build-info.txt
echo BUILD_V2_DONE_NOT_FLASHABLE
