# MacBoot · Plan de ejecución y aceptación

Las casillas indican trabajo verificado. Registrar para cada prueba la versión del sistema, el resultado, el fallo reproducible y la forma de recuperación. Una comprobación en Ubuntu no acredita el medio Live.

## A · Diagnóstico local (R03, R08, R11)

- [x] A1. Enumerar CPU, memoria y kernel. Validar límites con datos sintéticos y casos de memoria insuficiente.
- [x] A2. Identificar ambos controladores por bus, comprobar permisos sobre KVM y udmabuf y consultar servicios sin modificarlos.
- [x] A3. Detectar periféricos prioritarios conectados, distinguir consulta fallida y no imprimir direcciones.
- [x] A4. Compilar en Rust, ejecutar pruebas sin red, comprobar formato y guardar el informe local sin identificadores personales.

## B · Medio de pruebas (R01, R02, R03, R12)

- [ ] B1. Preparar generador de perfil archiso desde releng y añadir diagnóstico y servicios de red. Examinar el perfil generado sin escribir medios.
- [ ] B2. En entorno Arch desechable verificar paquetes, firmware, módulos NVIDIA compatibles con kernel 7.2 o superior y firma de la cadena UEFI. Registrar versiones y hashes.
- [x] B3. Construir ISO de diagnóstico, calcular SHA-256 y ensayar arranque UEFI virtual sin discos del portátil. Confirmar consola y ausencia de escrituras automáticas.
- [ ] B4. Identificar una unidad de pruebas vacía por modelo y capacidad antes de grabar. No usar la unidad NTFS existente. Arrancar desde menú temporal, verificar panel, teclado y regreso a Ubuntu.
- [ ] B5. Verificar radio, red, energía y firmware en tres arranques. Medir RAM y consumo. Retirar paquetes de rescate solo después de asegurar una vía de recuperación.

## C · Entrada y sonido (R02–R06, R11)

- [ ] C1. Preparar usuario local sin privilegios, sesión logind y PipeWire. Comprobar que las políticas de acceso no exigen ejecutar QEMU como root.
- [ ] C2. Ensayar MX Keys y MX Master 4 con canales de prueba. Validar latencia, scroll, escritura, teclas especiales y retorno a Ubuntu. Conservar consola interna.
- [ ] C3. Probar auriculares y altavoz según R05. Registrar calidad en A2DP y transición a manos libres. Verificar micrófono desde el invitado.
- [ ] C4. Someter Wi-Fi a transferencia sostenida mientras se escribe y reproduce audio. Probar caída y recuperación de red, suspensión y reanudación.
- [ ] C5. Comparar emparejamientos independientes frente a estado persistente protegido. No migrar claves hasta ensayar restauración. Documentar los dispositivos que requieren cambio de canal.

## D · Virtualización (R07–R09)

- [ ] D1. Verificar condiciones de licencia para equipo e invitado. Usar un invitado Linux de prueba para validar el anfitrión independientemente de la disponibilidad de macOS.
- [ ] D2. Compilar el motor fijado y sus submódulos. Comprobar apertura de KVM, creación de vCPU y Vulkan 1.3 con memoria externa. Registrar GPU de render y salida.
- [ ] D3. Probar Cage y SDL3 en pantalla interna, escalado, captura de teclado y salida de emergencia. Repetir en HDMI. Aislar fallo de compositor de fallo de VM.
- [ ] D4. Implementar lanzador con bloqueo exclusivo, almacenamiento persistente, comprobación de espacio, límites de memoria y control de apagado. Probar disco ausente, VM duplicada y caída de QEMU.
- [ ] D5. En hardware autorizado, validar Tahoe x86-64, Metal, audio y persistencia. Comparar 8 y 10 GiB con 6 y 8 vCPU. Registrar presión de memoria, temperatura y tiempo hasta escritorio.
- [ ] D6. Ensayar cámara, USB, batería, brillo y tapa. Registrar limitaciones por periférico. Mantener macOS 27 fuera de la ruta estable.

## E · Arranque predeterminado (R01, R09–R12)

