# Se ejecuta durante la construcción. Solo se copian archivos de distribución.
mkdir -p "$r"/{run,root,var/lib/bluetooth,usr/{lib,share},etc/dbus-1/{system.d,session.d},dev/shm}
ln -s /run "$r/var/run"
ln -s /bin "$r/usr/bin"
printf 'root:x:0:0:root:/root:/bin/sh\nmessagebus:x:100:100::/run/dbus:/bin/false\n' > "$r/etc/passwd"
printf 'root:x:0:\nmessagebus:x:100:\nbluetooth:x:101:\nnetdev:x:102:\naudio:x:103:\n' > "$r/etc/group"
for tool in dbus-daemon dbus-uuidgen dbus-send bluetoothd bluetoothctl wpa_supplicant wpa_cli pipewire wireplumber wpctl pw-cli; do
 cp -L "$(command -v "$tool")" "$r/bin/$tool"
done
libdir=/usr/lib/x86_64-linux-gnu
for path in /usr/share/{wireplumber,pipewire,alsa/alsa.conf,dbus-1/{system.conf,session.conf,system.d/{bluetooth,wpa_supplicant}.conf}} "$libdir"/{pipewire-0.3,wireplumber-0.5,spa-0.2/{alsa,audioconvert,audiomixer,bluez5,control,support}}; do
 cp -a --parents "$path" "$r/"
done
source scripts/graphics.sh
find "$r/usr/lib" "$r/bin" -type f \( -name '*.so*' -o -perm /111 \) ! -name grafico -print0 | xargs -0 ldd |awk '{for (i=1;i<=NF;i++) if ($i ~ /^\// && $i !~ /:$/) print $i}' | sort -u |while read -r lib; do case "$lib" in /usr/*|/lib*/*) install -D "$lib" "$r$lib";; *) install -D "$lib" "$r$libdir/$(basename "$lib")";; esac; done
