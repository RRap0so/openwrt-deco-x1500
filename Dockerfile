FROM ubuntu:22.04

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    bc binutils bison build-essential ca-certificates clang curl file flex gawk gettext git \
    libncurses-dev libssl-dev mtd-utils openssl patch python3 python3-distutils \
    python3-setuptools rsync squashfs-tools unzip wget xz-utils zstd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work