- [ ] E1. Tras superar B–D, realizar copia verificada de datos, EFI y configuración de arranque. Probar restauración y acordar destino persistente antes de modificar particiones.
- [ ] E2. Instalar en destino independiente y probar arranque único, recuperación y Ubuntu. Simular VM ausente y confirmar retorno a consola.
- [ ] E3. Validar tres ciclos completos con Bluetooth y Wi-Fi en ambos sistemas. Solo entonces establecer MacBoot por defecto con 5 segundos de espera.
- [ ] E4. Probar actualización en copia, restaurar disco y kernel previos y publicar matriz de compatibilidad con incidencias pendientes.

## Estado del prototipo 0.1

A1–A4 completadas en Ubuntu. B1 parcial. El generador pasó una prueba con una plantilla simulada, incluida la negativa a sobrescribir el destino. Falta probar el perfil releng real. No hay ISO ni motor de virtualización integrado todavía.

## Estado 0.2

B3 superada por una ruta independiente de B1 y B2. QEMU con KVM, OVMF, 2 vCPU y 1536 MiB arrancó sin discos físicos ni red. Se detectó el marcador de menú por serie y se confirmó salida normal al enviar 4 y Enter. El resultado 2 del diagnóstico es esperado por memoria limitada y ausencia de radio virtual. Ver arranque.png. Quedan pendientes el perfil completo, pruebas físicas y el invitado.

## Estado 0.3 · pruebas de servicios

- [x] Incorporar D-Bus, BlueZ, wpa_supplicant, PipeWire y WirePlumber al medio temporal.
- [x] Ejecutar la prueba de respuesta de servicios al arrancar por UEFI, comprobar aceptación de petición de escaneo en mac80211_hwsim y creación del nodo virtual estéreo. Probar apagado por teclado.
- [x] Añadir vista de estado de audio y batería y módulo snd_hda_codec_alc269 para el ALC245 detectado.
- [ ] B4 y B5 requieren arranque físico. Comprobar el panel, teclado integrado, batería y las dos interfaces de radio antes de cualquier emparejamiento.
- [ ] C1–C5 siguen abiertas. Añadir usuario de sesión, descubrimiento de dispositivos, reproducción y captura reales, reconexión y pruebas de convivencia de radios. No declarar conectividad a Internet a partir de una petición de escaneo.

Un ensayo de OVMF no llegó al menú antes del límite de 40 segundos. El comprobador espera ahora hasta 85 segundos. No se ha identificado la causa del retraso. Las advertencias sobre RAM y MediaTek corresponden a la VM aislada sin interfaces físicas.
La repetición con dos vCPU se detuvo tras otra espera en firmware de más de 50 s. Una ejecución con dos y otra con una vCPU completaron las verificaciones. El registro prueba-0.3.txt corresponde a una vCPU.

## Revisión 0.3.1 · verificación de estabilidad

- [x] Sustituir la unidad óptica SATA por VirtIO Block de solo lectura en el comprobador.
- [x] Tres ciclos con dos vCPU y tres con una. Los seis terminaron con salida correcta y sin nuevas caídas en el registro. Ver virtio.txt.
- [x] Cuatro pruebas del filtro de fallos, incluida la firma del SIGSEGV previo.
- [ ] Verificación del portátil y periféricos físicos pendiente. La revisión no modifica QEMU ni determina la causa raíz.

## 0.4 · Gráficos

- [x] Confirmar Vulkan y verificar una transferencia en cada GPU física desde Ubuntu. Ver vulkan-ubuntu.txt.
- [x] Arrancar por VirtIO con una y dos vCPU. Verificar Cage con usuario sin privilegios, render por software y cierre sin fallo nuevo de QEMU. Ver uefi-04.txt.
- [x] Compilar reims-ctl y reims-vgpu-c en modo desarrollo fuera de la ISO. Verificar que reims-ctl enumera las GPU.
- [ ] Probar AMD en el medio físico. Añadir módulo NVIDIA compatible con el kernel de la imagen. Verificar presentación de hardware con un compositor que admita la ruta gráfica elegida.
- [ ] Completar D2 con QEMU personalizado, reims-util y reims-graphics-pci. D3 sigue pendiente en pantalla interna y HDMI.
- [ ] Verificar emparejamientos del portátil según B4, B5 y C. El uso de servicios simulados sigue sin probar periféricos reales.

