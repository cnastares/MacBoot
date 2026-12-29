# MacBoot 0.24 · Preparar disco desde el instalador (300 GB)

Repositorio: https://github.com/cnastares/MacBoot · Descargas y artefactos: https://github.com/cnastares/MacBoot/releases

El modo normal conserva la prueba en RAM. El comprobador de persistencia añade un volumen virtual separado que permanece entre apagados de MacBoot. La imagen sigue siendo experimental.

Consultar docs en orden numérico. El ejecutable x86-64 se compiló en Ubuntu. Para reproducir con Rust edición 2024 desde este directorio, sin sudo, ejecutar

```sh
cargo test --locked --offline
cargo build --release --locked --offline
./target/release/macboot doctor
```

También se incluye ./macboot doctor ya compilado. Código 2 indica revisiones pendientes, 64 significa uso incorrecto y 0 solo acredita las comprobaciones locales. El informe abre y cierra KVM y udmabuf sin escribir datos ni crear máquinas. Consulta BlueZ con bluetoothctl en la sesión activa. No empareja dispositivos.

En un entorno Arch de desarrollo con archiso instalado, compilar allí el binario y ejecutar scripts/perfil-live.sh perfil-nuevo ./target/release/macboot. El destino debe ser nuevo. El script prepara una copia de releng para diagnóstico. No crea una ISO, no configura inicio gráfico y no debe usarse como sistema permanente. Los servicios de usuario requieren una sesión activa.

## Histórico · ISO 0.2 de diagnóstico personal

Arranca en RAM, sin montaje de discos locales, sin macOS y sin acceso a emparejamientos de Ubuntu. Usar teclado interno, número y Enter. 1 repite diagnóstico, 2 consulta radio, 3 muestra mensajes de controladores, 4 apaga, 5 reinicia. No incluye red configurada, sesión de audio, NVIDIA ni BlueZ en modo servicio. UEFI x86-64 sin firma Secure Boot. No es un instalador.

El comprobador actual requiere la ISO 0.4. Para construir se usaron Ubuntu 26.04, BusyBox estático, kmod, cpio, gzip, mtools, xorriso, grub-efi, iw, btmgmt y firmware MediaTek local. El paquete Arch linux-7.3.11.arch1-2-x86_64.pkg.tar.zst se cotejó con SHA-256 a26197d0d41e819ac89554e80f9383137c5e7e8441145ac5bd81e28d14beec82 de core.db del mismo espejo, sin verificar firma independiente. En directorio nuevo extraer el paquete, crear enlace lib hacia usr/lib y ejecutar depmod -b RUTA 7.3.11-arch1-2. Tras recompilar y copiar macboot a la raíz del proyecto, ejecutar scripts/iso.sh /ruta/nueva.iso RUTA usando rutas absolutas. La imagen combina kernel Arch y utilidades Ubuntu, sin depender de archiso. No redistribuir sin revisar licencias de componentes y fuentes.

## ISO 0.3 de diagnóstico en RAM

Se conservan los números 1–5 del menú anterior. La opción 6 muestra el estado de PipeWire y la batería si existe. La opción 7 ensaya una radio 802.11 simulada y un nodo estéreo virtual en una VM sin radio. No reproduce sonido. No se guarda ningún cambio al apagar. La consola se controla con el teclado integrado.

Los servicios del medio de laboratorio se inician como root. No utilizar como entorno permanente. Se omite el asistente de emparejamiento para proteger los canales actuales del portátil. No se importa ninguna contraseña de Wi-Fi ni clave de BlueZ. La respuesta de un servicio no certifica su conexión al hardware. Sin servicio udev completo puede faltar enumeración automática de audio. El gestor de cámara no se incluye.

Para la prueba UEFI sin discos desde este directorio ejecutar

```sh
scripts/prueba-uefi.sh ../MacBoot-0.4.iso
```

La compilación de 0.3 añade dbus-daemon, dbus-send, dbus-uuidgen, bluez, wpasupplicant, pipewire, libspa-0.2-bluetooth y wireplumber de Ubuntu x86-64. El script servicios.sh se carga desde iso.sh. Usa las rutas multiarch de Ubuntu. El kernel y los requisitos de arranque son los mismos de 0.2.

