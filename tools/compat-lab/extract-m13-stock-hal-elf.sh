#!/bin/sh
# M13 offline original vendor EROFS: never write to source, never run HAL binary.
set -eu
test -f /rom/vendor_a.img
mkdir -p /tmp/m13-vendor
fsck.erofs --no-preserve --extract=/tmp/m13-vendor /rom/vendor_a.img > /tmp/m13-fsck.log 2>&1 || {
 tail -35 /tmp/m13-fsck.log
 exit 3
}
for item in \
  bin/hw/android.hardware.biometrics.fingerprint@2.1-service \
  bin/hw/android.hardware.wifi@1.0-service \
  lib64/hw/fingerprint.fpc.so \
  lib64/hw/fingerprint.goodix.so \
  lib/hw/fingerprint.fpc.so \
  lib/hw/fingerprint.goodix.so \
  lib64/libgoodixhwfingerprint.so \
  lib64/libwifi-hal.so \
  lib64/libwifi-hal-qcom.so \
  lib64/libcld80211.so \
  lib64/vendor.xiaomi.hardware.fingerprintextension@1.0.so
do
  if ! test -f "/tmp/m13-vendor/$item"; then
    echo "SOURCE_PATH_MISSING $item"
    exit 4
  fi
  mkdir -p "/out/vendor/$(dirname "$item")"
  cp "/tmp/m13-vendor/$item" "/out/vendor/$item"
  bytes=$(wc -c < "/out/vendor/$item")
  digest=$(sha256sum "/out/vendor/$item" | cut -d' ' -f1)
  echo "EXTRACTED $item $bytes $digest"
done
echo 'M13_SOURCE_11_FILES_SELECTED_AND_EXTRACTED'
