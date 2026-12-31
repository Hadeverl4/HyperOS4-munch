#!/usr/bin/env bash
# Build AOSP android17-release secilc (external/selinux, pinned commit) outside Soong.
# Runs in hyperos4-checkvintf-build:local with --network none.
#   /archives (ro): libsepol.tar.gz secilc.tar.gz   /out (rw): secilc + build-info.txt
set -euo pipefail
S=/sbuild; rm -rf $S; mkdir -p $S/libsepol $S/secilc $S/obj /out
tar -xzf /archives/libsepol.tar.gz -C $S/libsepol
tar -xzf /archives/secilc.tar.gz -C $S/secilc
flex -o $S/obj/cil_lexer.c $S/libsepol/cil/src/cil_lexer.l
mkdir -p $S/inc/sepol && ln -s $S/libsepol/cil/include/cil $S/inc/sepol/cil   # <sepol/cil/cil.h>
CF="-I$S/inc -O2 -w -D_GNU_SOURCE -DHAVE_REALLOCARRAY -I$S/libsepol/include -I$S/libsepol/src -I$S/libsepol/cil/include -I$S/libsepol/cil/src"
pids=()
for f in $S/libsepol/src/*.c $S/libsepol/cil/src/*.c $S/obj/cil_lexer.c $S/secilc/secilc.c; do
  clang $CF -c "$f" -o "$S/obj/$(echo "$f" | tr '/' '_').o" & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || { echo COMPILE FAILED >&2; exit 1; }; done
clang -static -fuse-ld=lld -o /out/secilc $S/obj/*.o
strip /out/secilc
{
  echo "built_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "source=AOSP platform/external/selinux android17-release (libsepol + secilc), see logs/compat-lab/secilc-a17-sources.tsv"
  echo "compiler=$(clang --version | head -1); static glibc (Debian); not a Soong build"
  echo "libsepol_version=$(cat $S/libsepol/VERSION)"
  echo "binary_sha256=$(sha256sum /out/secilc | cut -d' ' -f1)"
  (cd /archives && sha256sum *.tar.gz)
} > /out/build-info.txt
cat /out/build-info.txt
