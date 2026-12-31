#!/usr/bin/env bash
# Fetch genuine Google AOSP sources needed to build the host `checkvintf`
# tool from the `android17-release` branch. Every repository is pinned to an
# immutable commit SHA (resolved from refs/heads/android17-release on
# 2026-11-20). Archives come only from https://android.googlesource.com.
#
# Usage:  bash tools/compat-lab/fetch-checkvintf-a17-sources.sh [--verify]
#   (run from the project root)
#
# Output: work/compat-lab/checkvintf-a17/archives/*.tar.gz  (+ single files)
#         (hidl-* / libhidl archives are the HIDL .hal sources used to generate
#          genuine HIDL interface inheritance metadata with hidl-gen)
#         logs/compat-lab/checkvintf-a17-sources.tsv        (name, repo, commit, subdir, bytes, sha256)
#
# NOTE: gitiles re-generates tar.gz on demand, so archive bytes are not
# guaranteed reproducible between downloads; the commit SHA is the real pin.
# `--verify` re-hashes the local files against the recorded TSV only.
set -euo pipefail

G=https://android.googlesource.com
OUT=work/compat-lab/checkvintf-a17/archives
TSV=logs/compat-lab/checkvintf-a17-sources.tsv

# name | repo | commit | subdir ("" = whole repo)
SOURCES='
libvintf|platform/system/libvintf|df89ad736e14ac375f61d50fa543ae7cd746a140|
libbase|platform/system/libbase|fef4173e19d97cd4b4fc09a06bccbf800d0d3937|
liblog|platform/system/logging|d35ba620451b28512f46ebb5421f783fd77968d5|liblog
tinyxml2|platform/external/tinyxml2|33ba115074c80a720826efffab1937d5b355c3b8|
libutils|platform/system/core|545d2487e38192a2ce25040897ced877cf6b4f53|libutils
libcutils|platform/system/core|545d2487e38192a2ce25040897ced877cf6b4f53|libcutils/include
hidl|platform/system/tools/hidl|5d0e05e6535fea94a674a359102bdd42944714f4|
aidl-metadata|platform/system/tools/aidl|9a94664f74536bf28010207fd1804b04c6435e2c|metadata
xsdc|platform/system/tools/xsdc|f1f0c793dc404e716ac73beb1a8bef9cef97a40d|
fcm-exclude|platform/hardware/interfaces|0162af698935100a590b7359581ac8b1b80693e5|compatibility_matrices/exclude
libkver|platform/packages/modules/Gki|968142477afa61c98b9f7a1b9f4cce2d1ed5ca91|libkver
fmtlib|platform/external/fmtlib|e3bef0ad2e9d4ea38ba3b4b2b59e0514f7025fed|
hidl-hardware|platform/hardware/interfaces|0162af698935100a590b7359581ac8b1b80693e5|
hidl-frameworks|platform/frameworks/hardware/interfaces|9de6d032a248523c22d0bd86e224d1762355c41e|
hidl-system|platform/system/hardware/interfaces|9c3469aa3d4aeec5b2bc8e8ae8fdb4437dab4edb|
libhidl|platform/system/libhidl|061055fc4dad78e5d25a77d9217001794656f16b|
libhwbinder|platform/system/libhwbinder|2f5282448223b97c541181a5b94a05c2ac17ff17|include
jsoncpp|platform/external/jsoncpp|97cca484243e0dadc1da054e63823a5ce7478e54|
'
# single files: name | repo | commit | path
FILES='
ApexInfoList.xsd|platform/system/apex|ce2bb9f710183c864040401d859874b5723e44d8|apexd/ApexInfoList.xsd
'

if [[ "${1:-}" == "--verify" ]]; then
  fail=0
  # NB: tab is IFS whitespace, so `read` would collapse the empty subdir
  # column and shift the fields; pick name + sha256 with awk instead.
  while IFS='|' read -r name sha; do
    [[ "$name" == "name" ]] && continue
    f="$OUT/$name"
    [[ -f "$f.tar.gz" ]] && f="$f.tar.gz"
    got=$(sha256sum "$f" | cut -d' ' -f1)
    if [[ "$got" == "$sha" ]]; then echo "OK   $name"; else echo "FAIL $name"; fail=1; fi
  done < <(awk -F'\t' '{print $1 "|" $6}' "$TSV")
  exit $fail
fi

mkdir -p "$OUT" "$(dirname "$TSV")"
printf 'name\trepo\tcommit\tsubdir_or_path\tbytes\tsha256\n' > "$TSV.tmp"

while IFS='|' read -r name repo commit sub; do
  [[ -z "$name" ]] && continue
  url="$G/$repo/+archive/$commit${sub:+/$sub}.tar.gz"
  f="$OUT/$name.tar.gz"
  # Reuse an already downloaded archive when the recorded commit and SHA256 still match.
  if [[ -f "$f" && -f "$TSV" ]] && grep -qP "^$name	[^	]+	$commit	[^	]*	[0-9]+	$(sha256sum "$f" | cut -d' ' -f1)$" "$TSV"; then
    echo "KEEP $name"
  else
    echo "GET $url"
    curl -fsSL --retry 3 -m 1800 -o "$f" "$url"
    tar -tzf "$f" > /dev/null   # integrity of gzip/tar stream
  fi
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$repo" "$commit" "$sub" \
    "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)" >> "$TSV.tmp"
done <<< "$SOURCES"

while IFS='|' read -r name repo commit path; do
  [[ -z "$name" ]] && continue
  url="$G/$repo/+/$commit/$path?format=TEXT"
  f="$OUT/$name"
  echo "GET $url"
  curl -fsSL --retry 3 -m 120 "$url" | base64 -d > "$f"
  [[ -s "$f" ]]
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$name" "$repo" "$commit" "$path" \
    "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)" >> "$TSV.tmp"
done <<< "$FILES"

mv "$TSV.tmp" "$TSV"
echo "Wrote $TSV"
