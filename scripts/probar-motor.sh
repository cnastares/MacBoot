#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
base=$PWD/motor
bin=$base/bin
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp"
"$bin/qemu-system-x86_64" --version
"$bin/qemu-system-x86_64" -device help >"$tmp/devices"
grep '"reims-graphics-pci"' "$tmp/devices"
"$bin/qemu-system-x86_64" -device reims-graphics-pci,help >"$tmp/reims"
"$bin/qemu-img" create -q -f qcow2 "$tmp/test.qcow2" 64M
"$bin/qemu-img" check "$tmp/test.qcow2"
"$bin/reims-util" --help >"$tmp/util"
grep -q offline-installer "$tmp/util"
"$bin/reims-ctl" gpus
scripts/prueba-uefi.sh ../MacBoot-0.13.iso --anidada --motor "$base" --cpu "${1:-1}"
