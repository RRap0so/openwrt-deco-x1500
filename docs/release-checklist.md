# Release checklist

The project target is an Ethernet-backed access point for the EU Deco X1500 V1.

| Area | Current status | Release work |
| --- | --- | --- |
| Local build | A source-only build guide and Docker environment are available. | Verify a clean build from scratch with documented inputs and record their hashes. |
| OpenWrt 25.12 | The base userspace builds on the experiment branch. | Verify patched SDK packages, boot, Ethernet forwarding, LuCI, and both radios. |
| Boot and recovery | The port has booted on two units using the vendor kernel and dual firmware slots. | Validate installation, configuration migration and recovery from a failed boot on the exact hardware revision. |
| 5 GHz DFS | Vendor DFS status is exposed. The experimental hostapd path checks for advertised radar support. | Verify channel availability checks, radar-triggered channel changes, non-occupancy enforcement and regulatory behavior in a controlled RF setup. |
| Wi-Fi 6 and roaming | HE80 has run on the test units. The public baseline uses VHT80. The optional 2.4 GHz FT patch has been built and installed. | Bring HE80 into the documented build and verify roaming across both bands with multiple clients. |
| Queue tuning | An optional service and measurements are published. | Verify persistence across reboot and radio reloads, and measure latency and drops under repeatable load. |
| Hardware support | The build reuses the matching vendor kernel, drivers and calibration. | Rebuild from source and validate Ethernet, NAND, thermal control and radios before describing the port as a native OpenWrt target. |

Router mode, wireless mesh, VLAN-aware bridging and additional hardware
revisions are outside the current access-point release target. Each would
need its own implementation and hardware tests.
