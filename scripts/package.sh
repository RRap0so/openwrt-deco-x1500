#!/bin/bash
set -euo pipefail
ROOT=/build/${DECO_ROOT_NAME:-x1500-openwrt-rootfs}
OUT=/work/out
mkdir -p "$OUT"
chmod 700 "$OUT"
KERNEL=${DECO_KERNEL_IMAGE:?Set DECO_KERNEL_IMAGE to the matching extracted vendor kernel volume}
ksize=$(stat -c %s "$KERNEL")
kvol=$((((ksize + 126975) / 126976) * 126976))
mksquashfs "$ROOT" "$OUT/rootfs.squashfs" -noappend -comp xz -b 262144 -processors 2 -no-xattrs -all-root -no-progress
size=$(stat -c %s "$OUT/rootfs.squashfs")
lebs=$(((size + 126975) / 126976))
[ "$lebs" -le 282 ]
cat > "$OUT/ubinize.cfg" <<EOF
[kernel]
mode=ubi
image=$KERNEL
vol_id=0
vol_size=$kvol
vol_type=static
vol_name=kernel

[rootfs]
mode=ubi
image=$OUT/rootfs.squashfs
vol_id=1
vol_size=$((lebs * 126976))
vol_type=static
vol_name=rootfs
EOF
ubinize -o "$OUT/deco-x1500-v1-openwrt-25.12.6.ubi" -p 128KiB -m 2048 -s 2048 -O 2048 "$OUT/ubinize.cfg"
[ "$(stat -c %s "$OUT/deco-x1500-v1-openwrt-25.12.6.ubi")" -le 44040192 ]
chmod 600 "$OUT/rootfs.squashfs" "$OUT/deco-x1500-v1-openwrt-25.12.6.ubi"
sha256sum "$OUT/deco-x1500-v1-openwrt-25.12.6.ubi" "$OUT/rootfs.squashfs" > "$OUT/SHA256SUMS"
printf 'OpenWrt prototype packaged.\n'
