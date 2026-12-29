# MacBoot · Diseño técnico

## Ruta de arranque

UEFI → medio Arch Linux x86-64 → systemd en modo texto → sesión local sin privilegios → Cage → ventana SDL3 de reims-vgpu → escritorio invitado. Una segunda consola queda disponible para diagnóstico. El prototipo usa consola manual antes de automatizar la sesión. En la instalación final, GRUB conservará Ubuntu y una entrada de rescate. El menú no dependerá de BlueZ.

La alternativa de arrancar otra instalación completa de GNOME consume recursos que aquí se reservan a la VM. Se omiten la tienda de aplicaciones, el compositor de ventanas individuales y WebKit de WSML. Cage debe presentar una única ventana. Verificar el comportamiento de captura y liberación del teclado antes del arranque desatendido.

## Componentes y fronteras

| Capa | Responsabilidad | Fallo previsto |
|---|---|---|
| macboot en Rust | Consultar sysfs, procfs, servicios y BlueZ. Calcular un presupuesto. Separar diagnóstico de arranque. | Datos ausentes se comunican como pendientes. Un cálculo válido no certifica compatibilidad. |
| Linux mínimo | Firmware MediaTek, KVM, udmabuf, DRM, gestión térmica, energía y sesiones de usuario | Sin consola de recuperación disponible se cancela el inicio automático. |
| Gráficos | Probar primero salida en Vega y render Vulkan NVIDIA. Comparar ambas rutas con una GPU. | Si hay pantalla negra, salir a consola y guardar el error sin cambiar el kernel de Ubuntu. |
| Virtualización | QEMU modificado por reims-vgpu, reims-ctl y disco QCOW2 exclusivo | Bloquear segunda instancia. Solicitar apagado y esperar confirmación de salida antes de cerrar Linux. |
| Comunicaciones | NetworkManager gestiona la radio. NAT para el invitado. BlueZ entrega eventos mediante libinput y SDL3. PipeWire y WirePlumber enrutan audio. | Reconectar en el anfitrión. No retirar la radio al usuario para entregarla al invitado. |

## Datos y memoria

Leer MemTotal y MemAvailable en KiB. Tomar el menor entre 10 GiB y la parte entera en GiB del menor de ambos valores menos 4 GiB. Reservar al menos dos hilos lógicos y redondear hacia abajo a pares con máximo de ocho. Por debajo de dos vCPU o cinco GiB no proponer inicio. Volver a medir justo antes de iniciar. Mantener preasignación según el motor. No contar swap como RAM ni asumir ballooning.

Guardar en el futuro la configuración en /etc/macboot y discos en un volumen persistente separado del sistema Live. La ISO solo contiene software redistribuible. Bloquear el disco por VM. Crear instantáneas en frío antes de actualizar y ensayar restauración en una copia. No montar en escritura el volumen de Ubuntu desde la VM.

## Bluetooth y recuperación

El estado de BlueZ reside en el anfitrión. El medio Live comienza sin secretos. No emparejar en el mismo canal de un dispositivo de Ubuntu durante la primera prueba. Un canal alternativo es una opción si el periférico lo admite. Antes de una migración persistente hay que validar identidad del controlador, versiones de BlueZ, protección y recuperación de las claves. Evitar escrituras simultáneas. Emparejar de nuevo con el mismo adaptador puede invalidar la asociación anterior.

Secuencia de producción prevista. Diagnóstico → preparación de radio y sesión → comprobación del disco → inicio → comprobación de vídeo y entrada → uso → apagado confirmado. Ante una caída volver a consola sin reinicio en bucle. Un periférico apagado se distingue de un controlador ausente. Permitir reconexión y control mediante teclado interno.

## Base revisada

