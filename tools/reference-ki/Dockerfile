FROM hyperos4-erofs:local
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends zstd \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
CMD ["bash"]
