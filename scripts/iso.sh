#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
dest=$(realpath "$1")
arch=$(realpath "$2")
v=7.3.11-arch1-2
k="$arch/lib/modules/$v"
test -f "$k/vmlinuz"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
r=$t/root
mkdir -p "$r"/{bin,dev,sys,proc,etc,tmp,lib/firmware/mediatek,lib/modules/"$v"} "$t/iso/boot/grub"
cp "$k/vmlinuz" "$t/iso/boot/"
cp "$k"/modules.{builtin,builtin.modinfo,order} "$r/lib/modules/$v/"
for m in bochs atkbd i8042 psmouse virtio_input xhci_pci usbhid hid_generic hid_logitech_hidpp kvm_amd kvm_intel virtio_net mt7921e algif_skcipher algif_hash cmac ccm hci_vhci k10temp amdgpu btusb btintel btrtl bnep rfcomm uhid mac80211_hwsim snd_hda_intel snd_hda_codec_alc269 snd_usb_audio battery ac button; do
 modprobe -C /dev/null --show-depends -d "$arch" -S "$v" "$m" | awk '/^insmod/{print $2}'
done | sort -u | while read -r path; do
 install -D -m644 "$path" "$r/lib/modules/$v/${path#*modules/$v/}"
done
depmod -b "$r" "$v"
cp /usr/lib/firmware/mediatek/*7961*.zst "$r/lib/firmware/mediatek/"
for exe in ./macboot /usr/sbin/modprobe /usr/bin/btmgmt /usr/sbin/iw; do
 cp -L "$exe" "$r/bin/"
 ldd "$exe" | awk '{for(i=1;i<=NF;i++) if ($i ~ /^\//) print $i}'|while read -r lib; do install -D "$lib" "$r$lib"; done
done
python3 scripts/pantallas.py "$r/gui"
cc -O2 -Wno-deprecated-declarations scripts/ui.c -lcrypto -o "$r/bin/ui"
source scripts/servicios.sh
ln -s bin "$r/sbin"
source scripts/motor-live.sh
cp /usr/bin/busybox "$r/bin/"
touch "$r/etc/macboot-live"
install scripts/init "$r/init"
install scripts/live-services "$r/bin/live-services"
install scripts/conexion "$r/bin/conexion"
for file in wifi red-lab lease instalador; do install "scripts/$file" "$r/bin/$file"; done
(cd "$r"; find . -print0 |cpio --null -o --owner=0:0 -H newc |gzip -1 > "$t/iso/boot/ram.gz")
cat >"$t/iso/boot/grub/grub.cfg" <<'CFG'
set timeout=2
menuentry "MacBoot 0.23 - RAM diagnostics" {
 linux /boot/vmlinuz quiet console=ttyS0,115200 console=tty0
 initrd /boot/ram.gz
}
CFG
grub-mkrescue -d /usr/lib/grub/x86_64-efi -o "$dest" "$t/iso"
