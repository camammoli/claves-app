# Pendientes

Ideas y tareas para más adelante. No están hechas ni tienen fecha.

## Funciones
- [ ] **Bloqueo por pérdida de foco.** Un parámetro en Configuración, en segundos: **0 = apagado**. Si la ventana pierde el foco durante ese tiempo, la app se bloquea: oculta lo que se ve y hace que `pass` no revele las claves hasta volver a ingresar la frase de GPG (olvidar la frase en `gpg-agent`, por ejemplo con `gpgconf --reload gpg-agent`). Es distinto de «Ocultar los datos tras N s sin actividad» (que cuenta inactividad de teclado/mouse y no toca `gpg-agent`). A decidir: qué pasa con una edición sin guardar al bloquear, y si pide la frase de nuevo al volver.
- [ ] **Exportar a texto plano** para migrar a otro sistema: por defecto un archivo cifrado con otra frase; también CSV (Bitwarden, KeePass, navegador) y texto legible, estos últimos con confirmación y aviso de borrar el archivo después; elegir carpetas; permisos 0600.
- [ ] **Recordatorio dentro de la app** para reimprimir el cuaderno cada 3 meses, al abrir Claves.
- [ ] **Cuaderno: portada personalizable.** Un campo para el nombre del dueño («Cuaderno de claves de …») que se recuerde entre usos, y la opción de dejar un renglón en blanco para escribirlo a mano con lapicera (o ninguno). Opcional un texto de contacto; ojo con la privacidad: un nombre en la tapa avisa que el cuaderno tiene valor.
- [ ] **Cuaderno: impresión directa** desde la app (hoy se guarda el PDF o se abre en el visor).
- [ ] **Respaldo en papel de la llave GPG** (paperkey o código QR), además de las claves.
- [ ] Menú del botón secundario en la lista (Copiar clave, Editar, Mover, Borrar, Nueva en esta carpeta).
- [ ] Arrastrar una entrada a una carpeta para moverla (mismo `pass mv` con verificación).
- [ ] Mover por lotes (varias entradas a la vez).

## Interfaz y diseño
- [ ] **App bilingüe / multilingüe**: empezar por español e inglés (gettext, cadenas fuera del código, idioma automático según el sistema y elegible en Configuración); después otros idiomas. Se hará despacio.
- [ ] Actualizar las capturas de `docs/img` cuando cambie la interfaz.

## Documentación
- [ ] **Instalar y preparar GPG**: crear la llave (`gpg --full-generate-key`), elegir la frase, `pass init`, primer uso, copia de seguridad de la llave (también en papel) y qué hacer si se pierde la frase.
- [ ] **«¿Qué es `pass`? ¿En qué se diferencia de KeePass?»** — sección corta en el FAQ y el README: `pass` es un almacén de archivos cifrados con GPG y git; QtPass y Claves son solo ventanas para `pass` (no alternativas a KeePass); cada gestor guarda en un formato distinto (KeePassXC usa bases `.kdbx`); qué ventajas y desventajas tiene cada enfoque. Es una duda frecuente de quien llega por primera vez.
- [ ] **Habilitar GitHub para Sincronizar**: repositorio **privado**, llave SSH, remoto, primer push, qué se sube (solo archivos cifrados) y cómo usar el botón Sincronizar; advertencia de nunca usar un repositorio público.

## Empaquetado y pruebas
- [ ] Publicar el `.deb` en un repositorio APT propio (hoy se baja desde Releases) y/o empaquetar para Flatpak o AUR.
- [ ] Probar con más usuarios, almacenes reales y distintos `pinentry`.

Descartado por ahora: soltar un archivo de texto sobre una entrada.
