"""Assemble an OpenWrt userspace around the verified X1500 kernel and modules."""
from pathlib import Path
import hashlib,json,os,re,secrets,shutil,stat,subprocess

WORK=Path(os.environ.get('DECO_WORKDIR','/work'))

def unit_mac(name):
    value=os.environ.get(name,'').lower()
    if not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',value) or int(value[:2],16)&1:
        raise SystemExit('Set '+name+' to the target device unicast MAC address')
    return value
lan_mac=unit_mac('DECO_LAN_MAC')
radio2_mac=unit_mac('DECO_2G_MAC')
radio5_mac=unit_mac('DECO_5G_MAC')
if len({lan_mac,radio2_mac,radio5_mac})!=3:
    raise SystemExit('Supply three distinct factory MAC addresses')
BUILD=Path('/build')
ROOT=BUILD/os.environ.get('DECO_ROOT_NAME','x1500-openwrt-rootfs')
BUILD_LABEL='deco-x1500-openwrt-24.10.8'
VENDOR=Path(os.environ.get('DECO_VENDOR_ROOT','/vendor/original'))
IB=BUILD/'openwrt-imagebuilder-24.10.8-ath79-generic.Linux-x86_64'
SDK=BUILD/'openwrt-sdk-24.10.8-ath79-generic_gcc-13.3.0_musl.Linux-x86_64'
BASE=IB/'build_dir/target-mips_24kc_musl/root-ath79'
if ROOT.exists():
    raise SystemExit('Assembly tree already exists. Review it before replacing it.')
shutil.copytree(BASE,ROOT,symlinks=True)
for relative in ['lib/modules','lib/firmware','etc/modules.d','etc/modules-boot.d','etc/board.d','etc/dropbear']:
    path=ROOT/relative
    if path.exists():shutil.rmtree(path)
    path.mkdir(parents=True,exist_ok=True)
for relative in ['lib/preinit/02_sysinfo_fixup','lib/preinit/10_fix_eth_mac.sh','etc/uci-defaults/30_uboot-envtools','etc/hotplug.d/ieee80211/10-wifi-detect','lib/wifi/mac80211.sh']:
    (ROOT/relative).unlink(missing_ok=True)
shutil.copytree(WORK/'files',ROOT,dirs_exist_ok=True,symlinks=True)
tuning_source=WORK/'scripts/deco-performance.init'
tuning_service=ROOT/'etc/init.d/deco-performance'
shutil.copyfile(tuning_source,tuning_service)
tuning_service.chmod(0o755)
if os.environ.get('DECO_ENABLE_QUEUE_TUNING')=='1':
    (ROOT/'etc/rc.d/S99deco-performance').symlink_to('../init.d/deco-performance')
network=ROOT/'etc/config/network'
network.write_text(network.read_text().replace('__LAN_MAC__',lan_mac))
for relative in ['tp_data/manu_data','tp_data/user_data','etc/crontabs','lib/modules/4.4.140','usr/lib/deco/conf','opt/deco-vendor/bin','opt/deco-vendor/lib','usr/share/deco-port']:
    (ROOT/relative).mkdir(parents=True,exist_ok=True)
(ROOT/'etc/dropbear').chmod(0o700)
console=ROOT/'dev/console'
if not console.exists():
    os.mknod(console,stat.S_IFCHR|0o600,os.makedev(5,1))

# Only original matching modules and RF tables are installed.
shutil.copytree(VENDOR/'etc_ro/conf',ROOT/'usr/lib/deco/conf',dirs_exist_ok=True,symlinks=True)
(ROOT/'etc/conf').symlink_to('../usr/lib/deco/conf')
module_manifest={}
for module in ['compat','cfg80211','ther_ctrl','rtl8192cd','rtk_wifi6']:
    path=ROOT/'usr/lib/deco/conf'/(module+'.ko')
    data=path.read_bytes()
    if b'vermagic=4.4.140 SMP mod_unload MIPS32_R2 32BIT ' not in data:
        raise SystemExit('Unexpected kernel ABI for '+module)
    module_manifest[module]=hashlib.sha256(data).hexdigest()
shutil.copy2(VENDOR/'lib/wifi/cal_data_list',ROOT/'lib/wifi/cal_data_list')

helpers={'hostapd':'bin/hostapd','ther_control':'bin/ther_control','diag':'bin/diag','iwpriv':'bin/iwpriv','nvrammanager':'usr/bin/nvrammanager',
         'ubiattach':'sbin/ubiattach','ubidetach':'sbin/ubidetach','ubinfo':'sbin/ubinfo','ubiformat':'sbin/ubiformat','fw_printenv':'usr/sbin/fw_printenv','fw_setenv':'usr/sbin/fw_setenv'}