## Revisión 0.3.1 del comprobador

Se mantiene la ISO 0.3 sin cambios. Se requiere Python 3, QEMU x86-64 con KVM, OVMF y lectura del registro del kernel. El programa usa VirtIO Block en modo de solo lectura y desactiva SATA del chipset Q35 virtual. Crea una copia temporal de las variables UEFI por ciclo. No expone discos físicos ni interfaces de red.

Para repetir tres ciclos por configuración desde el directorio del proyecto

```bash
scripts/prueba-uefi.sh ../MacBoot-0.4.iso --cpu 2 --ciclos 3 &&
scripts/prueba-uefi.sh ../MacBoot-0.4.iso --cpu 1 --ciclos 3
```

Se comprueban el menú, los cuatro servicios, las dos simulaciones, el apagado y los mensajes de fallo de QEMU en el kernel. Si falla el inicio se detiene la serie. El registro se filtra por programa y tiempo, por lo que podría detectar otro QEMU ejecutado simultáneamente. Las pruebas del filtro se ejecutan con python3 -B scripts/test_uefi.py.

## Diagnóstico gráfico 0.4

Desde Ubuntu ejecutar ./vkcheck como usuario normal. El programa crea una cola gráfica Vulkan en cada dispositivo, rellena 64 KiB con un patrón y comprueba cada palabra desde la CPU. El indicador external_memory_fd describe la extensión anunciada, sin probar intercambio real de memoria. El resultado llvmpipe corresponde a la CPU.

La opción 8 de la ISO comprueba Vulkan por software con llvmpipe y 12 cuadros de vkcube sobre Wayland en Cage sin pantalla física. El compositor usa Pixman. Se omite Xwayland a propósito y su aviso es esperable. La opción 9 intenta cargar amdgpu y ejecutar la prueba de transferencia sobre RADV. Es experimental y puede cambiar el modo de pantalla. La imagen no incorpora el módulo NVIDIA, el motor macOS ni una sesión de escritorio.

Para recompilar, además de los requisitos anteriores se necesitan cabeceras Vulkan, libvulkan.so.1, Mesa con RADV y llvmpipe, firmware AMD, cage, wlroots y vulkan-tools. Compilar desde la raíz del proyecto con

```sh
cc -O2 -Wall src/vkcheck.c -l:libvulkan.so.1 -o vkcheck
cargo build --release --locked --offline
cp target/release/macboot .
```

En la compilación local VK_PREFIX apunta al directorio usr extraído de los paquetes de Ubuntu. Si las herramientas ya están instaladas, el valor por defecto es /usr. El script de construcción toma los controladores Mesa del sistema anfitrión.

## Prueba de integración 0.6

Colocar la ISO MacBoot-0.6.iso junto a la carpeta MacBoot. Desde esa carpeta, en un anfitrión con KVM anidado disponible, ejecutar scripts/probar-motor.sh 2. Requiere 3 GiB para la VM exterior, OVMF y los prerrequisitos indicados en motor/LEEME.md. El script usa QMP para ensayar las opciones 7, 8 y 0. No conecta discos del equipo.

La opción 0 usa una cuenta temporal sin privilegios con acceso a KVM dentro de la ISO. Crea un QCOW2 de 64 MiB en /run/invitado. Cada ejecución reinicia esa prueba desde cero. El invitado de 512 MiB valida el identificador y tamaño del disco virtual antes de escribir el marcador. El segundo arranque debe leerlo y qemu-img debe comprobar la integridad. Ninguna contraseña ni vínculo de Bluetooth se importa desde Ubuntu.

No utilizar el init del invitado como sistema independiente. Está diseñado únicamente para el disco virtual desechable de esta prueba. El medio es experimental, no instala un sistema ni contiene macOS.

## 0.7 · Ensayo de persistencia

Extraer el ZIP dejando la carpeta MacBoot junto a MacBoot-0.11.iso. Desde la carpeta MacBoot se ejecuta sin sudo

```sh
python3 -B scripts/persistencia.py ./laboratorio.raw
```

