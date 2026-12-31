#!/usr/bin/env bash
# Generate genuine HIDL interface inheritance metadata the way Soong does:
#   hidl-gen -L inheritance-hierarchy <roots> <fq interface>   (per interface)
#   -> joined JSON array -> hidl_metadata_parser -> metadata.cpp
# hidl-gen and hidl_metadata_parser are built here from the pinned
# android17-release system/tools/hidl sources.
#
# Runs in hyperos4-checkvintf-build:local with --network none:
#   /archives (ro), /scripts (ro), /out (rw)
# Output: /out/hidl_inheritance_hierarchy.json, /out/hidl_metadata.cpp, /out/gen-info.txt
#
# Scope: every `hidl_interface` module found in the four primary AOSP HIDL
# roots (hardware/interfaces, frameworks/hardware/interfaces,
# system/hardware/interfaces, system/libhidl/transport). hidl_interface /
# prebuilt_hidl_interfaces modules living in other AOSP repositories (tests,
# device/vendor specific) are NOT included.
set -euo pipefail
A=/archives; S=/hbuild/src; O=/hbuild/obj; T=/hbuild/aosp; OUT=/out
rm -rf /hbuild; mkdir -p "$S" "$O" "$T" "$OUT"

for n in hidl libbase liblog libcutils libutils fmtlib libhwbinder jsoncpp; do
  mkdir -p "$S/$n"; tar -xzf "$A/$n.tar.gz" -C "$S/$n"
done
mkdir -p "$T/hardware/interfaces" "$T/frameworks/hardware/interfaces" "$T/system/hardware/interfaces" "$T/system/libhidl"
tar -xzf "$A/hidl-hardware.tar.gz"   -C "$T/hardware/interfaces" --wildcards '*.hal' '*Android.bp' 'current.txt'
tar -xzf "$A/hidl-frameworks.tar.gz" -C "$T/frameworks/hardware/interfaces" --wildcards '*.hal' '*Android.bp' 'current.txt'
tar -xzf "$A/hidl-system.tar.gz"     -C "$T/system/hardware/interfaces" --wildcards '*.hal' '*Android.bp' 'current.txt'
tar -xzf "$A/libhidl.tar.gz"         -C "$T/system/libhidl" --wildcards '*.hal' '*Android.bp' 'transport/current.txt'

H=$S/hidl
CXXFLAGS="-std=gnu++23 -stdlib=libc++ -O1 -g0 -D_FILE_OFFSET_BITS=64 -DFMT_HEADER_ONLY -w"
INC="-I$S/libbase/include -I$S/liblog/include -I$S/libcutils -I$S/fmtlib/include
 -I$S/libutils/include -I$S/libutils/binder/include -I$S/libhwbinder
 -I$H -I$H/utils/include -I$H/hashing/include -I$H/host_utils/include -I$O -I$S/jsoncpp/include
 -I$H/utils/include/hidl-util -I$H/host_utils/include/hidl-util -I$H/hashing/include/hidl-hash"

# flex / bison (Soong: yacc gen_location_hh + gen_position_hh)
bison -Wno-deprecated -Wno-other --defines="$O/hidl-gen_y.h" -o "$O/hidl-gen_y.cpp" "$H/hidl-gen_y.yy"
flex -o "$O/hidl-gen_l.cpp" "$H/hidl-gen_l.ll"
ls "$O"

pids=()
cc1() { local o="$O/$(echo "$1" | tr '/' '_' | sed 's/\.cpp$//').o"; clang++ $CXXFLAGS $INC -c "$1" -o "$o" & pids+=($!); }
LB=$S/libbase; LL=$S/liblog
for f in $LB/chrono_utils.cpp $LB/file.cpp $LB/hex.cpp $LB/logging.cpp $LB/parsebool.cpp \
         $LB/posix_strerror_r.cpp $LB/process.cpp $LB/properties.cpp $LB/result.cpp \
         $LB/stringprintf.cpp $LB/strings.cpp $LB/threads.cpp $LB/errors_unix.cpp \
         $H/utils/FQName.cpp $H/utils/FqInstance.cpp $H/hashing/Hash.cpp \
         $H/host_utils/Formatter.cpp $H/host_utils/StringHelper.cpp \
         $H/Annotation.cpp $H/ArrayType.cpp $H/CompoundType.cpp $H/ConstantExpression.cpp \
         $H/DeathRecipientType.cpp $H/DocComment.cpp $H/EnumType.cpp $H/FmqType.cpp \
         $H/HandleType.cpp $H/HidlTypeAssertion.cpp $H/Interface.cpp $H/Location.cpp \
         $H/MemoryType.cpp $H/Method.cpp $H/NamedType.cpp $H/PointerType.cpp $H/ScalarType.cpp \
         $H/Scope.cpp $H/StringType.cpp $H/Type.cpp $H/TypeDef.cpp $H/VectorType.cpp \
         $H/AST.cpp $H/Coordinator.cpp $H/generateCpp.cpp $H/generateCppImpl.cpp \
         $H/generateDependencies.cpp $H/generateFormattedHidl.cpp \
         $H/generateInheritanceHierarchy.cpp $H/generateJava.cpp $H/generateJavaImpl.cpp \
         $H/generateVts.cpp $H/main.cpp $O/hidl-gen_y.cpp $O/hidl-gen_l.cpp          $S/jsoncpp/src/lib_json/json_reader.cpp $S/jsoncpp/src/lib_json/json_value.cpp          $S/jsoncpp/src/lib_json/json_writer.cpp; do cc1 "$f"; done
