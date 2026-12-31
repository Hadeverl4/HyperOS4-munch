# Kernel trial-build toolchain (clang 16, as close as Debian offers to common 4.19 Android kernel toolchains).
# No project data baked in; builds run with --network none.
FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      clang-16 lld-16 llvm-16 make bc bison flex libssl-dev libelf-dev python3 python-is-python3 perl cpio kmod \
      gcc gcc-aarch64-linux-gnu gcc-arm-linux-gnueabi libc6-dev xz-utils lz4 zstd rsync patch file ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && for t in clang clang++ ld.lld llvm-ar llvm-nm llvm-objcopy llvm-objdump llvm-strip llvm-readelf llvm-size; do ln -sf /usr/bin/$t-16 /usr/local/bin/$t; done
WORKDIR /k