needed=set()
for name,relative in helpers.items():
    src=VENDOR/relative
    # Vendor symlinks are relative for these helpers.
    src=src.resolve()
    shutil.copy2(src,ROOT/'opt/deco-vendor/bin'/name)
    output=subprocess.check_output(['readelf','-d',str(src)],text=True)
    needed.update(re.findall(r'Shared library: \[([^\]]+)\]',output))
needed.add('ld-uClibc.so.0')
copied=set()
while needed:
    name=needed.pop()
    if name in copied:continue
    choices=[VENDOR/'lib'/name,VENDOR/'usr/lib'/name]
    src=next((p for p in choices if p.exists()),None)
    if src is None:raise SystemExit('Missing vendor dependency '+name)
    resolved=src.resolve()
    shutil.copy2(resolved,ROOT/'opt/deco-vendor/lib'/name)
    copied.add(name)
    output=subprocess.check_output(['readelf','-d',str(resolved)],text=True)
    needed.update(re.findall(r'Shared library: \[([^\]]+)\]',output))
(ROOT/'lib/ld-uClibc.so.0').symlink_to('../opt/deco-vendor/lib/ld-uClibc.so.0')
wrapper=ROOT/'sbin/deco-vendor'
wrapper.write_text(wrapper.read_text().replace('diag|iwpriv|nvrammanager)', 'diag|iwpriv|nvrammanager|ubiattach|ubidetach|ubinfo|ubiformat|ther_control|fw_printenv|fw_setenv)'))
for name in ['ubiattach','ubidetach','ubinfo','ubiformat']:
    path=ROOT/'sbin'/name
    path.unlink(missing_ok=True)
    path.write_text('#!/bin/sh\nexec /sbin/deco-vendor '+name+' "$@"\n');path.chmod(0o755)

for name in ['fw_printenv','fw_setenv']:
    for directory in ['sbin','usr/sbin']:
        path=ROOT/directory/name
        path.unlink(missing_ok=True)
        path.write_text('#!/bin/sh\nexec /sbin/deco-vendor '+name+' "$@"\n');path.chmod(0o755)

package_dir=next((SDK/'build_dir/target-mips_24kc_musl/hostapd-wpad-full-openssl').glob('*/.pkgdir/wpad-openssl'))
wpad=package_dir/'usr/sbin/wpad'
if b'Realtek association-response offload' not in wpad.read_bytes():
    raise SystemExit('Patched association callback is absent from wpad')
shutil.copy2(wpad,ROOT/'usr/sbin/wpad')
for name in ['hostapd','wpa_supplicant']:
    dest=ROOT/'usr/sbin'/name
    dest.unlink(missing_ok=True);dest.symlink_to('wpad')

netifd=next((SDK/'build_dir/target-mips_24kc_musl').glob('netifd-*/.pkgdir/netifd/sbin/netifd'))
shutil.copy2(netifd,ROOT/'sbin/netifd')

private=WORK/'private';private.mkdir(mode=0o700,exist_ok=True);private.chmod(0o700)
credentials=private/'credentials.json'
if credentials.exists():
    auth=json.loads(credentials.read_text())
else:
    auth={'admin_user':'root','admin_password':secrets.token_urlsafe(18),'wifi_ssid':'OpenWrt-X1500','wifi_password':secrets.token_urlsafe(15)}
    credentials.write_text(json.dumps(auth,indent=2));credentials.chmod(0o600)
