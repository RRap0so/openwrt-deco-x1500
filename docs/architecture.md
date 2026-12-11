# How the Deco port fits together

This repository is a build kit for the RTL8198D-based Deco X1500 V1. It
uses upstream OpenWrt's MIPS ImageBuilder and SDK as pinned dependencies.
A native OpenWrt target would require a maintained board definition,
kernel, Ethernet and NAND support, and both radio drivers.

| Layer | Source |
| --- | --- |
| Management and network userspace | OpenWrt ath79/generic packages for big-endian `mips_24kc`. Only the userspace is used. |
| Boot and hardware | Matching Deco Linux 4.4.140, modules, RF tables, thermal tools and boot environment tools from local vendor inputs. Calibration stays on each device. |
| 2.4 GHz | Vendor `rtl8192cd` paired with OpenWrt `wpad`. The association-response patch lets hostapd answer association indications delegated by the driver. |
| 5 GHz | Vendor `rtk_wifi6` paired with its matching hostapd 2.10. |
| Ethernet bridge | OpenWrt `netifd` with a patch for the vendor kernel's bridge API. |
| Queue tuning | An optional service configures the vendor Wi-Fi transmit dispatch and the Linux receive backlog. See [measurements and setup](performance.md). |

[TP-Link's GPL source center](https://www.tp-link.com/de/support/gpl-code/)
lists the Deco X1500. Its X10/W4500/X1500 bundle includes the
`rtl8192cd` and `g6_wifi_driver` source directories in the Realtek kernel
tree. Availability of that source has not established that the published
bundle can reproduce the exact kernel and radio binaries in the tested
firmware. A full driver rebuild requires the matching BSP configuration,
toolchain, and any firmware or other inputs required by those drivers.

See [DFS capability checks](dfs.md) for what the Realtek driver exposes and what would be required to enable additional 5 GHz channels.

## Patch status

- The association response and bridge compatibility patches are used by
  the base image.
- The optional [2.4 GHz FT authentication patch](../patches/903-realtek-ft-auth-response.patch)
  was built and installed on the test units. A 2.4 GHz fast handover
  was not verified. The 5 GHz vendor hostapd is unaffected.
- The [5 GHz beacon experiment](../patches/experimental/902-realtek-5ghz-ds-params.patch)
  adds the DS channel element to the upstream hostapd build. It did not
  replace the working vendor hostapd path.
- The [Ethernet NAPI budget patch](../patches/experimental/realtek-ethernet-napi-budget.patch)
  is a source experiment. It requires a matching vendor kernel rebuild,
  and the build kit does not apply it to the retained kernel binary.

See [NOTICE](../NOTICE) for attribution and component license terms.
