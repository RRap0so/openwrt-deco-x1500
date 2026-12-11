#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail

cd /work
release=24.10.8
target=ath79-generic
imagebuilder="openwrt-imagebuilder-${release}-${target}.Linux-x86_64"
sdk="openwrt-sdk-${release}-${target}_gcc-13.3.0_musl.Linux-x86_64"
upstream="https://downloads.openwrt.org/releases/$release/targets/ath79/generic"
: "${DECO_KERNEL_IMAGE:?Provide the locally extracted kernel volume}"
test -r "$DECO_KERNEL_IMAGE"
test -d "${DECO_VENDOR_ROOT:-/vendor/original}"
: "${DECO_LAN_MAC:?Provide the target unit LAN MAC}"
: "${DECO_2G_MAC:?Provide the target unit 2.4 GHz MAC}"
: "${DECO_5G_MAC:?Provide the target unit 5 GHz MAC}"

mkdir -p /build/downloads
cd /build/downloads
curl -fsSLo sha256sums "$upstream/sha256sums"
for component in "$imagebuilder" "$sdk"; do
    archive="$component.tar.zst"
    checksum=$(awk -v name="$archive" '$2 == name || $2 == "*" name {print $1}' sha256sums)
    [[ "$checksum" =~ ^[a-f0-9]{64}$ ]]
    if [[ ! -f "$archive" ]]; then
        curl -fsS --retry 3 -o "$archive.partial" "$upstream/$archive"
        mv "$archive.partial" "$archive"
    fi
    printf '%s  %s\n' "$checksum" "$archive" | sha256sum -c
    if [[ ! -d "/build/$component" ]]; then
        tar --zstd -C /build -xf "$archive"
    fi
done

cd "/build/$sdk"
./scripts/feeds update base
./scripts/feeds install -p base hostapd
if [[ "${DECO_EMULATED_SDK:-0}" == 1 ]]; then
    python3 /work/scripts/fix-sdk-wrappers.py
fi

cd /work
bash scripts/build-base.sh
bash scripts/prepare-hostapd.sh
python3 scripts/patch-hostapd.py
if [[ "${DECO_2G_FT_PATCH:-0}" == 1 ]]; then
    cp patches/903-realtek-ft-auth-response.patch \
        "/build/$sdk/feeds/base/package/network/services/hostapd/patches/"
fi
make -C "/build/$sdk" package/hostapd/clean
make -C "/build/$sdk" package/hostapd/compile CONFIG_AUTOREMOVE=n -j2
bash scripts/prepare-netifd.sh
python3 scripts/assemble.py
bash scripts/package.sh
