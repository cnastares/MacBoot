# MacBoot · Requisitos de la primera versión

El propietario quiere arrancar un único escritorio macOS en su portátil y conservar Ubuntu para trabajar y recuperarse. La primera entrega utilizable será un medio externo de prueba. El cambio de arranque predeterminado queda para después de la validación. El alcance incluye el anfitrión y sus herramientas. No se distribuyen macOS, credenciales ni imágenes de terceros. Antes de desplegar el invitado hay que confirmar que la licencia de Apple permite el uso en el equipo elegido.

## Criterios obligatorios

| ID | Necesidad | Cómo se acepta |
|---|---|---|
| R01 | Proteger Ubuntu y la unidad NTFS externa | Arrancar el medio Live por UEFI sin montar los discos internos en escritura. Retirar el medio y comprobar que Ubuntu inicia sin reparación. |
| R02 | Mantener el acceso local | El teclado y el touchpad internos funcionan en recuperación aun con Bluetooth apagado. Probar una salida de emergencia desde pantalla completa. |
| R03 | Conservar la radio MediaTek | Identificar Wi-Fi PCI 14c3:7961 y Bluetooth USB 13d3:3567 por separado. Verificar mt7921e, btusb, firmware, BlueZ y NetworkManager tras tres arranques en frío. |
| R04 | Usar MX Keys y MX Master 4 | Probar simultáneamente escritura con tildes, modificadores, desplazamiento, clic y reconexión tras apagar y encender cada dispositivo. Comprobar botones adicionales por separado. Volver a Ubuntu sin volver a emparejar. |
| R05 | Mantener audio Bluetooth | Reproducir 15 min en WH-CH720N y REDMI Buds 8 Pro por separado, probar micrófono en llamada y volver a estéreo. Comprobar LG RNC7 y cambio a altavoces internos. Registrar cortes y perfil activo. |
| R06 | Conservar conectividad | Navegar desde el invitado por NAT sobre Wi-Fi mientras se usa audio Bluetooth y ratón. Reconectar después de perder la red sin reiniciar la VM. |
| R07 | Acelerar el escritorio | Comprobar KVM, udmabuf, kernel compatible, Vulkan y presentación en panel interno. Exigir una prueba Metal dentro del invitado antes de declarar aceleración. |
| R08 | Asignar recursos sin bloquear Linux | Conservar al menos 4 GiB fuera del invitado. Probar 8 vCPU y hasta 10 GiB en el Ryzen de 12 hilos. Reducir según memoria disponible. Rechazar menos de 5 GiB asignables. |
| R09 | Controlar el ciclo de vida | Una única VM. Apagado ordenado, persistencia de documentos y retorno a consola ante fallo. Nunca apagar el equipo por una caída de QEMU. |
| R10 | Gestionar arranque dual | Después de validar el medio, ofrecer MacBoot por defecto con espera de 5 s, Ubuntu y recuperación. Verificar selección con teclado interno y restauración del orden anterior. |
| R11 | Proteger datos | No registrar MAC, claves, nombres de red ni contenido personal. No compartir adaptador Bluetooth por USB ni copiar claves durante el diagnóstico. Discos exclusivos y carpetas compartidas desactivadas de inicio. |
| R12 | Mantener el portátil operativo | Probar brillo, ventilación, alimentación, batería, tapa, reanudación y carga sostenida. Si falla suspensión, bloquear esa función en la versión de prueba y documentarlo. |

## Objetivos y límites

Medir memoria en reposo antes de QEMU y a los 10 minutos de iniciar sesión. Objetivo inicial de Linux inferior a 800 MiB sin VM. Medir también presión de memoria, intercambio, tiempos de inicio y latencia de entrada. Es un presupuesto por comprobar. La memoria de vídeo dedicada no se suma a la RAM.

Primera candidata, Tahoe 26 x86-64 con revisión fijada tras las pruebas. 26.7.4 es una candidata, no una instalación validada. macOS 27 ARM queda como investigación separada. Cámara, HDMI, almacenamiento USB, teléfonos y gestos avanzados necesitan pruebas por modelo. AirDrop, huella y funciones exclusivas de Apple no se garantizan. La conexión Bluetooth la administra Linux, por lo que el panel de macOS puede mostrar dispositivos virtuales.
