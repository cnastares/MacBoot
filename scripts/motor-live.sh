mkdir -p "$t/guest"/{bin,sys,proc,dev,etc,run,tmp,lib/modules} "$r/guest"
cp /usr/bin/busybox "$t/guest/bin/"
install scripts/guest-init "$t/guest/init"
install scripts/lease "$t/guest/bin/lease"
for m in kernel/net/core/failover kernel/drivers/net/net_failover kernel/drivers/net/virtio_net; do
 zstd -dc "$k/$m.ko.zst" >"$t/guest/lib/modules/$(basename "$m").ko"
done
(cd "$t/guest"; find . -print0 |cpio --null -o --owner=0:0 -H newc |gzip -1 >"$r/guest/init.gz")
cp "$k/vmlinuz" "$r/guest/"
cp -r motor/bios "$r/"
for exe in motor/bin/*; do
 install -s "$exe" "$r/bin/"
 ldd "$exe" | awk '{for(i=1;i<=NF;i++) if ($i ~ /^\//) print $i}'|while read -r lib; do install -D "$lib" "$r$lib"; done
done
install scripts/volumen "$r/bin/volumen"
install scripts/anidada "$r/bin/anidada"
echo 'invitado:x:1101:1101::/run/invitado:/bin/sh' >> "$r/etc/passwd"
echo 'invitado:x:1101:' >> "$r/etc/group"
