# MacBoot · Recorridos desde el encendido hasta la recuperación

## Qué puede probarse hoy

La versión 0.24 integra en la ISO un **menú principal gráfico** y un asistente interactivo en el framebuffer (800×600 escalado al modo VGA) para preparar macOS Tahoe 26.7.5:

- El menú principal es gráfico (`ui menu`): **Instalar macOS**, **Verificar paquete de Apple**, **Preparar disco** y **Apagar**, con flechas/Tab + Enter/Espacio o ratón (hover y clic). No se escriben letras.
- **Preparar disco (0.24):** pantalla gráfica de confirmación (Cancelar / Preparar disco), progreso con barra y porcentaje, resultado «Disco preparado» y error con Reintentar / Volver. Localiza el disco interno GPT con la partición ext4 más grande no montada, reduce Ubuntu conservando GUID/nombre y crea una partición `MACBOOT` ext4 (hasta 300 GB, con 2 GiB de margen de seguridad). Ignora discos extraíbles, EFI y particiones montadas; si no hay un disco válido muestra el error sin modificar nada.
- El paso 1 (red) es una pantalla de texto con teclado: fila resaltada en azul, flechas arriba/abajo o Tab para mover, **Enter o número 1–9 para elegir directamente**, Esc para volver y Q para salir. Opciones: conexión de Ubuntu, Wi-Fi física o Wi-Fi virtual de laboratorio (MacBootLab, clave PruebaLocal090).
- Los pasos gráficos son ahora interactivos con teclado y ratón/touchpad:
  - **Tab/flechas** mueven el foco entre botones; **Enter/Espacio** activan el botón enfocado; **Esc** vuelve al paso anterior; el **ratón** mueve el cursor, resalta el botón bajo el puntero y hace clic.
  - **Descarga:** barra y porcentaje en vivo; botones Volver (regresa a la red) y Apagar. Si la descarga falla se muestra **Descarga interrumpida** con Reintentar/Volver; al aparecer el medio `MBAPPLE14` se pasa automáticamente a Listo.
  - **Listo:** Verificar paquete / Volver. **Verificando:** progreso en vivo y Cancelar (o Esc) para interrumpir y volver a Listo sin perder el estado.
  - **OK:** Continuar / Volver. **Error:** Reintentar / Volver. **Siguiente:** Finalizar / Verificar de nuevo. **Conecta el paquete:** Volver al inicio cuando `a` no encuentra medio.
- La verificación comprueba el catálogo XAR y los cinco componentes contra las huellas SHA-1 del catálogo de Apple en bloques de 16 MiB (~20 s en el banco).
- Sigue pendiente crear el medio de arranque y arrancar el instalador de macOS; la descarga depende de Ubuntu y de la señal de progreso por el segundo puerto serie. El invitado arrancable sigue siendo Linux.

Los recorridos previstos para el producto final se mantienen en la tabla siguiente; las pruebas de aceptación al final. Las pruebas de la interfaz interactiva están en `ensayo-22.txt` y `capturas-instalador-22/`.

## Mapa de pantallas para la distribución final

Cada pantalla debe mostrar el paso actual, una acción principal, Volver y una salida segura. Mostrar los detalles técnicos solo al abrir Ayuda. Antes de escribir en disco, Cancelar vuelve al inicio. Después de escribir, ofrecer Pausar y guardar o Restaurar según el último punto comprobado.