## Motor 0.5

- [x] Compilar QEMU x86-64 con KVM y reims-graphics-pci, qemu-img, reims-util y el auxiliar reims-vgpu-compile.
- [x] Comprobar registro PCI y QCOW2 temporal. Probar ISO 0.4 con una y dos vCPU mediante QMP. Ver motor-1cpu.txt y motor-2cpu.txt.
- [ ] Probar intercambio de memoria y presentación física en anfitrión compatible. D2 y D3 siguen parciales.
- [ ] Integrar el motor en el medio de arranque y probar persistencia y recuperación. Mantener Ubuntu como arranque actual.

## 0.6 · Integración en RAM

- [x] Incorporar los cinco ejecutables del motor y el firmware de laboratorio al medio Live.
- [x] Iniciar Linux 7.3.11 dos veces mediante QEMU y KVM desde MacBoot. Ensayo exterior con dos vCPU. Recuperar el marcador y comprobar QCOW2 sin errores. Registro en kvm-06.txt.
- [ ] Validar recuperación después de apagar el anfitrión con almacenamiento persistente separado. El disco actual es temporal.
- [ ] Probar la presentación gráfica física y la reconexión Bluetooth. No cambiar el arranque predeterminado hasta superar las pruebas físicas.

## 0.7 · Persistencia virtual

- [x] Probar dos sesiones independientes de MacBoot con el mismo archivo de laboratorio. Confirmar escritura, apagado, lectura y dos comprobaciones ext4 y QCOW2 exitosas.
- [x] Aplicar el perfil de recursos del Linux mínimo en el lanzador. Resultado de cada sesión, 1024 MiB y una vCPU.
- [ ] Ensayar recuperación ante corrupción en una copia descartable. Validar controladores y periféricos físicos antes de plantear una instalación.

## 0.8 · Radio virtual y sensores

- [x] Comprobar adaptador emulado, orden de apagado, encendido y estado final en BlueZ. Ver radio-08.txt.
- [x] Añadir consulta local de batería, cargador, temperatura y vínculos en Ubuntu. Ver portatil.txt.
- [x] Incorporar consola Bluetooth y solicitud manual de escaneo Wi-Fi al medio.
- [ ] Validar la MediaTek física desde la ISO. Probar HID, audio, reconexión y regreso a Ubuntu. La simulación no usa periféricos reales.
- [ ] Implementar acceso Wi-Fi completo, gestión de credenciales y DHCP.

## 0.9 · Wi-Fi WPA2 y DHCP de sesión

- [x] Añadir la opción c del menú, el script /bin/wifi (WPA2-Personal por consola, PSK derivado con wpa_passphrase, configuración en /run con umask 077), /bin/lease y udhcpc.
- [x] Corregir la derivación del PSK sin terminal: wpa_passphrase rechazaba la entrada estándar con tcgetattr y devolvía un PSK vacío. Se pasa la frase como argumento.
- [x] Ensayar en el banco aislado (DMI MBTEST080, dos radios mac80211_hwsim) con hostapd 2.11 y udhcpd en 192.0.2.1/24: WPA2, lease 192.0.2.14, servicios, simulaciones y apagado correctos; suite UEFI completa en dos vCPU. Ver wifi-09.txt.
- [ ] Validar la MediaTek física desde la ISO: autenticación contra un AP real, reconexión, convivencia con Bluetooth y retorno a Ubuntu.
- [ ] Gestionar credenciales persistentes, perfiles múltiples y la red del invitado por NAT. El lease actual vive solo en RAM.

## 0.10 · Red NAT del invitado

