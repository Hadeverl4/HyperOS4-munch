FROM hyperos4-reference-inspect:local
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends secilc checkpolicy file \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
CMD ["bash"]
