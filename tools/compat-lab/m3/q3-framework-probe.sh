#!/usr/bin/env bash
# M3 Q3 (read-only): which vibrator HAL instances does the Android 17 framework of the M4 images use?
# Stock munch vendor only registers android.hardware.vibrator.IVibrator/vibratorfeature (no /default); KiProject added
# its own bridge for /default. This scans the framework for the instance strings it really references.
# Container hyperos4-elf-lab:local --network none:
#   /i  dir with the images to scan (ro)     /o  output dir (rw)
#   PROBE_IMAGES (env) image base names in /i, default "system system_ext" (stock A14 control: "system_a system_ext_a")
# Note: AIDL Java DESCRIPTOR is not a compile-time constant, so "<descriptor>/default" is often built at runtime; the
# literal instance strings ("/vibratorfeature", "vibratorfeature") are the reliable signal, compared with the A14 control.
set -uo pipefail
for n in ${PROBE_IMAGES:-system system_ext}; do
  [ -f /i/$n.img ] || continue
  rm -rf /tmp/x /tmp/img; mkdir /tmp/x; dd if=/i/$n.img of=/tmp/img bs=4M status=none
  fsck.erofs --extract=/tmp/x /tmp/img >/dev/null 2>&1; rm -f /tmp/img
  : > /o/probe-$n.txt
  # native code
  find /tmp/x -type f \( -name '*.so' -o -path '*/bin/*' \) -print0 | xargs -0 grep -l -a -E 'IVibrator/|vibratorfeature' 2>/dev/null \
    | sed 's|^/tmp/x/||' | while read -r f; do
        echo "NATIVE $f :: $(grep -a -o -E 'android\.hardware\.vibrator\.IVibrator(Manager)?/[a-z_]+|vibratorfeature' /tmp/x/$f | sort | uniq -c | tr '\n' ' ')" >> /o/probe-$n.txt
      done
  # dex inside jars / apks of framework dirs
  for j in $(find /tmp/x -path '*framework*' -name '*.jar'); do
    rm -rf /tmp/j; mkdir /tmp/j; (cd /tmp/j && unzip -qq -o "$j" 'classes*.dex' 2>/dev/null)
    hits=$(cat /tmp/j/classes*.dex 2>/dev/null | grep -a -o -E 'IVibrator(Manager)?/[a-z_]+|vibratorfeature|VibratorFeature' | sort | uniq -c | tr '\n' ' ')
    [ -n "$hits" ] && echo "DEX ${j#/tmp/x/} :: $hits" >> /o/probe-$n.txt
  done
  # preopted code (dex can live only in .vdex when the jar is stripped)
  find /tmp/x -type f \( -name '*.vdex' -o -name '*.odex' -o -name '*.art' \) -print0 | xargs -0 grep -l -a -E 'IVibrator/|vibratorfeature' 2>/dev/null \
    | sed 's|^/tmp/x/||' | while read -r f; do
        echo "PREOPT $f :: $(grep -a -o -E 'IVibrator(Manager)?/[a-z_]+|vibratorfeature' /tmp/x/$f | sort | uniq -c | tr '\n' ' ')" >> /o/probe-$n.txt
      done
  echo "$n: $(wc -l < /o/probe-$n.txt) files reference vibrator instances"
done
echo PROBE_DONE
