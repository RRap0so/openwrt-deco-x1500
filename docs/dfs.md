# DFS support on the Deco X1500 V1

The port currently allows channels 36–48 at 80 MHz. The radio setup
uses center channel 42 and the retained Realtek driver and vendor
hostapd. Selecting a frequency in a scan does not demonstrate DFS AP
operation.

TP-Link's X10/W4500/X1500 GPL bundle includes vendor DFS code in
`g6_wifi_driver/core/rtw_dfs.c`. The driver exposes vendor status and
controls in `os_dep/linux/rtw_proc.c` when built with the relevant DFS
options. The published source alone does not establish which options
were enabled in the shipping module or which events hostapd receives.

## Collect capability evidence

From a workstation with SSH access to the AP, run:

```sh
ssh root@<ap-management-address> 'sh -s' < scripts/check-dfs.sh
```

The check reads the country and PHY channel flags and reports whether
the vendor driver exposes DFS status. It does not change the radio.
The presence of the status interface alone does not establish DFS
operation.

## What a DFS implementation must demonstrate

For the configured country's permitted DFS block and channel width:

- A channel availability check completes before the AP transmits.
- Radar detection while serving clients causes the AP to stop
  transmitting on the affected channel and change to a permitted one.
- The driver enforces the non-occupancy period for affected channels.

Validate those behaviors with the matching Realtek module and vendor
hostapd on a controlled RF setup before allowing the channel in
`deco-wifi`. An idle channel, a channel shown in a scan, or a successful
client connection is insufficient to validate radar handling.

See [OpenWrt's DFS documentation](https://openwrt.org/docs/guide-user/network/wifi/basic#dfs_radar_detection).

## Experimental hostapd configuration

The radio setup has an opt-in path for channel 100 at VHT80 with center
segment 106. This path requires `option deco_dfs '1'` on `radio1`.
It checks that the PHY reports ES/ETSI, radar detection on all four
20 MHz subchannels, and 80 MHz radar detection support. A failed
preflight leaves the existing BSS running. A passing preflight asks
hostapd to use 802.11h. The existing channels 36–48 remain the defaults.

The kitchen hardware currently exposes Realtek DFS status, but its
`iw` output does not advertise the required nl80211 radar flags.
The experimental path is therefore unavailable on that firmware. A
vendor-specific path would need separate RF validation before use.
