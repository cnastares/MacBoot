#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
img=work/testdisk24.raw
rm -f "$img" "$img.fs" /tmp/testdisk24-file.img
mkdir -p /tmp/testdisk24-files
head -c 40M /dev/urandom > /tmp/testdisk24-files/datos.bin
printf 'MacBoot prueba de disco\n' > /tmp/testdisk24-files/leeme.txt
truncate -s 4G "$img"
parted --script "$img" mklabel gpt mkpart ESP fat32 1MiB 65MiB set 1 esp on mkpart ubuntu ext4 65MiB 100%
read -r start size units <<<"$(parted --script "$img" unit s print | awk '$1=="2"{print $2,$4,$5}')"
start=${start%s}; size=${size%s}
echo "p2 start=$start size=$size"
# sistema ext4 del tamano exacto de la particion, con datos de prueba
size_4k=$((size*512/4096))
mke2fs -q -t ext4 -b 4096 -L ubuntu -d /tmp/testdisk24-files -F "$img.fs" "$size_4k"
dd if="$img.fs" of="$img" bs=512 seek="$start" conv=notrunc,sparse status=none
rm -f "$img.fs"
sgdisk -p "$img" | tail -8
blkid -p "$img" 2>/dev/null || true
