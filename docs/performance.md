# Packet processing tuning

The RTL8198D has two physical CPU cores and four logical CPUs. On the tested EU X1500 V1, Ethernet receive interrupts run on CPU1. Realtek's Wi-Fi fast-forward path can call the Wi-Fi transmit driver directly on that CPU, bypassing normal Linux receive packet steering (RPS).

The optional startup service makes two changes:

- Dispatch WLAN0 transmit processing to logical CPU3, on the second physical core.
- Increase `net.core.netdev_max_backlog` from 1000 to 2000 packets per CPU input queue.

This pipelines receive and transmit processing. It does not parallelize every driver operation or guarantee gigabit throughput. WLAN0 was verified as the 5 GHz radio using `/proc/fc/sw_dump/wlan_devmap`; confirm that mapping before applying to another build. The vendor control must exist in the running kernel.

## Install on an existing AP

Copy `scripts/deco-performance.init` to `/tmp/deco-performance.init` on the AP, then run over SSH:

```sh
cat /proc/fc/sw_dump/wlan_devmap
cat /proc/fc/ctrl/smp_dispatch_wifi_tx
cat /proc/sys/net/core/netdev_max_backlog
cp /tmp/deco-performance.init /etc/init.d/deco-performance
chmod 755 /etc/init.d/deco-performance
/etc/init.d/deco-performance enable
/etc/init.d/deco-performance start
```

Record the original values first. This port persists `/etc`, including the service and its startup link. The service runs at startup priority 99 and waits up to 30 seconds for the vendor dispatch control. Installation and direct execution were verified; a reboot with this new service has not yet been tested. It is not enabled automatically by the image assembly recipes.

Verify the active values:

```sh
cat /proc/fc/ctrl/smp_dispatch_wifi_tx
cat /proc/sys/net/core/netdev_max_backlog
```

WLAN0 should report `Mode: 1 (IPI dispatch) cpu:3`, and backlog should report `2000`. Radio driver reloads may reset vendor settings; rerun the service if needed.

## Measurements

Laptop Ookla CLI tests through one Ethernet-backed AP, using the same internet test server. These are individual runs, not controlled laboratory benchmarks. Measurements came from the working AP's later Wi-Fi 6 configuration; the published base Wi-Fi overlay still describes its earlier tested VHT80 configuration.

With backlog unchanged at 1000:

| Setting | Download Mbps | Upload Mbps | Peak aggregate CPU busy | Loaded download latency, IQM ms |
| --- | ---: | ---: | ---: | ---: |
| Original transmit dispatch | 656 | 768 | 89% | 192 |
| WLAN0 transmit on CPU3 | 696 | 716 | 76% | 260 |
| Original restored | 684 | 760 | 91% | 223 |

CPU peaks span download and upload and do not occur simultaneously. They demonstrate a changed workload distribution, not reduced CPU cost per packet. Backlog drops in these runs were 26, 2331 and 452 respectively; dispatch alone did not eliminate drops.

With CPU3 transmit dispatch held enabled:

| Backlog | Download Mbps | Upload Mbps | Backlog drops | Loaded download latency, IQM ms |
| --- | ---: | ---: | ---: | ---: |
| 1000 | 706 | 700 | 531 | 290 |
| 2000 | 745 | 688 | 0 | 186 |
| 1000 restored | 494 | 660 | 0 | 223 |

The 531 drops were attributed to Ethernet interface `eth2` and CPU2. The larger-queue run had zero softnet backlog drops, although the bridge interface's separate receive-drop counter increased by one. Variation in the restored run limits causal conclusions. More buffering can increase latency under sustained congestion; it does not add CPU capacity.

A separate three-minute TV-streaming trial with CPU3 dispatch and backlog 1000 completed two load tests at 687/650 Mbps download. The TV stayed smooth, with 85/85 ping replies, 6.7 ms average and 52 ms maximum RTT. There were 85 CPU2 backlog drops in one brief burst. That TV trial predates the queue increase; long-term stability with both settings is still being observed.

## Roll back

For the tested original settings:

```sh
/etc/init.d/deco-performance disable
rm /etc/init.d/deco-performance
echo 'wlan 0 mode 0 cpu 3' > /proc/fc/ctrl/smp_dispatch_wifi_tx
echo 1000 > /proc/sys/net/core/netdev_max_backlog
```

If your recorded original values differ, restore those instead.
