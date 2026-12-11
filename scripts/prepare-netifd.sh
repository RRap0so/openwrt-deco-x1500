#!/bin/bash
set -euo pipefail
cd /build/openwrt-sdk-25.12.6-ath79-generic_gcc-14.3.0_musl.Linux-x86_64
./scripts/feeds install -p base netifd
package=feeds/base/package/network/config/netifd
mkdir -p "$package/patches"
cp /work/patches/902-netifd-vendor-bridge-vlan-compat.patch "$package/patches/"
sed -i '/^CONFIG_PACKAGE_netifd=/d; /^# CONFIG_PACKAGE_netifd is not set$/d' .config
printf '\nCONFIG_PACKAGE_netifd=y\n' >> .config
make defconfig
make package/netifd/prepare V=s -j2
make package/netifd/compile V=s -j2
find build_dir -path '*/.pkgdir/netifd/sbin/netifd' -print
