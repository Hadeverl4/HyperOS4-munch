#!/usr/bin/env bash
# Host wrapper (Git Bash, from project root):
#   bash tools/compat-lab/checkvintf-a17/run-host.sh <tool-dir> <log-file> [kernel=<ver>:<config>] \
#        system=<dir> vendor=<dir> [odm=<dir>] [product=<dir>] [system_ext=<dir>] [apex=<dir>] [-- extra checkvintf args]
# Everything is mounted read-only and the container has no network.
set -euo pipefail
tool=$1; log=$2; shift 2
P=$(pwd -W 2>/dev/null || pwd)
dargs=(--rm --network none -v "$P/$tool:/tool:ro" -v "$P/tools/compat-lab/checkvintf-a17:/scripts:ro")
extra=()
while (( $# )); do
  case "$1" in
    --) shift; extra=("$@"); break;;
    kernel=*) kv=${1#kernel=}; dargs+=(-e "KERNEL_VERSION=${kv%%:*}" -v "$P/${kv#*:}:/kernel/config:ro");;
    *=*) dargs+=(-v "$P/${1#*=}:/p/${1%%=*}:ro");;
    *) echo "bad arg $1" >&2; exit 2;;
  esac
  shift
done
mkdir -p "$(dirname "$log")"
MSYS_NO_PATHCONV=1 docker run "${dargs[@]}" hyperos4-checkvintf-build:local bash /scripts/run.sh "${extra[@]}" > "$log" 2>&1 || true
grep -vE "^\[INFO\] (Sysprop|get[A-Za-z]+: Reading|Fetch|List|Get modified time)" "$log"
