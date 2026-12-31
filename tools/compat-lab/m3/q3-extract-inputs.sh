#!/usr/bin/env bash
# M3 Q3 (read-only on images): copy the text inputs Q3 needs out of EROFS images, one image at a time.
# Container hyperos4-elf-lab:local --network none. Mounts:
#   /g   work/pudding-global-404/partitions (ro: donor Android 17 system, system_ext, product)
#   /m   work/munch/partitions               (ro: stock OS1.0.15.0 vendor_a.img, odm_a.img; SHA 8c2e52e2 / 04e813b1)
#   /o   work/compat-lab/m3-q3               (rw)
# Output: /o/donor-upper/{system,system_ext,product}/etc/{selinux,vintf} + build.prop
#         /o/stock-vendor/{etc/selinux,etc/vintf,etc/init,etc/*.rc,build.prop,lib/modules list,...} + filelist.tsv
#         /o/stock-odm/...  (same) ; filelist.tsv = mode uid gid size path [-> link]
#         /o/stock-{vendor,odm}.tar = whole tree (symlinks/modes kept; no xattrs) for host-side ELF/rc analysis
set -euo pipefail
# Q3_PARTS (env): "donor stock" (default) | "stock" -- donor product.img (3.9 GB) fails to copy while other projects'
# containers hold ~6 GB of the 8 GB Docker VM (cp: Cannot allocate memory); its small selinux/vintf files are then
# read on the host with erofs-pick.py instead.
PARTS="${Q3_PARTS:-donor stock}"
ext() { rm -rf /tmp/x /tmp/img; mkdir /tmp/x; dd if="$1" of=/tmp/img bs=4M status=none; fsck.erofs --extract=/tmp/x /tmp/img >/dev/null 2>&1 || echo "fsck rc $? for $1"; rm -f /tmp/img; }   # local copy: random reads on the Windows bind mount are very slow
for n in system system_ext product; do
  case " $PARTS " in *" donor "*) ;; *) continue;; esac
  ext /g/$n.img
  r=/tmp/x; [ -d /tmp/x/system/etc ] && [ $n = system ] && r=/tmp/x/system
  mkdir -p /o/donor-upper/$n/etc
  cp -a $r/etc/selinux $r/etc/vintf /o/donor-upper/$n/etc/ 2>/dev/null || true
  cp -a $r/build.prop /o/donor-upper/$n/ 2>/dev/null || true
  echo "donor $n: $(find /o/donor-upper/$n -type f | wc -l) files"
done
for n in vendor odm; do
  case " $PARTS " in *" stock "*) ;; *) continue;; esac
  ext /m/${n}_a.img
  d=/o/stock-$n; rm -rf $d; mkdir -p $d
  (cd /tmp/x && find . -mindepth 1 -printf '%m\t%U\t%G\t%s\t%P' \( -type l -printf '\t-> %l' -o -true \) -printf '\n' | sort -t$'\t' -k5) > $d/filelist.tsv
  for p in etc/selinux etc/vintf etc/init etc/permissions build.prop default.prop etc/fstab.qcom ueventd.rc etc/ueventd.rc \
           etc/thermal-engine.conf etc/perf etc/powerhint.xml etc/seccomp_policy lib/modules/modules.load lib/modules/modules.dep \
           lib/modules/modules.alias lib/modules/modules.softdep lib/modules/modules.blocklist; do
    [ -e /tmp/x/$p ] && { mkdir -p $d/$(dirname $p); cp -a /tmp/x/$p $d/$(dirname $p)/; } || true
  done
  find /tmp/x -maxdepth 1 -name '*.rc' -exec cp -a {} $d/ \; 2>/dev/null || true
  [ -d /tmp/x/lib/modules ] && { mkdir -p $d/lib/modules; cp /tmp/x/lib/modules/* $d/lib/modules/ 2>/dev/null || true; }
  [ -d /tmp/x/bin ] && { mkdir -p $d/bin; find /tmp/x/bin -maxdepth 1 -name '*.sh' -exec cp {} $d/bin/ \; ; }
  tar -C /tmp/x -cf /o/stock-$n.tar .
  find /tmp/x/etc -maxdepth 1 -name '*.rc' -exec cp -a {} $d/etc/ \; 2>/dev/null || true
  echo "stock $n: $(wc -l < $d/filelist.tsv) entries, copied $(find $d -type f | wc -l) files"
done
echo Q3_INPUTS_DONE
