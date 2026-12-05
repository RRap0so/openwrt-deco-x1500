#!/bin/bash
set -euo pipefail
cd /build/openwrt-sdk-24.10.8-ath79-generic_gcc-13.3.0_musl.Linux-x86_64
cat > .config <<'EOF'
CONFIG_TARGET_ath79=y
CONFIG_TARGET_ath79_generic=y
CONFIG_PACKAGE_wpad-openssl=y
# CONFIG_PACKAGE_wpad-basic-mbedtls is not set
CONFIG_PACKAGE_hostapd-common=y
CONFIG_PACKAGE_hostapd-utils=y
CONFIG_DRIVER_11N_SUPPORT=y
CONFIG_DRIVER_11AC_SUPPORT=y
CONFIG_DRIVER_11AX_SUPPORT=y
# CONFIG_ALL is not set
# CONFIG_ALL_NONSHARED is not set
# CONFIG_ALL_KMODS is not set
EOF
make defconfig > /build/sdk-defconfig.log 2>&1
make package/hostapd/prepare V=s -j2 > /build/hostapd-prepare.log 2>&1
find build_dir -path '*/src/drivers/driver_nl80211.c' -print