Requiere los componentes de la prueba 0.6 y e2fsprogs. Usar una ruta nueva en un directorio propio. El script crea un archivo de 128 MiB con ext4 y un identificador de laboratorio. Solo se debe reutilizar un archivo creado por este ensayo. No usar imágenes externas ni dispositivos físicos. En la primera sesión se escribe un marcador en un QCOW2 de 64 MiB dentro de ext4. Al apagar se comprueba el volumen con e2fsck en modo de solo lectura. La segunda sesión abre el mismo disco y lee el marcador sin volver a crearlo. Al repetir con un archivo existente se esperan dos lecturas. El archivo queda disponible para la siguiente prueba.

El perfil macboot lab reserva al menos 1024 MiB disponibles antes de asignar al Linux mínimo entre 512 y 1024 MiB, en pasos de 128 MiB. Selecciona una o dos vCPU. El plan de memoria previsto para macOS sigue separado. Esta ISO no arranca macOS ni instala el gestor de arranque.

## 0.8 · Radios y energía

En Ubuntu ejecutar ./macboot portatil sin sudo para consultar sensores y perfiles conocidos. En la ISO, usar el teclado interno y pulsar la tecla correspondiente seguida de Enter.

| Tecla | Acción |
|---|---|
| p | Batería, alimentación, sensores disponibles, bloqueos de radio y dispositivos conocidos por BlueZ en esta sesión. El valor 0 indica que no hay bloqueo. |
| b | Abrir bluetoothctl. Usar show o devices Connected para consultar estado y quit para salir. Las operaciones de emparejamiento manual pueden invalidar el canal de Ubuntu. |
| w | Solicitar un escaneo de redes a la interfaz Wi-Fi detectada. Los resultados quedan en la pantalla local. No configura credenciales ni DHCP. |
| 7 | Simulación restringida al banco QEMU identificado y sin radio detectada. No disponible en el arranque físico. |

La ISO arranca sin las claves Bluetooth de Ubuntu. La configuración de BlueZ limita la reconexión después de perder el enlace a cinco intentos en perfiles compatibles. No garantiza reconexión HID ni persistencia de claves después de apagar el medio. El archivo de persistencia del invitado no almacena emparejamientos.

Para probar el motor, colocar MacBoot-0.11.iso al lado de la carpeta MacBoot y ejecutar scripts/probar-motor.sh 2 desde esa carpeta. La compilación incorpora btvirt del paquete bluez-test-tools en VK_PREFIX/bin. El comprobador QMP configura una serie DMI de laboratorio. La opción p solo lee sensores, sin modificar ventiladores ni límites térmicos.

## 0.9 · Wi-Fi WPA2 y DHCP de sesión

La opción c del menú solicita el nombre de la red y la clave WPA2 Personal con el teclado interno. Derivado el PSK, se escribe /run/wifi.conf (permisos 600, umask 077), se aplica con wpa_supplicant y se pide un lease DHCP con udhcpc y /bin/lease. La configuración y la dirección viven solo en RAM; al apagar se pierden. La opción w mantiene el escaneo de solo lectura.

El banco aislado simula un punto de acceso con mac80211_hwsim, hostapd 2.11, udhcpd y wpa_supplicant dentro de la VM de laboratorio; la red 192.0.2.0/24 es TEST-NET-1 y no se encamina a Internet. No se usa la MediaTek física ni credenciales reales. La prueba completa pasa en dos vCPU con WPA2 y DHCP (192.0.2.14); ver docs/wifi-09.txt. La conexión con un AP físico, la reconexión, la gestión persistente de credenciales y la red del invitado siguen pendientes.

Corrección de 0.9: wpa_passphrase de Ubuntu 26.04 no acepta la frase por entrada estándar cuando no hay terminal; se pasa como argumento. Durante esa llamada la frase es visible en la lista de procesos de la VM, que solo ejecuta root en este medio de laboratorio.

## 0.10 · Red NAT del invitado

El Linux invitado de laboratorio arranca ahora con una NIC VirtIO conectada a la red de usuario de QEMU (slirp). El init del invitado carga failover, net_failover y virtio_net, pide DHCP por eth0 (10.0.2.15/24, pasarela 10.0.2.2) y comprueba el acceso descargando una marca desde un servidor HTTP temporal del anfitrión en 10.0.2.2:8080. La prueba anidada exige DHCP_INVITADO_OK y NAT_OK en cada arranque; ver docs/nat-10.txt. La persistencia de 0.7 se repitió con esta ISO durante dos ciclos; ver docs/persistencia-10.txt.