- [x] Añadir NIC VirtIO con -netdev user al QEMU anidado y módulos failover, net_failover y virtio_net al initramfs del invitado.
- [x] Verificar en las dos fases anidadas DHCP 10.0.2.15/24, ruta por defecto 10.0.2.2 y descarga HTTP desde el anfitrión (DHCP_INVITADO_OK, NAT_OK). Suite UEFI completa en dos vCPU. Ver nat-10.txt.
- [x] Repetir el ensayo de persistencia con la ISO 0.10: ESCRITURA_OK, LECTURA_OK, NAT_OK y e2fsck correctos en dos ciclos. Ver persistencia-10.txt.
- [x] Levantar loopback en MacBoot e invitado y esperar la ruta por defecto antes de la descarga; los primeros ensayos fallaron por bind en 127.0.0.1 y por adelantarse wget al lease.
- [ ] Validar NAT con salida por la Wi-Fi física, DNS y navegación del invitado mientras se usan Bluetooth y ratón (R06).
- [ ] Probar reconexión del invitado tras caída de red y reenvío de puertos si se necesita.

## 0.11 · Instalador interactivo

- [x] Añadir la opción i del menú y /bin/instalador: asistente de consola en cinco pasos (red, repositorio, cuenta, configuración, confirmación/instalación) sin opciones de comando para el usuario final.
- [x] Manejar escenarios negativos con menú reintentar/volver a la red/salir: opción fuera de rango, clave Wi-Fi errónea, DHCP, manifiesto inválido, usuario inválido, contraseñas distintas, destino ausente, descarga, SHA-256, formato, montaje, escritura y desmontaje.
- [x] Crear el banco /bin/lab-ap: AP simulado WPA2, DHCP con pasarela/DNS y HTTP local con manifiesto y paquete sintético de 256 KiB. Corregir la opción router/DNS ausente en udhcpd de los bancos.
- [x] Prueba QMP automatizada (scripts/prueba-instalador.py): recorre positivo y negativos, verifica e2fsck, marca INSTALADO, config sin contraseña en claro, hash salado, tamaño y SHA-256 del paquete. Ver instalador-11.txt.
- [x] Regresión de 0.11: suite UEFI/KVM completa y persistencia en dos ciclos. Ver suite-11.txt y persistencia-11.txt.
- [x] Grabar demostración real del flujo en QEMU (MP4, GIF, capturas y transcripción) y guardar el script reproducible. Ver docs/demo-instalador-11.mp4, docs/demo-instalador-11.gif y docs/capturas-instalador-11/.
- [ ] Sustituir el paquete sintético por la descarga real de macOS con HTTPS, verificación de firma y cumplimiento de licencia.
- [ ] Seleccionar disco físico real con confirmación, particionado, EFI/GRUB y arranque desde el volumen instalado; hoy solo se prepara el disco virtual MBTARGET11.
- [ ] Probar corte de red durante la descarga, falta de espacio, apagado interrumpido, DNS y cancelación en cada paso.

## 0.12 – 0.21 · Preparación de macOS y verificación

