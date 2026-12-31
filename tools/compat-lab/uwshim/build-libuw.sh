#!/bin/sh
# Build libuw.so (arm64, Android) without an NDK: freestanding clang + ld.lld, NEEDED libc.so/libdl.so via stub libraries.
# Container hyperos4-kbuild:local --network none:  /src (ro, this directory)  /out (rw)
set -eu
W=/tmp/uw; mkdir -p $W
T="--target=aarch64-linux-android30"
# stub libc.so / libdl.so so that the shim records DT_NEEDED entries (symbols are resolved at runtime by bionic)
cat > $W/libc_stub.c <<'EOF'
void _Unwind_GetIP(void){} void _Unwind_GetLanguageSpecificData(void){} void _Unwind_GetRegionStart(void){}
void _Unwind_SetGR(void){} void _Unwind_SetIP(void){} void dl_iterate_phdr(void){}
EOF
echo 'void dladdr(void){}' > $W/libdl_stub.c
clang $T -fPIC -nostdlib -shared -fuse-ld=lld -Wl,-soname,libc.so -o $W/libc.so $W/libc_stub.c
clang $T -fPIC -nostdlib -shared -fuse-ld=lld -Wl,-soname,libdl.so -o $W/libdl.so $W/libdl_stub.c
clang $T -O2 -fPIC -fno-stack-protector -fno-builtin -ffreestanding -Wall -Werror -c /src/libuw.c -o $W/libuw.o
clang $T -fPIC -nostdlib -shared -fuse-ld=lld \
  -Wl,-soname,libuw.so -Wl,--hash-style=both -Wl,-z,now -Wl,-z,relro -Wl,-z,noexecstack -Wl,--no-undefined-version \
  -Wl,--version-script=/src/libuw.map \
  -o /out/libuw.so $W/libuw.o -L$W -lc -ldl
llvm-readelf -dW /out/libuw.so 2>/dev/null || aarch64-linux-gnu-readelf -dW /out/libuw.so
(llvm-readelf --dyn-syms -W /out/libuw.so 2>/dev/null || aarch64-linux-gnu-readelf --dyn-syms -W /out/libuw.so) | grep -E 'Umunch|Unwind|dl'
aarch64-linux-gnu-readelf -lW /out/libuw.so | grep -E 'LOAD|GNU_STACK|RELRO'
sha256sum /out/libuw.so