Cambios: motor-live.sh añade los módulos de red descomprimidos y /bin/lease al initramfs del invitado; guest-init levanta loopback, configura la red y espera la ruta por defecto antes de la descarga; anidada levanta un httpd efímero en 127.0.0.1 y añade la NIC al QEMU interno; init levanta loopback en MacBoot. Los primeros ensayos fallaron porque loopback estaba caído (httpd no podía bindear 127.0.0.1) y porque wget podía ejecutarse antes de que el lease instalara la ruta; se corrigió levantando lo y esperando la ruta por defecto.

El banco no tiene salida a Internet (QEMU exterior con -net none) y 10.0.2.0/24 es interna de slirp. Esto valida el camino DHCP/NAT del invitado, no la navegación sobre la Wi-Fi física, el DNS ni la convivencia con Bluetooth y ratón.

## 0.11 · Instalador interactivo

La opción i del menú abre el asistente de instalación. Es una interfaz de consola guiada, sin opciones de comando para el usuario final, pensada para pedir solo lo imprescindible:

1. Conexión Wi-Fi: muestra las redes visibles, pide elegir una y solicita la contraseña WPA2 oculta.
2. Repositorio de macOS: consulta el manifiesto, muestra versión, arquitectura y tamaño.
3. Cuenta: pide usuario y contraseña dos veces. Valida formato (minúsculas, números, guion o guion bajo, no root) y longitud (8–64).
4. Configuración: propone RAM y vCPU recomendados; si se rechaza, pide valores validados (512–10240 MiB, 1–vCPU disponibles, dejando 512 MiB libres).
5. Confirmación e instalación: muestra un resumen, formatea el destino como ext2, descarga y verifica el paquete, guarda la configuración con hash salado de la contraseña (nunca en claro), crea la marca de instalación y comprueba la integridad.

Cada fallo (opción inválida, clave errónea, DHCP, repositorio, destino ausente, descarga, SHA-256, formato, montaje, escritura o desmontaje) muestra un mensaje claro y ofrece reintentar, volver a la red o salir. Al cancelar no se modifica el destino.

En el banco de laboratorio (serie DMI MBTEST080 sin radio física), el asistente activa /bin/lab-ap: crea un AP simulado MacBootLab con WPA2, DHCP 192.0.2.10–15 con pasarela y DNS 192.0.2.1, y un servidor HTTP en 192.0.2.1:8080 con un manifiesto y un paquete sintético de 256 KiB. El destino debe ser un disco virtual con serie MBTARGET11; el instalador no acepta discos físicos. El paquete de laboratorio no es macOS real y el volumen instalado aún no arranca por sí solo. Ver docs/instalador-11.txt.

No hay TLS ni firma de Apple en el banco; el hash salado de la contraseña es un prototipo y no sustituye un KDF de producción. El repositorio real, el particionado/EFI/GRUB y el arranque desde el disco instalado quedan pendientes.

## Demostración en vídeo (0.11)

Grabación real del flujo completo en QEMU/KVM con OVMF, sin discos físicos: arranque, asistente, red Wi-Fi simulada, descarga verificada, instalación en disco virtual y vuelta al menú.

![Demo del instalador MacBoot 0.11](docs/demo-instalador-11.gif)

- Vídeo MP4 (34 s, 305 KB): docs/demo-instalador-11.mp4
- GIF para portada (231 KB): docs/demo-instalador-11.gif
- Capturas PNG por paso: docs/capturas-instalador-11/
- Transcripción serial: docs/demo-instalador-11.log
- Script de grabación reproducible para el anfitrión (no forma parte de la ISO): scripts/demo-instalador.py

Para repetir la grabación desde este directorio:

```sh
python3 -B scripts/demo-instalador.py \
  --video ../demo-instalador-11.mp4 \
  --gif ../demo-instalador-11.gif \
  --capturas ../capturas-instalador-11 \
  --salida ../demo-instalador-11.log
```

