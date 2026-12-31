# Toolchain-only image for building the AOSP host `checkvintf` outside Soong.
# No project sources are baked in; the build itself runs with --network none.
FROM debian:forky-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      clang lld libc++-dev libc++abi-dev zlib1g-dev \
      default-jdk-headless libcommons-cli-java \
      flex bison libssl-dev libjsoncpp-dev \
      file binutils ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /build
