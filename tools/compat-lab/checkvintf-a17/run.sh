#!/usr/bin/env bash
# Run AOSP host checkvintf (--check-compat) inside the container.
#   /tool/checkvintf (ro)        built by build.sh
#   /p/<partition> (ro)          one mount per partition: system vendor odm product system_ext apex
#   /kernel/config (ro, opt.)    kernel config; version given by $KERNEL_VERSION
# Extra arguments are passed through to checkvintf (e.g. --property k=v).
#
# IMPORTANT: HostFileSystem::resolve() matches `prefix + "/"`, so a single
# `--dirmap /:<root>` (or --rootdir) can never match "/system/..." ("//").
# Partitions are mapped one by one, as AOSP's check_target_files_vintf.py
# does. Partitions that are not mounted are mapped to an empty directory so
# lookups return NAME_NOT_FOUND instead of "Cannot resolve path".
set -uo pipefail
args=()
for p in system vendor odm product system_ext apex; do
  if [[ -d "/p/$p" ]]; then args+=(--dirmap "/$p:/p/$p"); else mkdir -p "/tmp/empty/$p"; args+=(--dirmap "/$p:/tmp/empty/$p"); fi
done
if [[ -n "${KERNEL_VERSION:-}" && -f /kernel/config ]]; then args+=(--kernel "$KERNEL_VERSION:/kernel/config"); fi
args+=("$@")
echo "CMD: checkvintf --check-compat ${args[*]}"
echo "TOOL_SHA256: $(sha256sum /tool/checkvintf | cut -d' ' -f1)"
# stdout is block-buffered when not a tty and would interleave with stderr
# mid-line, so capture the two streams separately.
/tool/checkvintf --check-compat "${args[@]}" > /tmp/stdout.txt 2> /tmp/stderr.txt
rc=$?
echo "===== STDERR (errors/warnings) ====="; sed 's/\[[0-9;]*m//g' /tmp/stderr.txt
echo "===== STDOUT (full, incl. every Fetch/List line) ====="; cat /tmp/stdout.txt
echo "EXIT=$rc"