El asistente pesa 16 KB y funciona con BusyBox sh ya incluido en la imagen; no añade intérpretes ni servicios. La ISO completa ocupa unos 200 MiB, dominada por kernel, módulos, motor QEMU y firmware. El script de demostración usa Python y ffmpeg solo en el equipo anfitrión para automatizar QEMU y montar el vídeo. El resultado no incluye contraseñas en claro.

## 0.9 · Red

Pulsar w y Enter para explorar redes. Pulsar c y Enter para introducir nombre y clave WPA2 Personal con CCMP. La clave se introduce oculta y la configuración se guarda en RAM durante la sesión. El cliente solicita IPv4 por DHCP. El laboratorio utiliza hostapd extraído en VK_PREFIX/sbin y dos radios simuladas. La red de prueba es local. Falta verificar la conexión física y la salida a Internet.

## 0.12 · Ensayo del asistente

La tecla i requiere la máquina de laboratorio identificada por MBTEST080 y el destino de ensayo MBTARGET11. El asistente solo acepta el archivo ficticio de 256 KiB con versión, arquitectura, tamaño, nombre y huella fijados en la imagen. El transporte HTTP está limitado al ensayo con datos ficticios. El identificador DMI sirve para seleccionar el modo de laboratorio y cualquiera que controle el hipervisor puede reproducirlo. Usar únicamente datos inventados.

Para reproducir el ensayo ejecutar python3 -B scripts/prueba-instalador.py con la ISO al lado de la carpeta MacBoot. La marca INSTALADO identifica el fin de la simulación. El invitado probado es Linux.

scripts/menu-grub.sh ../MacBoot-0.13.iso imprime una entrada experimental de GRUB para una ISO en la raíz ext4 de Ubuntu. La entrada arranca el diagnóstico RAM. El script únicamente genera texto y conserva la elección predeterminada. Pendientes de prueba el inicio desde disco del portátil, la recuperación de Ubuntu, los periféricos físicos y la presentación gráfica de macOS.

## 0.13 · Recorrido posterior al ensayo

En el banco virtual usar i para empezar y datos ficticios. Al terminar, 1 comprueba la marca, la versión de la configuración y el archivo de laboratorio en modo de solo lectura. 2 vuelve al inicio. Desde el inicio, a repite la comprobación y 4 apaga. La tecla Enter abre los diagnósticos avanzados. La opción a utiliza el disco de laboratorio conectado. El comprobador automático elimina el disco temporal al finalizar.

Consultar docs/04-flujos.md para ver las pantallas previstas, los puntos de recuperación y las pruebas pendientes. El menú por teclado es un prototipo.

## 0.14 – 0.20 · Paquete real de Apple y pantallas gráficas

- **0.14 – 0.16:** se descargó `InstallAssistant.pkg` de macOS Tahoe 26.7.5 desde el CDN de Apple (18 389 700 804 bytes) y se comprobó su catálogo XAR y sus cinco componentes con `verificar19.py`. La ISO añadió selección de red (Wi-Fi física, conexión de Ubuntu o Wi-Fi virtual de laboratorio) antes de la descarga. La descarga seguía haciéndose desde Ubuntu y el paquete se conectaba a la VM como disco de solo lectura.
- **0.17 – 0.18:** selección por teclado en menús: flechas o Tab para mover, número/X/Espacio para marcar `[X]`, Enter para confirmar, Esc volver y Q salir. Se muestran instrucciones en pantalla y se pagina de seis en seis.
- **0.19:** prototipo de asistente gráfico en Tkinter ejecutado en Ubuntu (`asistente19.py`, fuera de la ISO), con estética similar al asistente de macOS y botones con ratón o Tab/Enter. El botón Finalizar cerraba la ventana de forma normal, pero el recorrido terminaba ahí.
- **0.20:** las pantallas gráficas se integraron en la propia ISO: `pantallas.py` genera imágenes de 800×600 a partir de Lato y `panel.c` las dibuja en `/dev/fb0`; la verificación se realiza sobre el dispositivo de bloque de Apple en solo lectura enlazado como `MBAPPLE14`, usando las huellas SHA-1 del catálogo de Apple. La descarga y el progreso se comunican desde Ubuntu por el segundo puerto serie.

## 0.21 · Correcciones y verificación

