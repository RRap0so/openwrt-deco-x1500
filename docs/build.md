# Build the Deco X1500 V1 image locally

This recipe targets the EU Deco X1500 V1 with the kernel and vendor
components from firmware **1.4.0 Build 20251222 Rel. 45343**. The build kit
uses OpenWrt 24.10.8 userspace. That release has reached end of support.
The published recipe derives from the hardware-tested port. A fresh
end-to-end run of this packaged recipe has yet to be verified.

## Prepare the vendor inputs

Obtain the matching vendor image or a backup from your own device. Prepare
a local directory containing the extracted vendor SquashFS tree as
`original/` and the matching static UBI kernel volume as `kernel.bin`.
For a raw UBI partition backup, use the `ubireader_extract_images` command
from UBI Reader and `unsquashfs` from SquashFS Tools:

```sh
ubireader_extract_images -o ./extracted /path/to/your-matching-ubi-partition.bin
find ./extracted -type f -print
mkdir -p ./vendor
cp /path/from-output/to/kernel-volume ./vendor/kernel.bin
unsquashfs -d ./vendor/original /path/from-output/to/rootfs-volume
```

Select the extracted volumes named `kernel` and `rootfs`. The inputs must
come from the same matching firmware build. A vendor web upgrade file may
have its own container format and is not interchangeable with a raw UBI
partition backup. The root filesystem needs the matching `etc_ro/conf`
directory, radio tables, and helpers listed in `scripts/assemble.py`.

## Build with Docker

Run these commands from the repository root. Supply the factory MAC
addresses for the target device. The vendor directory is mounted read-only.

```sh
docker build --platform linux/amd64 -t deco-x1500-builder .
docker volume create deco-x1500-build-24-10

docker run --rm --platform linux/amd64 \
  --mount "type=bind,src=$PWD,dst=/work" \
  --mount "type=bind,src=$PWD/vendor,dst=/vendor,readonly" \
  --mount type=volume,src=deco-x1500-build-24-10,dst=/build \
  -e DECO_LAN_MAC='<factory LAN MAC>' \
  -e DECO_2G_MAC='<factory 2.4 GHz MAC>' \
  -e DECO_5G_MAC='<factory 5 GHz MAC>' \
  -e DECO_KERNEL_IMAGE=/vendor/kernel.bin \
  deco-x1500-builder ./scripts/build-firmware.sh
```

On an Arm host using Docker's amd64 emulation, add
`-e DECO_EMULATED_SDK=1` before the image name if the SDK compiler wrappers
fail to launch. To build the optional 2.4 GHz Fast Transition authentication
patch, add `-e DECO_2G_FT_PATCH=1` and use a fresh build volume.

The build downloads the pinned OpenWrt ImageBuilder and SDK, checks their
SHA-256 sums, prepares hostapd and netifd, and packages the local inputs.
The device-specific UBI image, SquashFS and checksums are in `out/`. Check
them with `sha256sum -c out/SHA256SUMS` inside the build container. Credentials
are generated in `private/credentials.json`. Both radios start disabled.
Keep the generated files private. For installation limits and recovery,
see the [README](../README.md#installation-and-recovery).

## Build the vendor-source Ethernet experiment

TP-Link's X10/W4500/X1500 GPL bundle has its own build system. To try the
experimental NAPI budget patch, keep a separate copy of the GPL bundle,
set these paths, and follow its README for any toolchain prerequisites:

```sh
PORT="$PWD"
GPL=/path/to/your/X10_W4500_X1500_GPL-copy
PATCH="$PORT/patches/experimental/realtek-ethernet-napi-budget.patch"

patch --dry-run -d "$GPL/rtl8198/linux-4.4.x" -p1 < "$PATCH"
patch -d "$GPL/rtl8198/linux-4.4.x" -p1 < "$PATCH"
make -C "$GPL/build" V=s
```

The patch applies to the published source tree. We have not verified a
complete patched vendor build or that its output can replace the kernel
in the tested firmware.