password_hash=subprocess.check_output(['openssl','passwd','-6','-stdin'],input=(auth['admin_password']+'\n').encode()).decode().strip()
shadow=ROOT/'etc/shadow'
lines=shadow.read_text().splitlines()
lines=[('root:'+password_hash+':20600:0:99999:7:::') if line.startswith('root:') else line for line in lines]
shadow.write_text('\n'.join(lines)+'\n');shadow.chmod(0o600)
wireless=[]
for radio,band,phy,ifname,channel,htmode,mac in [
 ('radio0','2g','phy0','wlan1',6,'HT20',radio2_mac),
 ('radio1','5g','phy1','wlan0',36,'HE80',radio5_mac)]:
    wireless.append(f'''config wifi-device '{radio}'
\toption type 'mac80211'
\toption phy '{phy}'
\toption band '{band}'
\toption channel '{channel}'
\toption htmode '{htmode}'
\toption country 'ES'
\toption disabled '1'

config wifi-iface 'ap_{band}'
\toption device '{radio}'
\toption mode 'ap'
\toption ifname '{ifname}'
\toption network 'lan'
\toption macaddr '{mac}'
\toption ssid '{auth['wifi_ssid']}'
\toption encryption 'psk2+ccmp'
\toption key '{auth['wifi_password']}'
\toption ieee80211k '1'
\toption bss_transition '1'
\toption ieee80211r '0'
''')
(ROOT/'etc/config/wireless').write_text('\n'.join(wireless));(ROOT/'etc/config/wireless').chmod(0o600)
# The ath79 profile supplied only architecture-compatible packages.
# Publish the actual board identity and omit its unrelated kernel feed.
release=ROOT/'etc/openwrt_release'
release.write_text(release.read_text().replace("DISTRIB_TARGET='ath79/generic'","DISTRIB_TARGET='deco-x1500/vendor-kernel'"))
os_release=ROOT/'usr/lib/os-release'
text=os_release.read_text().replace('OPENWRT_BOARD="ath79/generic"','OPENWRT_BOARD="deco-x1500/vendor-kernel"').replace('OPENWRT_DEVICE_MANUFACTURER="OpenWrt"','OPENWRT_DEVICE_MANUFACTURER="TP-Link"').replace('OPENWRT_DEVICE_PRODUCT="Generic"','OPENWRT_DEVICE_PRODUCT="Deco X1500"').replace('OPENWRT_DEVICE_REVISION="v0"','OPENWRT_DEVICE_REVISION="V1"')
os_release.write_text(text)
feeds=ROOT/'etc/opkg/distfeeds.conf'
feeds.write_text(''.join(line for line in feeds.read_text().splitlines(keepends=True) if '/targets/ath79/' not in line))
status=ROOT/'usr/lib/opkg/status'
blocks=status.read_text().split('\n\n')
status.write_text('\n\n'.join(b for b in blocks if not re.match(r'Package: (kernel\n|kmod-)',b))+'\n')
board={'model':{'id':'tplink,deco-x1500-v1','name':'TP-Link Deco X1500 V1'},'network':{'lan':{'ports':['eth1','eth2'],'protocol':'dhcp'}}}
(ROOT/'etc/board.json').write_text(json.dumps(board,indent=2))
build_hash=hashlib.sha256(Path(__file__).read_bytes())
for path in sorted((WORK/'files').rglob('*')):
    if path.is_file():
        build_hash.update(str(path.relative_to(WORK/'files')).encode())
        build_hash.update(path.read_bytes())
build_hash.update(tuning_service.read_bytes())
build_hash.update(str((ROOT/'etc/rc.d/S99deco-performance').is_symlink()).encode())
build_hash.update(wpad.read_bytes())
build_hash.update(netifd.read_bytes())
(ROOT/'usr/share/deco-port/build-id').write_text(build_hash.hexdigest()[:16]+'\n')
manifest={'build':BUILD_LABEL,'kernel':'4.4.140 vendor','userspace':'OpenWrt24.10.8','unit_mac':lan_mac.upper(),'radios_initially_disabled':True,'vendor_helpers':helpers,'vendor_libraries':sorted(copied),'module_sha256':module_manifest,'wpad_sha256':hashlib.sha256(wpad.read_bytes()).hexdigest(),'netifd_sha256':hashlib.sha256(netifd.read_bytes()).hexdigest(),'netifd_patch_sha256':hashlib.sha256((WORK/'patches/902-netifd-vendor-bridge-vlan-compat.patch').read_bytes()).hexdigest(),'rescue_address':'192.168.0.10','hardware_validation':'pending'}
(ROOT/'usr/share/deco-port/build.json').write_text(json.dumps(manifest,indent=2))
(WORK/'assembly-manifest.json').write_text(json.dumps(manifest,indent=2))
for start,name in [(9,'deco-boottrace'),(12,'deco-board'),(18,'deco-hostapd-compat'),(99,'deco-thermal'),(19,'wpad')]:
    link=ROOT/'etc/rc.d'/f'S{start:02d}{name}'
    link.unlink(missing_ok=True);link.symlink_to('../init.d/'+name)
for path in (ROOT/'etc/rc.d').glob('*firewall'):
    path.unlink(missing_ok=True)
for path in (ROOT/'etc/rc.d').glob('*radius'):
    path.unlink()
print('OpenWrt X1500 filesystem assembled with patched wpad and isolated vendor helpers.')
