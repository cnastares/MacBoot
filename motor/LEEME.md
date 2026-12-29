# Motor experimental 0.5 para Ubuntu x86-64

El motor corre en Ubuntu. La ISO 0.6 es el invitado Linux de prueba. Mantener el archivo MacBoot-0.8.iso junto a la carpeta MacBoot extraída. Desde esa carpeta usar scripts/probar-motor.sh 1 o scripts/probar-motor.sh 2 sin sudo. Requiere KVM accesible, OVMF de Ubuntu, Python 3 y acceso al registro del kernel.

El ensayo comprueba el registro del dispositivo PCI, valida una imagen temporal QCOW2 vacía y arranca la ISO de solo lectura con VirtIO. El disco de comprobación exterior no se conecta al invitado. La ISO crea un segundo disco virtual efímero para la prueba interior. Se utiliza QMP sobre entrada estándar, sin red ni dispositivos USB físicos. Se valida el apagado desde el menú. No hay invitado macOS ni transferencia de memoria física a reims-graphics-pci. La prueba gráfica sigue siendo por software.

El diagnóstico reims-ctl doctor, indicando REIMS_CTL_QEMU y REIMS_CTL_UTIL con las rutas absolutas de los ejecutables de bin, reconoce ambos. Informa de kernel 7.0 inferior al 7.2 requerido para la GPU virtual y de instalación sin registro para actualizaciones automáticas. Este paquete local no se instala en el sistema. La compilación mínima excluye TCG, GTK, SDL de QEMU y audio de escritorio. No usar como entorno definitivo.

## Fuentes de la compilación local

- https://github.com/steelbrain/reims-vgpu/tree/8a470a3874669f2a0e245f84462f22b402f65881
- https://github.com/steelbrain/qemu-reims-vgpu/tree/da50fbf90edd6cb4f086afa67fe1e6dbc0558d26
- https://github.com/steelbrain/reims-util/tree/7867384c0ab703b4c6aae36cbbb1a35fcffc8321

Usar scripts/compilar-reims.sh seguido de scripts/compilar-motor.sh con el mismo directorio de trabajo nuevo. Se requieren también Meson, Ninja, Pixman, GLib, libslirp, libusb y libudev de desarrollo. La compilación local requirió enlazar explícitamente -ludev para libusb estática. Los scripts generan los artefactos en los directorios de construcción. Los binarios incluidos son de desarrollo y se destinan a pruebas locales. Conservar avisos y revisar obligaciones de distribución de las fuentes antes de publicar.
