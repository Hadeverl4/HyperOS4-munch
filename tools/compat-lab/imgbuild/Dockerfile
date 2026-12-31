# EROFS rebuild toolchain (newer erofs-utils with xattr extraction). No project data baked in.
FROM debian:forky-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends erofs-utils attr libcap2-bin python3 file \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /b
