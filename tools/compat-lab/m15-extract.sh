#!/bin/sh
# M15 stage 1 (container hyperos4-erofs:local, --network none): read-only source
# extraction into the docker volume /m (hyperos4-m15).
#   /img/vendor_a.img (ro)  original stock munch vendor
#   /apex/com.android.vndk.v30.apex (ro)  original stock munch VNDK30 APEX
# Output: /m/vendor (full tree), /m/vndk30 (APEX payload lib, lib64, etc), /m/extract-info.txt
set -e
if [ ! -f /m/extract.done ]; then
  rm -rf /m/vendor /m/vndk30 /m/tmp; mkdir -p /m/vndk30 /m/tmp
  fsck.erofs --extract=/m/vendor /img/vendor_a.img >/dev/null 2>&1
  python3 -I -c "import zipfile; zipfile.ZipFile('/apex/com.android.vndk.v30.apex').extract('apex_payload.img', '/m/tmp')"
  for d in lib lib64 etc; do debugfs -R "rdump /$d /m/vndk30" /m/tmp/apex_payload.img >/dev/null 2>&1; done
  {
    echo "vendor_sha256=$(sha256sum /img/vendor_a.img | cut -d' ' -f1)"
    echo "vndk30_apex_sha256=$(sha256sum /apex/com.android.vndk.v30.apex | cut -d' ' -f1)"
    echo "vndk30_payload_sha256=$(sha256sum /m/tmp/apex_payload.img | cut -d' ' -f1)"
    echo "vendor_files=$(find /m/vendor -type f | wc -l)"
    echo "vndk30_lib64=$(ls /m/vndk30/lib64 | wc -l) vndk30_lib=$(ls /m/vndk30/lib | wc -l)"
  } > /m/extract-info.txt
  rm -rf /m/tmp; touch /m/extract.done
fi
cat /m/extract-info.txt; ls /m/vndk30/etc