[WSM-Linux 6527195](https://github.com/akitaonrails/WSM-Linux/tree/6527195) fija [reims-vgpu 8a470a3](https://github.com/steelbrain/reims-vgpu/tree/8a470a3874669f2a0e245f84462f22b402f65881) en su script de compilación. Se conserva el umbral Linux 7.2 del aprovisionador. El perfil de pruebas no sustituye el QEMU personalizado por el de la distribución. Consultar [licencias de Apple](https://www.apple.com/legal/sla/) antes del despliegue.

## Variación para el banco de diagnóstico 0.3

La imagen RAM utiliza BusyBox y wpa_supplicant para probar la radio sin cargar el escritorio ni credenciales. El menú y los procesos de laboratorio se ejecutan como root dentro de la imagen. El diseño de producción con usuario limitado y NetworkManager sigue pendiente. La captura de arranque corresponde a dos vCPU. El comprobador por defecto usa una vCPU después de observar demoras intermitentes de OVMF con dos. La CPU virtual del banco de pruebas no limita la futura asignación al invitado macOS.

## Revisión 0.3.1 · almacenamiento en el banco UEFI

Durante las pruebas anteriores Ubuntu registró dos SIGSEGV de QEMU 10.2.1. Apport vinculó la ejecución de las 01:28:27 a la ISO 0.3 con dos vCPU. La traza contenía ide_transfer_start_norecurse e ide_atapi_cmd_reply_end. Ambas caídas coincidieron con intentos de detener sesiones atascadas. No se aisló el origen del bloqueo ni se confirmó un defecto concreto de QEMU.

La ISO híbrida incluye partición de sistema EFI. Se conecta como dispositivo de bloques VirtIO de solo lectura, con prioridad de arranque y SATA desactivado en la máquina virtual. Se conserva el kernel y el contenido de la imagen. En condiciones normales se solicita el apagado con la opción 4 y se comprueba el código de salida del proceso. Si se agota el tiempo se solicita terminación del proceso aislado y se marca fallo. El apagado forzoso de último recurso solo se aplica a esta VM desechable.

## 0.4 · Capas de la prueba gráfica

1. En Ubuntu, vkcheck crea una cola, escribe 65 536 bytes por dispositivo y verifica los datos con la CPU. Las dos GPU físicas y Mesa llvmpipe pasaron. La presencia de VK_KHR_external_memory_fd no prueba que Metal funcione.
2. En una prueba sin pantalla sobre Ubuntu, vkcube terminó con código 134 al intentar presentar sobre Cage con Pixman en ambas GPU. RADV falló al preparar la cadena de presentación y NVIDIA en la selección de dispositivo. El resultado solo describe esa combinación. No se probó el panel interno directamente.
3. En la ISO se probó la opción 8 con un usuario aislado UID 1100, Cage y llvmpipe. Xwayland está ausente y su aviso es esperable para esta prueba exclusivamente Wayland. El resto del medio de diagnóstico sigue en modo laboratorio con privilegios elevados.
4. reims-ctl enumeró ambas GPU en Ubuntu. Su diagnóstico confirmó acceso a KVM y udmabuf, kernel insuficiente y ausencia del QEMU personalizado y reims-util. Con vm.max_map_count de 1048576 advirtió sobre copias de memoria NVIDIA por encima de unos 4000 MiB para un ejemplo de 7 GiB. No se ajustó el sistema ni se midió el rendimiento del invitado.

El script compilar-reims.sh requiere Rust nightly-2026-11-03, git, compilador C/C++, CMake, pkg-config y bibliotecas de desarrollo de Wayland. El parche de Cargo.lock especifica tres veces la fuente git de metal2vulkan fijada por el manifiesto. Se desactiva X11 en SDL3 por falta de XScrnSaver. El script prepara los componentes en modo desarrollo, sin instalar QEMU ni descargar macOS.

## 0.7 · Volumen de pruebas

El comprobador conecta un archivo raw de 128 MiB por VirtIO con serie MBVOL070. El medio comprueba capacidad y marcador del sistema de archivos con montaje inicial de solo lectura. Los registros y el proceso supervisor quedan fuera del volumen para permitir desmontarlo. Se ejecuta QEMU con el UID 1101. El identificador solo evita confusiones accidentales y no autentica el medio. El modo sin volumen conserva el almacenamiento temporal. La primera prueba falló al desmontar y la repetición tras aislar los registros completó los dos ciclos.

## 0.8 · Aislamiento de Bluetooth

El ensayo requiere el identificador DMI del banco y ausencia de interfaz inalámbrica y controlador Bluetooth detectados. Se añade hci_vhci y btvirt 5.85. Las primeras imágenes no consiguieron completar la inicialización. Tras añadir algif_skcipher y algif_hash, BlueZ enumeró el controlador y completó el ciclo de energía sin recurrir al modo clásico de reserva. Se verifica el estado encendido final. No se ha probado una conexión HID ni una transferencia de audio sobre Bluetooth. Las consultas del portátil no modifican umbrales térmicos.

## 0.9 · Wi-Fi de laboratorio y DHCP de sesión

La opción c del menú pide SSID y clave con el teclado interno. /bin/wifi valida el nombre (1–32 bytes), deriva el PSK con wpa_passphrase, escribe /run/wifi.conf con umask 077 y permisos 600, lo aplica con wpa_cli reconfigure/reassociate y espera hasta 16 s a wpa_state=COMPLETED. Después ejecuta udhcpc con /bin/lease, que configura la dirección, la ruta por defecto y /etc/resolv.conf. Todo reside en la imagen RAM: no hay credenciales ni leases persistentes.

El banco /bin/red-lab solo se activa si la serie DMI es MBTEST080 y las dos interfaces pertenecen a mac80211_hwsim. Levanta hostapd (SSID MacBootLab, canal 6, WPA2-PSK/CCMP) y udhcpd (192.0.2.1/24, rango .10–.15) sobre un AP virtual y comprueba que la estación obtiene una dirección del rango. Se usa TEST-NET-1 y QEMU arranca con -net none; no hay salida a Internet ni contacto con la MediaTek física.

wpa_passphrase de Ubuntu 26.04 falla al leer la frase de una tubería sin terminal (tcgetattr: Inappropriate ioctl for device) y la versión anterior de /bin/wifi producía un PSK vacío. Se pasa la frase como argumento. Esto expone la clave en la lista de procesos de la VM durante la generación; el medio de laboratorio ejecuta solo root y no hay usuarios locales. Pendientes: AP físico, reconexión, perfiles persistentes, NAT del invitado y NetworkManager.

## 0.10 · Red NAT del invitado

El invitado de laboratorio usa virtio-net sobre la red de usuario de QEMU (slirp): el DHCP entrega 10.0.2.15/24 con pasarela 10.0.2.2 y el alias 10.0.2.2 se traduce al loopback del anfitrión. El initramfs incorpora failover.ko, net_failover.ko, virtio_net.ko y el script /bin/lease; el init carga los módulos, levanta lo, espera eth0, ejecuta udhcpc y aguarda la ruta por defecto antes de descargar una marca desde http://10.0.2.2:8080. Anidada sirve esa marca con busybox httpd en 127.0.0.1:8080 desde /run/report/natweb (escribible por UID 1101) y lo detiene al salir.

El anfitrión necesita loopback levantado; se añadió ip link set lo up al init de MacBoot y del invitado. Sin salida del QEMU exterior (-net none), slirp no tiene Internet: la prueba acredita DHCP, ruta y NAT al anfitrión en red aislada. Para producción, QEMU usará la conexión Wi-Fi del anfitrión como salida de slirp o un puente/NAT; sigue pendiente validar eso con la MediaTek física, DNS y coexistencia con Bluetooth y entrada.

## 0.11 · Asistente de instalación

El asistente /bin/instalador se ejecuta desde la opción i del menú y funciona como máquina de estados en BusyBox sh: red → repositorio → usuario → configuración → confirmar → instalar. Cada paso valida la entrada y, ante fallos, ofrece un menú uniforme (reintentar, volver a la red o salir) sin modificar el destino hasta la confirmación. Los mensajes se muestran en consola y se registran en ttyS0; las contraseñas no se ecoan ni se guardan en claro. La configuración resultante incluye usuario, sal, hash SHA-256 de sal+contraseña, SSID, versión/archivo/SHA-256 de macOS, RAM y vCPU.

El banco /bin/lab-ap solo actúa con serie DMI MBTEST080 y radios mac80211_hwsim. Reutiliza un AP existente si ya tiene 192.0.2.1 o crea uno nuevo con hostapd, udhcpd (rango .10–.15, router y DNS 192.0.2.1) y un httpd en 192.0.2.1:8080 con manifiesto y paquete sintético de 256 KiB. El destino se identifica por la serie de bloque MBTARGET11; se formatea con mke2fs (ext2), se monta y se escriben config, paquete y marca INSTALADO, verificando hash y desmontando al final. La prueba QMP automatizada (scripts/prueba-instalador.py) recorre escenarios positivos y negativos y comprueba el disco con e2fsck y debugfs.

Límites explícitos: el paquete es sintético y no es macOS; no hay HTTPS/TLS ni firma de Apple; el destino solo puede ser el disco virtual marcado; el volumen instalado no es arrancable todavía; la selección de disco físico, particionado/EFI/GRUB, recuperación ante cortes de red o apagado y la descarga real de macOS quedan como trabajo posterior.