- [x] 0.12: fijar en la ISO la huella del manifiesto del ensayo y rechazar alteraciones de los campos; generar una entrada GRUB opcional con `scripts/menu-grub.sh` y validar su sintaxis (sin tocar el GRUB del portátil).
- [x] 0.13: documentar el mapa de recorridos en `docs/04-flujos.md` y añadir revisión de lo guardado desde el menú.
- [x] 0.14 – 0.16: descargar `InstallAssistant.pkg` de macOS Tahoe 26.7.5 desde Apple (18,39 GB), verificar el catálogo XAR y sus cinco componentes, y añadir selección de red previa (Wi-Fi física, conexión Ubuntu o Wi-Fi virtual de laboratorio).
- [x] 0.17 – 0.18: navegación de menús con flechas/Tab, marcado con número/X/Espacio, confirmación con Enter, vuelta con Esc y salida con Q; instrucciones visibles y paginación.
- [x] 0.19: prototipo de asistente gráfico en Tkinter sobre Ubuntu y verificador del paquete. Documentado que Finalizar cerraba la ventana sin continuar el flujo.
- [x] 0.20: integrar pantallas gráficas en la ISO (`pantallas.py`, `panel.c`, `paso20`) y verificar el dispositivo de bloque `MBAPPLE14` en solo lectura contra las huellas SHA-1 del catálogo de Apple.
- [x] 0.21: corregir `wpa_passphrase` y la configuración de `wpa_supplicant` del Wi-Fi virtual; corregir el glifo de verificación; implementar la opción `a`; añadir lector de serie en segundo plano; añadir manifiesto reutilizable sin los 18 GB.
- [x] Pruebas 0.21 en QEMU/KVM: flujo gráfico con paquete real (`probar21.py`), Wi-Fi virtual (`probar21-wifi.py`) y verificación directa (`probar21-revisar.py`). Ver `docs/ensayo-21.txt` y capturas.
- [ ] Descargar e instalar macOS desde la propia ISO sin depender de Ubuntu ni del puerto serie de estado (red Wi-Fi propia, descarga con progreso y reanudación).
- [ ] Convertir `InstallAssistant.pkg` en un medio de arranque para QEMU (extraer `SharedSupport.dmg`, `Payload`, preparar OpenCore/OVMF) e iniciar el instalador de macOS.
- [ ] Instalar macOS en un volumen persistente, completar el primer arranque y validar Metal/Vulkan, audio y periféricos.
- [ ] Probar selección de disco físico, particionado, EFI/GRUB y recuperación de Ubuntu; validación en hardware real sujeta a licencia Apple.

## 0.22 · Asistente interactivo (teclado y ratón)

- [x] Sustituir las pantallas estáticas de `panel.c`/`paso20` por `ui.c` en framebuffer con entrada `evdev` de teclado y puntero; añadir módulos `psmouse` y `virtio_input` a la ISO e init.
- [x] Botones reales con foco visible (marco azul), hover y clic de ratón; navegación con Tab/flechas, activación con Enter/Espacio y vuelta con Esc.
- [x] Pantallas interactivas: Descarga (barra/porcentaje, Volver/Apagar), Descarga interrumpida (Reintentar/Volver), Listo (Verificar/Volver), Verificando (Cancelar), OK (Continuar/Volver), Error (Reintentar/Volver), Siguiente (Finalizar/Verificar de nuevo) y Conecta el paquete.
- [x] Verificación incremental con progreso en vivo y cancelación; detección automática del medio `MBAPPLE14`; progreso de descarga desde Ubuntu mediante lector en segundo plano de `ttyS1` hacia `/run/serie` (sin bloqueo al cerrar).
- [x] Corregir la posición absoluta del tablet entre ejecuciones del UI y la salida limpia a la red y al menú; `a` usa `ui revisar` con pantalla específica sin medio.
- [x] Pruebas QEMU/KVM 0.22: `probar22.py` (teclado, ratón, hover, clic, cancelar, verificar 18,39 GB, Siguiente/Finalizar), `probar22-errores.py` (descarga interrumpida y medio inválido con reintento/volver), `probar22-wifi.py` (Wi-Fi virtual) y `probar22-revisar.py` (opción `a`, capturas reales). Ver `docs/ensayo-22.txt` y `docs/capturas-instalador-22/`.
- [ ] Paso 4 real: crear el medio de arranque a partir de `InstallAssistant.pkg` (extraer `SharedSupport.dmg`/`Payload`, OpenCore/OVMF) e iniciar la instalación de macOS.
- [ ] Llevar la selección Wi-Fi y la descarga real al UI gráfico de la propia ISO, sin depender de Ubuntu ni del puerto serie.
- [ ] Probar interacción en hardware físico (touchpad/teclado interno) y completar instalación de macOS, primer arranque y validación.

## 0.23 · Menú gráfico y selección sencilla