- Corregido `conexion`: `wpa_passphrase` recibe la frase como argumento (la tubería sin terminal devolvía un PSK vacío) y el Wi-Fi virtual arranca `wpa_supplicant` con `/run/wifi.conf`, el mismo archivo que recarga `reconfigure`.
- Corregido el glifo `✓` ausente en Lato: las pantallas dibujan ahora la marca de verificación como trazo vectorial; se regeneraron las pantallas.
- Implementada la opción `a` (Verificar paquete) del menú: busca el medio `MBAPPLE14`, ejecuta la verificación gráfica sin pedir red y, si no está conectado, muestra la pantalla de error.
- Lectura robusta del puerto serie de estado mediante un lector en segundo plano que escribe en `/run/serie`; se eliminó la pérdida de mensajes como `DY` al abrir y cerrar `ttyS1`.
- `scripts/tahoe-26.7.5.manifest` permite construir la ISO y las pantallas sin tener los 18 GB del paquete en el árbol de compilación.
- Pruebas en QEMU/KVM con OVMF y pantalla framebuffer:
  - flujo completo (`probar21.py`): red de Ubuntu, medio Apple en solo lectura, pantalla Listo → Verificar → OK → Siguiente, cierre limpio y verificación de las 6 huellas SHA-1 del paquete real de 18,39 GB;
  - Wi-Fi virtual (`probar21-wifi.py`): AP MacBootLab, WPA2 y DHCP correctos;
  - verificación directa (`probar21-revisar.py`): opción `a` con el medio ya conectado.
  Ver `docs/ensayo-21.txt` y `docs/capturas-instalador-21/`.

**Límites actuales:** la descarga sigue dependiendo de Ubuntu y de un enlace de estado por serie; la ISO no descarga todavía desde su propia Wi-Fi. El paso 4 (crear un medio de arranque a partir de `InstallAssistant.pkg`) y el arranque/instalación de macOS en la VM no están implementados. El paquete de Apple no se distribuye en la ISO ni en el ZIP y su uso está sujeto a la licencia de Apple en hardware Apple. La compilación de las pantallas requiere Pillow, Lato y OpenSSL en el anfitrión; el resultado en la ISO es ligero (unas imágenes de 1,92 MB y un binario C pequeño).

## 0.22 · Asistente interactivo (teclado y ratón)

Las pantallas estáticas de 0.20/0.21 se sustituyeron por un asistente interactivo propio (`scripts/ui.c`, ~30 KB compilado) que dibuja en `/dev/fb0` y lee eventos de teclado y puntero por `evdev` (módulos `psmouse` y `virtio_input`). Se eliminaron `panel.c` y `paso20`.

- **Controles:** `Tab`, flechas o `Shift+Tab` mueven el foco; `Enter` o `Espacio` activan el botón enfocado; `Esc` vuelve; el ratón o touchpad mueve el cursor, resalta el botón bajo el puntero y hace clic con el botón primario. El foco se dibuja con un marco azul y el cursor con flecha blanca con borde negro.
- **Pasos:** `Descarga` (barra y porcentaje en vivo, botones Volver y Apagar), `Listo` (Verificar paquete / Volver), `Verificando` (barra y porcentaje, botón Cancelar/Esc), `OK` (Continuar / Volver), `Error` (Reintentar / Volver), `Siguiente` (Finalizar / Verificar de nuevo), `Descarga interrumpida` (Reintentar / Volver) y `Conecta el paquete` para la opción `a` sin medio.
- **Progreso:** la lectura del segundo puerto serie se hace con un lector en segundo plano que escribe `/run/serie`; el UI la consume sin bloquearse. La verificación del paquete Apple es incremental (bloques de 16 MiB) pero conserva la comprobación del catálogo XAR y los cinco componentes SHA-1; tarda ~20 s en el banco.
- **Correcciones de la revisión:** el cierre de `ttyS1` desde el UI bloqueaba el proceso (se eliminó el descriptor persistente); el tablet absoluto reutiliza su última coordenada entre ejecuciones del UI; `Esc` y los botones vuelven al paso anterior; `a` ejecuta `ui revisar` con pantalla específica si falta el medio.
- **Pruebas QEMU/KVM:**
  - `probar22.py`: flujo completo con foco por Tab/flechas, resaltado con ratón, clic en Volver (vuelve a red), clic en Verificar, cancelación con Esc y nueva verificación del paquete real de 18,39 GB, OK → Siguiente → Finalizar.
  - `probar22-errores.py`: error de descarga y medio inválido, con Reintentar/Volver por ratón y regreso a la red.
  - `probar22-wifi.py`: Wi-Fi virtual `MacBootLab` con WPA2/DHCP.
  - `probar22-revisar.py`: opción `a` con el medio ya conectado y capturas reales del framebuffer.
  Ver `docs/ensayo-22.txt` y `docs/capturas-instalador-22/`.

