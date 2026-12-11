#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Read the kitchen-style X1500 V1 5 GHz interface and Realtek DFS status.
set -eu

iface=wlan0
driver_status=/proc/net/rtk_wifi6/$iface

command -v iw >/dev/null || { echo 'iw is required' >&2; exit 1; }
phy_index=$(iw dev "$iface" info | awk '$1 == "wiphy" { print $2 }')
case "$phy_index" in
    ''|*[!0-9]*) echo "Cannot identify the PHY for $iface" >&2; exit 1 ;;
esac
phy="phy$phy_index"

printf 'Regulatory domains:\n'
iw reg get
printf '\n5 GHz channels and DFS properties advertised for %s:\n' "$phy"
iw phy "$phy" info | awk '
    /\* [0-9]+ MHz/ { show = ($2 >= 5000 && $2 < 5925) }
    show && (/\* [0-9]+ MHz/ || /DFS state|DFS CAC time/) { print }
'

printf '\nRealtek DFS interfaces:\n'
for capability in mib_dfs dfs_regions dfs_cac_time csa_trigger; do
    if [ -e "$driver_status/$capability" ]; then
        printf '%s: present\n' "$capability"
    else
        printf '%s: absent\n' "$capability"
    fi
done
if [ -r "$driver_status/mib_dfs" ]; then
    cat "$driver_status/mib_dfs"
fi
