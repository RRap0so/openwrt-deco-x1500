#!/bin/bash
set -euo pipefail
cd /build/openwrt-imagebuilder-24.10.8-ath79-generic.Linux-x86_64
make image PROFILE=tplink_archer-c7-v5 PACKAGES='luci-ssl wpad-openssl hostapd-utils iw-full iwinfo ip-full uboot-envtools -wpad-basic-mbedtls -dnsmasq -firewall4 -odhcpd-ipv6only -ppp -ppp-mod-pppoe' > /build/imagebuilder.log 2>&1
printf 'OpenWrt base filesystem assembled.\n'