Sigue pendiente el paso real de crear el medio de arranque e instalar macOS; la descarga aún depende de Ubuntu y del enlace de estado por serie. La licencia de Apple en hardware no Apple continúa siendo un bloqueo legal.

## 0.23 · Menú gráfico y selección sencilla

- **Menú principal gráfico:** se eliminó el menú de texto de `init` (al pulsar flechas mostraba secuencias `^[[B`). `/bin/ui menu` dibuja una pantalla con los botones **Instalar macOS**, **Verificar paquete de Apple** y **Apagar**. Se usa con flechas/Tab + Enter/Espacio o con el ratón (hover y clic). Al volver de un flujo se regresa a este menú; no hay que escribir letras.
- **Consola de red más clara:** `conexion` muestra la fila enfocada con fondo azul y `>`. Flechas arriba/abajo o Tab mueven el foco; **Enter elige la opción resaltada y el número 1–9 elige directamente**, sin marcar `[X]` ni confirmar dos veces. Esc vuelve y Q sale. Se limpia el búfer de la consola al entrar para descartar restos de teclas usadas en la pantalla gráfica.
- **Pruebas 0.23 en QEMU/KVM:** `probar23.py` (menú gráfico con flechas y ratón, clic en Instalar, red con flecha + Enter, flujo interactivo completo y clic en Apagar), `probar23-errores.py` (descarga interrumpida y medio inválido), `probar23-wifi.py` (Wi-Fi virtual con número 3 y clave) y `probar23-revisar.py` (opción Verificar paquete). Ver `docs/ensayo-23.txt` y `docs/capturas-instalador-23/`.

El paso de red sigue siendo una pantalla de texto con teclado (sin ratón); pasarlo también al framebuffer es el siguiente trabajo de interfaz. La descarga continúa dependiendo de Ubuntu y el arranque/instalación de macOS sigue pendiente.

## 0.24 · Preparar disco desde el instalador

- **Nuevo botón «Preparar disco» en el menú principal:** el menú gráfico pasa a cuatro botones (Instalar macOS, Verificar paquete de Apple, Preparar disco y Apagar) y `init` lanza `/bin/ui disco`.
- **Pantallas gráficas nuevas:** confirmación con la explicación de lo que se va a hacer (Cancelar / Preparar disco), progreso con barra y porcentaje, «Disco preparado» con Volver al inicio y «No se pudo preparar el disco» con Reintentar / Volver. Todas se manejan con ratón o flechas/Tab + Enter/Espacio; Esc vuelve cuando hay botones.
- **Preparación automática y segura (`scripts/preparar-disco`):** localiza el disco interno GPT con la partición ext4 más grande no montada (ignora discos extraíbles y la ISO), rechaza discos sin GPT o que ya tengan una partición `MACBOOT`, calcula el tamaño mínimo con `resize2fs -P`, reserva 2 GiB de margen y recorta hasta 300 GiB del final de Ubuntu. Ejecuta `e2fsck -f -y`, reduce ext4, encoge la partición con `sgdisk` conservando GUID, nombre y tipo, amplía/ajusta ext4, crea la partición siguiente `MACBOOT` y la formatea ext4 con `mke2fs` real incluido en la ISO. Nunca toca discos externos, EFI ni particiones montadas.
- **Corrección de pantalla:** la primera interfaz de cada arranque quedaba oculta porque el framebuffer seguía en modo texto VGA. `ui.c` fuerza ahora un modeset (`FBIOPUT_VSCREENINFO` con `FB_ACTIVATE_FORCE`) y escribe con `mmap`, por lo que el menú y el asistente se ven desde el primer paso.
- **Pruebas QEMU/KVM:** `probar24-disco.py` con un disco virtual GPT de 4 GiB (ESP + ext4 con 40 MB de datos): el menú abre, se pulsa Preparar disco, se confirma, la barra avanza y al terminar Ubuntu queda en 2220 MiB, se crea `MACBOOT` ext4 de 1811 MiB (etiqueta y superbloque ext4 verificados) y se vuelve al menú para apagar. `probar24-error.py`: Cancelar regresa al menú y, sin disco interno válido, aparece la pantalla de error y Volver regresa al menú. Ver `docs/ensayo-24.txt` y `docs/capturas-instalador-24/`.

