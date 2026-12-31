# APK/resource inspection and RRO build tools (aapt, apktool, apksigner, zipalign) + erofs-utils.
# No project data baked in; runs with --network none.
FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends aapt apktool apksigner zipalign default-jre-headless erofs-utils python3 unzip zip file openssl \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /w