- [x] Sustituir el menú de texto de `init` por `/bin/ui menu` en framebuffer: botones Instalar macOS, Verificar paquete de Apple y Apagar con foco, hover y clic; navegación con flechas/Tab, Enter/Espacio y ratón.
- [x] El bucle de `init` usa los códigos de salida de `ui menu` (0 instalar, 1 verificar, 4 apagar) y vuelve al menú gráfico al terminar cada flujo.
- [x] Simplificar `conexion`/`seleccionar`: fila resaltada en azul, flechas/Tab para mover, Enter o número 1-9 para elegir directamente, Esc volver y Q salir; limpiar búfer de consola para evitar teclas residuales de la UI gráfica.
- [x] Pruebas 0.23: `probar23.py` (menú gráfico, flechas, ratón, red con flecha+Enter, flujo completo y Apagar), `probar23-errores.py`, `probar23-wifi.py` y `probar23-revisar.py`. Ver `docs/ensayo-23.txt` y `docs/capturas-instalador-23/`.
- [ ] Llevar la selección de red y la contraseña Wi-Fi al UI gráfico con ratón (hoy es pantalla de texto con teclado).
- [ ] Crear el medio de arranque desde `InstallAssistant.pkg` e iniciar la instalación de macOS; validar hardware físico y licencia.

## VM real de macOS en QEMU (29-dic-2026)

- [x] Descargar la imagen de recuperación online de macOS Tahoe 26 con `reims-util online-installer` (917 MB).
- [x] Convertir el DMG a raw con `dmg2img` y crear la VM `mbmac` con `reims-ctl create`: OpenCore 1.0.8, OVMF, iMac20,1, 4 vCPU, 8 GB, disco 80 GB, red NAT.
- [x] Adaptar el comando al QEMU del sistema (10.2.1 + GTK) y arrancar por UEFI/OpenCore hasta macOS Recovery.
- [x] Verificar Utilidad de Discos: disco de 80 GB (QEMU HARDDISK Media), OpenCore y volumen del instalador de 2,53 GB. Capturas en `docs/capturas-instalador-23/04-06`.
- [ ] Borrar el disco de 80 GB como APFS y ejecutar «Reinstall macOS Tahoe»; completar descarga, instalación y Asistente de Configuración.
- [ ] Integrar este motor (reims-util/reims-ctl) dentro del flujo del ISO MacBoot y sustituir la descarga/verificación de laboratorio por la instalación real.
- [ ] Habilitar aceleración `reims-vgpu` cuando el host use kernel ≥7.2 (hoy VMware SVGA por software).

## 0.24 · Preparar disco desde el instalador

- [x] Añadir el cuarto botón «Preparar disco» al menú gráfico y el modo `ui disco` en `init`, con códigos de salida 2 para abrirlo.
- [x] Generar pantallas gráficas `disco_conf`, `disco_progreso`, `disco_ok` y `disco_error` en `pantallas.py` con botones primario/secundario, barra y porcentaje en vivo.
- [x] Implementar `scripts/preparar-disco`: detección del disco interno GPT con mayor ext4 no montado, comprobación de GPT y de `MACBOOT` existente, cálculo con `resize2fs -P`, margen de 2 GiB, objetivo de 300 GiB, reducción de ext4, `sgdisk` conservando GUID/nombre/tipo, `partprobe`, ajuste ext4, creación y formateo ext4 `MACBOOT` con `mke2fs` real incluido en la ISO.
- [x] Incluir herramientas reales de particionado y `mke2fs` en `/usr/sbin` de la initramfs y corregir la llamada a BusyBox.
- [x] Corregir la primera pantalla negra en QEMU forzando modeset del framebuffer (`FB_ACTIVATE_FORCE`) y escribiendo con `mmap`.
- [x] Pruebas QEMU/KVM 0.24: `probar24-disco.py` (disco virtual de 4 GiB: reducción de Ubuntu a 2220 MiB, creación de `MACBOOT` ext4 de 1811 MiB y vuelta al menú) y `probar24-error.py` (Cancelar y error sin disco válido). Ver `docs/ensayo-24.txt` y `docs/capturas-instalador-24/`.
- [ ] Ejecutar «Preparar disco» sobre el NVMe real del portátil arrancando la ISO 0.24 desde USB y confirmar que Ubuntu arranca después.
- [ ] Llevar la selección de red y la contraseña Wi-Fi al UI gráfico con ratón; crear el medio de arranque y completar la instalación de macOS.