for f in $LL/log_event_list.cpp $LL/log_event_write.cpp $LL/logger_name.cpp $LL/logger_read.cpp \
         $LL/logger_write.cpp $LL/logprint.cpp $LL/properties.cpp; do
  o="$O/liblog_$(basename "${f%.cpp}").o"
  clang++ $CXXFLAGS -DLIBLOG_LOG_TAG=1006 -DSNET_EVENT_LOG_TAG=1397638484 -DANDROID_DEBUGGABLE=0 $INC -c "$f" -o "$o" & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || { echo "COMPILE FAILED" >&2; exit 1; }; done
clang++ -stdlib=libc++ -fuse-ld=lld -o /hbuild/hidl-gen "$O"/*.o -lcrypto -lpthread
clang++ $CXXFLAGS -I$S/jsoncpp/include "$H/metadata/parser.cpp" "$O"/*json_reader.o "$O"/*json_value.o "$O"/*json_writer.o -fuse-ld=lld -o /hbuild/hidl_metadata_parser

ROOTS="-r android.hardware:hardware/interfaces -r android.hidl:system/libhidl/transport
 -r android.frameworks:frameworks/hardware/interfaces -r android.system:system/hardware/interfaces"

cd "$T"
declare -A ROOTDIR=( [android.hardware]=hardware/interfaces [android.hidl]=system/libhidl/transport
                     [android.frameworks]=frameworks/hardware/interfaces [android.system]=system/hardware/interfaces )
: > /hbuild/list.txt
# Every Android.bp that declares a hidl_interface: name + the I*.hal it lists in srcs.
while IFS= read -r bp; do
  name=$(awk '/^hidl_interface[[:space:]]*\{/{f=1} f&&/name:/{gsub(/[",]/,"");print $2; exit}' "$bp")
  [[ -z "$name" ]] && continue
  dir=$(dirname "$bp")
  for hal in $(awk '/^hidl_interface[[:space:]]*\{/{f=1} f' "$bp" | grep -oE '"I[A-Za-z0-9_]+\.hal"' | tr -d '"' | sort -u); do
    [[ -f "$dir/$hal" ]] || { echo "MISSING $dir/$hal" >&2; exit 1; }
    echo "$name::${hal%.hal}" >> /hbuild/list.txt
  done
done < <(grep -rlE '^hidl_interface[[:space:]]*\{' --include=Android.bp hardware frameworks system | sort)
sort -u -o /hbuild/list.txt /hbuild/list.txt
echo "interfaces to process: $(wc -l < /hbuild/list.txt)"

mkdir -p /hbuild/json
fail=0
while IFS= read -r fq; do
  if ! /hbuild/hidl-gen -p "$T" -L inheritance-hierarchy $ROOTS "$fq" > "/hbuild/json/$fq.json" 2> "/hbuild/json/$fq.err"; then
    echo "hidl-gen FAILED for $fq: $(head -3 "/hbuild/json/$fq.err")" >&2; fail=$((fail+1))
  fi
done < /hbuild/list.txt
echo "hidl-gen failures: $fail"
[[ $fail -eq 0 ]] || exit 1

# joinJsonObjectsToArrayRule equivalent: one JSON array of all objects (sorted by interface name).
{
  echo "["
  first=1
  while IFS= read -r fq; do
    [[ $first -eq 1 ]] || echo ","
    first=0
    cat "/hbuild/json/$fq.json"
  done < /hbuild/list.txt
  echo "]"
} > "$OUT/hidl_inheritance_hierarchy.json"
/hbuild/hidl_metadata_parser "$OUT/hidl_inheritance_hierarchy.json" > "$OUT/hidl_metadata.cpp"
{
  echo "generated_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "interfaces=$(wc -l < /hbuild/list.txt)"
  echo "hidl_gen=built from pinned system/tools/hidl (android17-release), Debian clang/flex/bison, OpenSSL libcrypto (instead of BoringSSL), AOSP external/jsoncpp"
  echo "scope=hidl_interface modules in hardware/interfaces, frameworks/hardware/interfaces, system/hardware/interfaces, system/libhidl/transport"
  echo "json_sha256=$(sha256sum "$OUT/hidl_inheritance_hierarchy.json" | cut -d' ' -f1)"
  echo "cpp_sha256=$(sha256sum "$OUT/hidl_metadata.cpp" | cut -d' ' -f1)"
} > "$OUT/gen-info.txt"
cat "$OUT/gen-info.txt"
grep -c 'HidlInterfaceMetadata{' "$OUT/hidl_metadata.cpp"
grep -A8 'android.hardware.thermal@2.0::IThermal"' "$OUT/hidl_metadata.cpp" | head -9
