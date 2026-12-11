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

## Build locally

Follow the [source-only build guide](docs/build.md) for the Docker commands,
vendor inputs, device settings, and output checks. See
[how the port fits together](docs/architecture.md) for the upstream OpenWrt
components, Realtek dependencies, and patch status. The [release checklist](docs/release-checklist.md)
tracks what remains before a wider release.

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