Capturas de la 0.24:

![Menú principal 0.24](docs/capturas-instalador-24/00-menu-principal.png)

![Preparar disco](docs/capturas-instalador-24/01-preparar-disco.png)

![Progreso de preparación](docs/capturas-instalador-24/02-progreso.png)

![Disco preparado](docs/capturas-instalador-24/03-disco-preparado.png)

![Error al preparar disco](docs/capturas-instalador-24/04-error.png)

El recorte es adaptativo: en el disco virtual de 4 GiB se recorta lo máximo posible dejando 2 GiB de margen; en el portátil (476 GiB con ~390 GiB libres) el objetivo es liberar 300 GB. La operación sobre el NVMe real del portátil debe hacerse arrancando la ISO 0.24 desde USB y usando este botón; no se ha ejecutado todavía sobre el disco físico.

## Instalación real de macOS Tahoe en QEMU (29 dic 2026)

Además del ensayo del ISO, se creó y arrancó una **VM real de macOS Tahoe 26** en QEMU usando las herramientas `reims-util` y `reims-ctl` que ya incluye `motor/bin/`:

1. Se obtuvo la imagen de recuperación oficial con `reims-util online-installer tahoe -o /tmp/vmtest` (917 MB, `macOS-Tahoe-online-installer.dmg`).
2. Se convirtió a imagen raw con `dmg2img` (el `qemu-img` de `motor/bin` y el del sistema no traen el driver `dmg`).
3. Se creó la VM con `reims-ctl create mbmac --installer /tmp/vmtest/macOS-Tahoe-online-installer.img --cpus 4 --memory 8G --disk-size 80G --graphics vmware-svga --network true`: OpenCore 1.0.8, OVMF, SMBIOS iMac20,1, disco QCOW2 de 80 GB y red NAT.
4. El comando generado se adaptó al QEMU del sistema (10.2.1, con `-display gtk`) quitando `speed/width` de `pcie-root-port`, `smbios type=17` y `input-streams` de `virtio-sound-pci`; el QEMU de `motor/bin` es 11.1 sin backend GTK.
5. La VM arrancó por UEFI/OpenCore hasta **macOS Recovery** y abrió **Utilidad de Discos** correctamente.

Capturas del arranque real:

![Arranque de macOS Tahoe en QEMU](docs/capturas-instalador-23/04-macos-recovery-boot.png)

![macOS Recovery](docs/capturas-instalador-23/05-macos-recovery.png)

![Utilidad de Discos](docs/capturas-instalador-23/06-utilidad-discos.png)

En la captura de Utilidad de Discos aparecen dos `QEMU HARDDISK Media` (disco de 80 GB y OpenCore) y `disk2s1` de 2,53 GB (instalador); el disco de 80 GB es el que se debe borrar como APFS antes de «Reinstall macOS Tahoe». **La instalación de macOS en ese disco quedó pendiente en el momento de cerrar la VM.**

Notas:
- El host tiene kernel 7.0; `reims-vgpu` exige ≥7.2, por lo que esta VM usa **VMware SVGA sin aceleración Metal** (gráficos por software).
- Para ahorrar disco se borraron después `Tahoe/InstallAssistant.pkg`, `Tahoe/medio.raw`, la imagen temporal de recuperación y los artefactos antiguos; se pueden regenerar con `reims-util`.
- Apple solo licencia macOS en hardware Apple; esta VM sobre Ryzen es no soportada/no licenciada por Apple.
