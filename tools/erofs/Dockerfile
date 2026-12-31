FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends erofs-utils e2fsprogs python3 libxml2-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
CMD ["bash"]
