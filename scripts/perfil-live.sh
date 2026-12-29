#!/usr/bin/env bash
# Genera un árbol de trabajo nuevo. No instala paquetes ni escribe medios.
set -euo pipefail
base=${ARCHISO_BASE:-/usr/share/archiso/configs/releng}
dest=${1:?Indique un directorio nuevo}
bin=${2:?Indique el ejecutable macboot para x86_64}
[[ -f "$base/profiledef.sh" && -f "$base/packages.x86_64" && -d "$base/airootfs" && -x "$bin" ]] || { echo 'Falta el perfil releng o el binario' >&2; exit 1; }
mkdir -- "$dest"
cp -a "$base/." "$dest/"
root="$dest/airootfs"
wants="$root/etc/systemd/system/multi-user.target.wants"
mkdir -p "$wants"
install -Dm755 "$bin" "$root/usr/local/bin/macboot"
for pkg in linux-firmware bluez bluez-utils networkmanager pipewire pipewire-pulse wireplumber vulkan-tools pciutils usbutils libinput; do
  grep -Fxq "$pkg" "$dest/packages.x86_64" || printf '%s\n' "$pkg" >> "$dest/packages.x86_64"
done
# Solo en el perfil copiado. Evitar dos gestores de red en el Live.
find "$root/etc/systemd/system" -type l \( -name 'iwd.service' -o -name 'systemd-networkd*' -o -name 'dbus-org.freedesktop.network1.service' \) -delete
for unit in NetworkManager bluetooth; do
  ln -sfn "/usr/lib/systemd/system/$unit.service" "$wants/$unit.service"
done
echo "Perfil de diagnóstico generado en $dest. Falta validar con mkarchiso."