| Momento | Qué ve la persona y qué elige | Qué debe comprobar MacBoot | Si hay un problema |
|---|---|---|---|
| Encendido | Probar MacBoot, continuar con Ubuntu o recuperar | Detectar instalación, sesión interrumpida y entrada Ubuntu | Si falta el disco, ofrecer Ubuntu y diagnóstico |
| Bienvenida | Elegir idioma, teclado, tamaño del texto y zona horaria | Probar escritura, panel, teclado y touchpad integrados | Conservar teclado interno y salida a consola |
| Compatibilidad | Ver qué funciona y qué requiere atención | Comprobar virtualización, RAM, almacenamiento, batería, licencia y compatibilidad del invitado | Explicar el bloqueo en castellano y permitir salir sin cambios |
| Periféricos | Conectar teclado, ratón y auriculares y probarlos | Identificar el adaptador interno, verificar entrada y audio, conservar el canal Ubuntu | Usar canal alternativo si existe y conservar el control integrado |
| Internet | Elegir red, escribir clave oculta y continuar | Comprobar contraseña, dirección IP, resolución DNS y acceso al origen | Reintentar, cambiar red o volver. Distinguir clave incorrecta de falta de Internet |
| Sistema invitado | Elegir una versión habilitada para el equipo autorizado | Verificar origen y autenticidad del instalador y espacio para descomprimir | Si falla la verificación, detener la preparación y conservar la última versión buena |
| Espacio | Ver nombre, tamaño y espacio libre del destino junto a la instalación de Ubuntu | Excluir EFI, Ubuntu y discos personales. Verificar copia recuperable | Si hay dudas, volver a la selección. Nunca formatear automáticamente |
| Recursos | Elegir Automático, Ahorro o Rendimiento | Reservar memoria al anfitrión y estimar consumo con batería | Ofrecer un perfil más pequeño o explicar la insuficiencia |
| Confirmación | Leer los cambios exactos y confirmar el destino | Revalidar identidad del disco, espacio, energía y copia previa | Cancelar o corregir los datos sin empezar de nuevo |
| Descarga | Ver progreso, tiempo restante, Pausar y Reintentar | Guardar progreso comprobable y verificar integridad final | Reanudar tras pérdida de red y descartar fragmentos corruptos |
| Instalación | Ver el progreso de preparación y los reinicios previstos | Preparar anfitrión, disco invitado y arranque temporal. Guardar cada fase en disco | Al reiniciar, retomar el último paso válido o restaurar |
| Primer arranque | Iniciar el sistema invitado y completar su asistente original | Separar los reinicios del invitado de los del portátil. Esperar el escritorio | Si tarda demasiado, ofrecer detalles, reintento y regreso a Ubuntu |
| Validación | Probar imagen, sonido, micrófono, escritura, clic y red | Confirmar cada prueba con el usuario y registrar diagnósticos mínimos | Volver a periféricos o iniciar en modo de recuperación |
| Elección de arranque | Elegir Ubuntu o MacBoot por defecto con cinco segundos para cambiar | Probar primero ambos arranques y la reversión | Mantener Ubuntu seleccionado hasta confirmar el regreso |
| Uso diario | Encender y entrar a pantalla completa | Iniciar una sola VM, comprobar disco y reconectar dispositivos | Volver al menú de ayuda tras fallo, sin bucle de reinicios |
| Ajustes | Abrir un menú con teclado integrado para red, audio, brillo y batería | Permitir salir de pantalla completa y cambiar salida de audio | Ofrecer restaurar ajustes y comprobar el teclado local |
| Tapa y batería | Elegir suspender o seguir trabajando | Coordinar pausa, alimentación y reconexión al despertar | Si la suspensión falla, ofrecer guardar y apagar |
| Apagar o reiniciar | Elegir reiniciar invitado, volver a Ubuntu o apagar portátil | Esperar cierre del invitado, sincronizar y desmontar | Si el invitado no responde, explicar riesgo antes de forzar cierre |
| Actualización | Ver tamaño, compatibilidad y copia de recuperación | Crear instantánea en frío, comprobar espacio y probar la actualización | Arrancar versión anterior y restaurar tras confirmación |
| Recuperación | Reanudar, diagnosticar, restaurar copia o volver a Ubuntu | Abrir primero el volumen en solo lectura y comprobar datos | Si hay corrupción, trabajar sobre una copia y conservar el original |
| Desinstalación | Exportar archivos, elegir qué conservar y confirmar | Restablecer Ubuntu y verificar su arranque antes de retirar archivos propios | Cancelar si el arranque de Ubuntu falla |

## Pruebas de aceptación del recorrido

1. Desde una VM limpia, recorrer selección de red, opción inválida, clave errónea, reintento, usuario inválido, contraseñas distintas, confirmación, descarga ficticia y revisión. Volver al inicio y verificar otra vez. Apagar y comprobar el disco por fuera.
2. Repetir desde un disco vacío o con marcador dañado. La revisión debe avisar y volver al inicio sin reparar automáticamente.
3. Para considerar terminada la instalación, retirar la ISO y arrancar el destino por sí solo. Validar escritorio, aceleración, apagado, segundo arranque y archivos del usuario. Pendiente.
4. En el portátil, alternar tres veces Ubuntu y MacBoot con el teclado y ratón Bluetooth. Comprobar reconexión sin borrar canales y probar audio durante tráfico Wi-Fi. Pendiente.
5. Interrumpir la descarga, simular almacenamiento lleno y fallo de actualización en copias desechables. Verificar que el sistema permite reanudar o recuperar los datos. Pendiente.

## Selección por teclado · 0.18

En el menú de conexión y en la lista Wi-Fi, la banda azul muestra dónde está el cursor. La X identifica la opción marcada. Una tecla numérica del 1 al 9 salta a esa fila y la marca de inmediato. Las flechas y Tab permiten recorrer listas largas de seis filas por pantalla. Espacio o X marca la fila. Enter confirma la fila marcada. Si se pulsa Enter en una fila nueva, el primer toque la marca y el segundo confirma. Esc vuelve y Q sale al inicio. En el campo oculto de contraseña, Enter en blanco devuelve a redes. En el diálogo de fallo se puede elegir Reintentar, Volver a las redes o Salir.
