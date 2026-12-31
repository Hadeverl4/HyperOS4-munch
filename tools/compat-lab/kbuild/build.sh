#!/usr/bin/env bash
# Trial build of the pinned LineageOS lineage-24.0 sm8250 kernel for munch with the
# project's uname patch + config fragment. PC TEST ARTIFACT: produces Image and
# .config only; no boot.img, no dtbo, nothing flashable.
# Container: hyperos4-kbuild:local, --network none
#   /k (docker volume hyperos4-ksrc: pristine src/ + build copy + out/)
#   /scripts (ro)  /out (rw: Image, config, uname.patch, build-info.txt)
set -euo pipefail
J=${JOBS:-$(nproc)}
rm -rf /k/bsrc /k/out; mkdir -p /k/out /out
rsync -a /k/src/ /k/bsrc/
python3 /scripts/apply-uname-patch.py /k/bsrc
(cd /k && diff -u src/kernel/sys.c bsrc/kernel/sys.c; diff -u src/init/Kconfig bsrc/init/Kconfig) > /out/uname.patch || true
cd /k/bsrc
MK=(make O=/k/out ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi- CROSS_COMPILE_COMPAT=arm-linux-gnueabi- -j"$J")
"${MK[@]}" vendor/kona-perf_defconfig
ARCH=arm64 scripts/kconfig/merge_config.sh -m -O /k/out /k/out/.config \
  arch/arm64/configs/vendor/xiaomi/sm8250-common.config arch/arm64/configs/vendor/xiaomi/munch.config /scripts/hyperos4-a17.config
"${MK[@]}" olddefconfig
cp /k/out/.config /out/config
"${MK[@]}" Image 2>&1 | tail -n 400
cp /k/out/arch/arm64/boot/Image /out/Image
{
  echo "built_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "source=LineageOS/android_kernel_xiaomi_sm8250 @ 6b34d24765327d746074c8e53b5ad0d24a51acc7 (lineage-24.0)"
  echo "compiler=$(clang --version | head -1)"
  echo "defconfig=vendor/kona-perf_defconfig + xiaomi/sm8250-common.config + xiaomi/munch.config + hyperos4-a17.config"
  echo "kernelrelease=$(cat /k/out/include/config/kernel.release)"
  echo "image_sha256=$(sha256sum /out/Image | cut -d' ' -f1)"
  echo "image_bytes=$(stat -c %s /out/Image)"
  echo "config_sha256=$(sha256sum /out/config | cut -d' ' -f1)"
  echo "status=PC_TRIAL_BUILD_NOT_FOR_FLASHING (Image only; no boot.img/dtbo/modules)"
} > /out/build-info.txt
cat /out/build-info.txt
echo BUILD_DONE
