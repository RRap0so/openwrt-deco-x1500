#!/bin/sh
# Operate the existing vendor interfaces through hostapd.
. /lib/netifd/netifd-wireless.sh
init_wireless_driver "$@"
drv_mac80211_init_device_config() {
	config_add_string phy path country band hwmode htmode
	config_add_int channel
	config_add_boolean disabled
}
drv_mac80211_init_iface_config() {
	config_add_string ifname macaddr ssid key encryption
	config_add_boolean ieee80211r ieee80211k bss_transition disabled
}
drv_mac80211_init_vlan_config() { return 0; }
drv_mac80211_init_station_config() { return 0; }
drv_mac80211_cleanup() { return 0; }
deco_report_vif() {
	local section="$1" ifname
	json_select config
	json_get_vars ifname
	json_select ..
	[ -e "/sys/class/net/$ifname" ] || return 0
	wireless_add_vif "$section" "$ifname"
}
drv_mac80211_setup() {
	/sbin/deco-wifi start "$1" || { wireless_setup_failed HOSTAPD_START_FAILED; return 1; }
	for_each_interface ap deco_report_vif
	wireless_set_up
}
drv_mac80211_teardown() { /sbin/deco-wifi stop "$1"; }
add_driver mac80211
