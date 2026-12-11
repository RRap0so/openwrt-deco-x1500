"""Adapt the Realtek association-response callback to OpenWrt 24.10 hostapd."""
from pathlib import Path
import difflib

sdk=Path('/build/openwrt-sdk-24.10.8-ath79-generic_gcc-13.3.0_musl.Linux-x86_64')
source=next((sdk/'build_dir/target-mips_24kc_musl/hostapd-wpad-full-openssl').glob('*/src/drivers/driver_nl80211.c'))
original=source.read_text()
function='''/* Realtek's AP SME delegates association replies to hostapd. */
static int nl80211_realtek_sta_assoc(void *priv, const u8 *own_addr,
                                   const u8 *addr, int reassoc, u16 status,
                                   const u8 *ie, size_t len)
{
	struct i802_bss *bss = priv;
	struct ieee80211_mgmt *mgmt;
	size_t frame_len = IEEE80211_HDRLEN + sizeof(mgmt->u.assoc_resp) + len;
	u8 *frame = os_zalloc(frame_len);
	int result;

	if (!frame)
		return -1;
	mgmt = (struct ieee80211_mgmt *) frame;
	mgmt->frame_control = reassoc ?
		IEEE80211_FC(WLAN_FC_TYPE_MGMT, WLAN_FC_STYPE_REASSOC_RESP) :
		IEEE80211_FC(WLAN_FC_TYPE_MGMT, WLAN_FC_STYPE_ASSOC_RESP);
	os_memcpy(mgmt->da, addr, ETH_ALEN);
	os_memcpy(mgmt->sa, own_addr, ETH_ALEN);
	os_memcpy(mgmt->bssid, own_addr, ETH_ALEN);
	mgmt->u.assoc_resp.status_code = host_to_le16(status);
	if (ie && len)
		os_memcpy(mgmt->u.assoc_resp.variable, ie, len);
	wpa_printf(MSG_INFO, "nl80211: Realtek association-response offload");
	result = wpa_driver_nl80211_send_mlme(bss, frame, frame_len,
			0, 0, 0, 0, 0, NULL, 0, 0, -1);
	os_free(frame);
	return result;
}

'''
anchor='const struct wpa_driver_ops wpa_driver_nl80211_ops = {'
if original.count(anchor)!=1 or '\t.sta_assoc =' in original:
    raise SystemExit('Unexpected upstream association callback layout')
modified=original.replace(anchor,function+anchor)
modified=modified.replace('\t.sta_add = wpa_driver_nl80211_sta_add,','\t.sta_add = wpa_driver_nl80211_sta_add,\n\t.sta_assoc = nl80211_realtek_sta_assoc,')
if modified.count('.sta_assoc = nl80211_realtek_sta_assoc')!=1:
    raise SystemExit('Association callback insertion failed')
patch=''.join(difflib.unified_diff(original.splitlines(True),modified.splitlines(True),fromfile='a/src/drivers/driver_nl80211.c',tofile='b/src/drivers/driver_nl80211.c'))
header='From: Deco X1500 port\nSubject: nl80211: reply to Realtek AP SME association indications\n\nAdapted from the vendor/reference MR1500X association-response callback.\nThe 24.10 hostapd send_mlme API additionally takes a link ID.\nUse -1 for this non-MLO hardware.\n\n'
out=sdk/'package/feeds/base/hostapd/patches/901-realtek-assoc-response.patch'
out.parent.mkdir(exist_ok=True)
out.write_text(header+patch)
print(out)
