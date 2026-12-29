#!/bin/bash
# Genera una entrada opcional en la salida estándar. Ejecutar desde Ubuntu.
set -eu
iso=$(realpath "${1:?Ruta a la ISO}")
[[ -f "$iso" && "$iso" =~ ^/[a-zA-Z0-9_./-]+$ ]] || exit 1
[[ $(findmnt -no TARGET -T "$iso") == / ]] || exit 1
[[ $(findmnt -no FSTYPE -T "$iso") == ext4 ]] || exit 1
uuid=$(findmnt -no UUID -T "$iso")
[[ $uuid =~ ^[0-9a-fA-F-]{36}$ ]] || exit 1
cat <<CFG
menuentry 'MacBoot 0.12 RAM' --id macboot-lab {
 search --no-floppy --fs-uuid --set=mb $uuid
 loopback live (\$mb)$iso
 linux (live)/boot/vmlinuz quiet console=ttyS0,115200 console=tty0
 initrd (live)/boot/ram.gz
}
CFG
