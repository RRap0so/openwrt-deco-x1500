# OpenWrt for the TP-Link Deco X1500 V1

An experimental OpenWrt 24.10.8 userspace port for the Deco X1500 V1. It replaces the TP-Link management stack with LuCI, SSH, UCI and OpenWrt networking while retaining the vendor kernel and hardware drivers.

Tested as an Ethernet-backed access point on one EU X1500 V1. Both Wi-Fi bands work, configuration survives reboot, and an iPhone reached approximately 500 Mbps download with reported 1 ms jitter.

## Hardware and software

| Component | Configuration |
| --- | --- |
| Device | TP-Link Deco X1500 V1, EU |
| SoC | Realtek RTL8198D, big-endian MIPS |
| Userspace | OpenWrt 24.10.8 |
| Kernel | Vendor Linux 4.4.140 |
| 2.4 GHz | rtl8192cd with patched OpenWrt hostapd |
| 5 GHz | rtk_wifi6 with vendor hostapd 2.10 |
| Ethernet | Gigabit, bridged AP mode |
| Configuration | Runtime-data UBIFS bound at /etc |

The tested kernel, modules and vendor components came from firmware 1.4.0 Build 20251222 Rel. 45343. Keep these components matched.

The AP bridges Wi-Fi and Ethernet onto the existing LAN. Its DHCP server and IPv4/IPv6 routing are disabled; the upstream router supplies routing and the existing DHCP service supplies client addresses.

## Repository layout

- `files/` — root filesystem overlay: board setup, Wi-Fi integration, thermal control, calibration reader and persistent configuration support.
- `scripts/` — userspace assembly and UBI packaging recipes.
- `patches/` — Realtek association-response support and netifd bridge compatibility.
- `NOTICE` — upstream attribution and licensing notes.

## Building

Use a Linux build environment with Python 3, OpenSSL, binutils, squashfs-tools and mtd-utils, plus the OpenWrt SDK/ImageBuilder prerequisites.

Prepare these inputs:

- OpenWrt 24.10.8 ath79/generic ImageBuilder and SDK, extracted under `/build` using their original directory names. The ath79 profile supplies architecture-compatible userspace packages; its kernel and drivers are not used in the finished image.
- A matching extracted vendor root filesystem at `/vendor/original`.
- The matching kernel volume extracted from your own firmware backup.
- This repository mounted at `/work`.

Set the factory MAC addresses belonging to your unit:

```sh
export DECO_LAN_MAC='<your LAN MAC>'
export DECO_2G_MAC='<your 2.4 GHz radio MAC>'
export DECO_5G_MAC='<your 5 GHz radio MAC>'
export DECO_KERNEL_IMAGE='/vendor/kernel.bin'
```

Then run:

```sh
cd /work
bash scripts/build-base.sh
bash scripts/prepare-hostapd.sh
python3 scripts/patch-hostapd.py

SDK=/build/openwrt-sdk-24.10.8-ath79-generic_gcc-13.3.0_musl.Linux-x86_64
make -C "$SDK" package/hostapd/clean
make -C "$SDK" package/hostapd/compile CONFIG_AUTOREMOVE=n -j2

bash scripts/prepare-netifd.sh
python3 scripts/assemble.py
bash scripts/package.sh
```

The output is written to `out/`. Administrator and Wi-Fi credentials are generated locally in `private/credentials.json`. Both radios start disabled; enable them after Ethernet management is verified.

These recipes derive from the working device's build workflow. A fresh end-to-end build of this parameterized release has not yet been validated.

## Installation and recovery

The output is a raw UBI image for the tested flash layout, not a stock web-upgrade or generic LuCI sysupgrade image. Automated flashing is not included.

Before installation, verify the target's hardware revision, partition geometry, active boot slot and recovery access. Back up your own firmware, boot environment and factory data. Preserve your unit's radio calibration and identity.

The tested installation wrote the inactive firmware slot, verified its kernel and root filesystem, then changed the boot selection. Do not copy partition-write commands from another device without checking its layout.

On the tested unit, bootloader recovery was reachable at `192.168.0.1`. An official 1.0.6 Build 20240111 recovery image restored stock firmware; the tested 1.4.0 recovery upload was rejected. Confirm the image's region and hardware support before using recovery.

## Optional packet processing tuning

An optional startup service dispatches 5 GHz transmit work to another CPU and increases the receive backlog to absorb bursts. See [installation, measurements and rollback](docs/performance.md). It was tested on one AP and is not enabled by default.

## Compatibility notes

- The retained kernel lacks bridge VLAN filtering. The netifd patch omits the unsupported disabled-filtering attribute during bridge creation; it does not add VLAN support.
- The Realtek 2.4 GHz driver needs the association-response callback supplied by the hostapd patch.
- Modern hostapd produced unusable 5 GHz security advertisements in testing. A separate procd service runs the matching vendor hostapd 2.10 for that radio.
- The tested radio settings were 2.4 GHz HT20/channel 6 and 5 GHz VHT80/channel 36 with the ES regulatory configuration. The current Wi-Fi script deliberately limits settings to those tested combinations.
- Band steering, coordinated roaming, router/firewall operation and other hardware revisions are not validated.
- The vendor Linux 4.4 kernel remains in use. This is not official OpenWrt support.

## License

Project integration code is GPL-2.0-only. External components retain their own licenses. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

The Wi-Fi integration builds on [adaasch/mr1500x-openwrt](https://github.com/adaasch/mr1500x-openwrt), adapted for the X1500's big-endian platform and flash layout.
