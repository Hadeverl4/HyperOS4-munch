#!/usr/bin/env bash
# Build munch-bootctl (AIDL boot HAL for the munch port) with the Android NDK on the Windows host (Git Bash).
# Output: work/compat-lab/bootctl/out/<name> + SHA256SUMS. Refuses to overwrite an existing output.
# Usage: tools/compat-lab/bootctl/build.sh <version tag, e.g. v1>
set -euo pipefail
tag="${1:?version tag required, e.g. v1}"
[[ "$tag" =~ ^v[0-9]+$ ]] || { echo "bad tag $tag"; exit 2; }
root="$(cd "$(dirname "$0")/../../.." && pwd)"
ndk="${ANDROID_NDK:-$HOME/AppData/Local/Android/Sdk/ndk/28.2.13676358}"
bin="$ndk/toolchains/llvm/prebuilt/windows-x86_64/bin"
src="$root/tools/compat-lab/bootctl/munch_bootctl.cpp"
out="$root/work/compat-lab/bootctl/out-$tag"
name="android.hardware.boot-service.munch"
[[ -e "$out" ]] && { echo "refusing to overwrite $out"; exit 3; }
mkdir -p "$out"
"$bin/clang++.exe" --target=aarch64-linux-android30 -std=c++17 -O2 -Wall -Wextra -Werror \
  -fPIE -pie -fno-exceptions -fno-rtti -static-libstdc++ \
  -Wl,--build-id=sha1 -Wl,-z,relro -Wl,-z,now \
  -o "$out/$name.unstripped" "$src" -llog -ldl
"$bin/llvm-strip.exe" --strip-all -o "$out/$name" "$out/$name.unstripped"
"$bin/llvm-readelf.exe" -h -d --dyn-syms "$out/$name" > "$out/readelf.txt"
( cd "$out" && sha256sum "$name" "$name.unstripped" > SHA256SUMS )
sha256sum "$src" | sed "s|$root/||" > "$out/SOURCE.sha256"
echo "built $out/$name"
cat "$out/SHA256SUMS"
