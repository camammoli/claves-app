# Historial de cambios

## 0.4.10 — 21/12/2026
- **Arreglo: los botones de abajo (Clave al portapapeles, Usuario al portapapeles, Mostrar, Editar, Mover / renombrar…) salían vacíos**, sin ícono ni texto. Era un defecto de la 0.4.9: al ocultarlos al inicio, su contenido quedaba sin mostrarse. Quien tenga la 0.4.9 debería actualizar.

## 0.4.9 — 21/12/2026
- **La ventana ya no abre más ancha que la pantalla.** En modo clásico se agrandaba sola (el tamaño inicial se calculaba con los 10 botones de abajo a la vez) y en pantallas de 1366×768 los botones de cerrar y maximizar quedaban fuera. Ahora abre como máximo al 90 % del ancho y 85 % del alto del área útil (sin paneles), se acomoda si queda fuera de pantalla, y se maximiza si la pantalla es muy chica. El modo automático también usa el área útil.

## 0.4.8 — 21/12/2026
- Interfaz más chica: la barra superior queda con 4 **íconos** (Nueva, Nueva carpeta, Sincronizar, Cuaderno; el nombre sale al apoyar el mouse) y un **menú ☰** con Recargar, Configuración, Formato, Copia de seguridad, Restaurar, Ayuda (F1) y Acerca de. La ventana ya no queda ancha por tener 11 botones con texto.
- Nuevo **modo compacto** (Configuración → Tamaño de la ventana: Automático / Compacto / Clásico): lista de 220 px, botones de abajo solo con ícono (Borrar conserva el texto), ventana inicial de 820×520. En automático se activa si la pantalla es menor que 1280×720.
- Botones **«Clave al portapapeles»** y **«Usuario al portapapeles»** (antes «Copiar clave/usuario», que se leía como duplicar la entrada). El tooltip explica qué copia y cuánto tarda en borrarse; el aviso dice «Copié la clave al portapapeles (la entrada no se duplicó)».
- Ancho mínimo de la ventana: de unos 980 px a unos 540 px en modo compacto.

## 0.4.7 — 19/12/2026
- Cuaderno: la selección ahora es un **árbol con casillas** (carpetas y entradas, a cualquier profundidad). Marcar una carpeta marca todo lo que tiene adentro; las carpetas con solo algunas entradas marcadas aparecen a medias. Se puede destildar una subcarpeta o una entrada suelta. Botones Expandir/Contraer todo, buscador y contador de entradas marcadas.

## 0.4.6 — 18/12/2026
- Espejo del repositorio y de la Release en Codeberg (19/12/2026): README y FAQ lo mencionan; sin cambios en el código.
- Documentación revisada: README (lista de funciones completa, archivos de configuración, enlace al FAQ, encabezado «Desde el código»), roadmap de la Ayuda actualizado y PENDIENTES.md reorganizado por tema (solo funciones, diseño, documentación y empaquetado).

## 0.4.5 — 18/12/2026
- Nuevo **FAQ.md** en el repositorio (instalación, uso y cuaderno), con el caso «Unsupported file … given on commandline» al instalar el .deb como primera pregunta. El README la resume y enlaza. No se agregó a la Ayuda de la app por ahora.

## 0.4.4 — 18/12/2026
- Paquete **.deb** (`packaging/build-deb.sh`; dependencias: pass, gnupg, python3-gi, python3-cairo, GTK 3).
- README con capturas de pantalla (carpeta `docs/img`) e instrucciones de instalación con el .deb. Se agregó `python3-cairo` a las dependencias (lo usa el cuaderno).

## 0.4.3 — 18/12/2026
- Ayuda (F1): nuevas secciones «Qué es y qué incluye», «Por qué existe el cuaderno impreso» (qué puede salvar una copia en papel), cómo usar el cuaderno paso a paso, «Hacia dónde va (roadmap)» y «Proyecto, código y contacto».
- Botón **Ver en GitHub** en la ventana de ayuda. README con el enlace al repositorio, el porqué del cuaderno y el roadmap.

## 0.4.2 — 18/12/2026
- Cuaderno: **Portada** e **Índice** opcionales (casillas); la numeración de páginas y el índice se ajustan solos.

## 0.4.1 — 18/12/2026
- Cuaderno: **formato compacto** (letra más chica, dos columnas por hoja, entradas pegadas; 271 entradas en A5: de ~55 a 13 páginas).
- Cuaderno: botones **Marcar todas / Desmarcar todas** para elegir las carpetas.

## 0.4.0 — 18/12/2026
- **Cuaderno impreso**: botón *Cuaderno* que arma un PDF (A5 o A4) con las carpetas que elijas: portada, índice con páginas, fecha en cada hoja, letra monoespaciada clara y renglón de notas. Se genera en memoria (`/dev/shm`) y se borra al cerrar; se puede guardar o abrir en el visor para imprimir. Avisa si el último cuaderno tiene más de 90 días.

## 0.3.8 — 18/12/2026
- Botón **Nueva carpeta** (arriba, junto a Nueva): crea una carpeta que cuelga de la carpeta elegida (o de la carpeta de la entrada elegida) o de la raíz, con selector de «Dentro de» y vista previa de la ruta. Queda elegida al crearla.
- Créditos: Eliana Noelia Gómez, beta tester (ventana «Acerca de» y README).

## 0.3.7 — 18/12/2026
- Botón **Configuración** (arriba) con dos opciones que se recuerdan (`~/.config/claves/opciones.json`):
  - **Borrar lo copiado a los … s** (portapapeles): pasó del cuadrito de la barra inferior a Configuración.
  - **Ocultar los datos tras … s** sin tocar teclado ni mouse: deja de mostrar el contenido de la entrada hasta tocar «Mostrar». 0 = desactivado (de fábrica). No actúa mientras se edita o se crea una entrada.

## 0.3.6 — 18/12/2026
- Botón **Copiar usuario**: copia la segunda línea de la entrada (avisa si no tiene).
- Los segundos que lo copiado queda en el portapapeles se eligen en Configuración (de 5 a 600, 45 de fábrica) y se recuerdan en `~/.config/claves/opciones.json`.
- Corregido: copiar dos cosas seguidas ya no deja un borrado viejo que vacíe lo nuevo antes de tiempo.

## 0.3.5 — 17/12/2026
- Créditos: Eliana como beta tester (ventana «Acerca de» y README).

## 0.3.4 — 17/12/2026
- **Sincronizar** queda gris si la carpeta del almacén no es un repositorio git propio (un repo que la contenga desde más arriba ya no cuenta) o si no tiene remoto; el cuadro al pasar el mouse explica el motivo.

## 0.3.3 — 17/12/2026
- Al **editar** o **crear una entrada nueva** solo quedan disponibles Generar clave, Insertar formato, Guardar/Crear y Cancelar; los botones generales de arriba (Nueva, Recargar, Sincronizar, Copia de seguridad, Restaurar, Formato, Ayuda, Acerca de) y F1 se deshabilitan hasta terminar.
- El formulario de **Nueva entrada** suma el botón **Insertar formato**.

## 0.3.2 — 17/12/2026
- Vuelve el botón **Insertar formato** en la edición (la barra de edición queda: Generar clave, Insertar formato, Guardar, Cancelar). Agrega la plantilla al final del texto, sin preguntar.

## 0.3.1 — 17/12/2026
- **Botón Ayuda** (y tecla F1) con la ayuda completa dentro de la app: uso, edición, generador, medidor, mover, copias, sincronización, preguntas frecuentes y seguridad. El mismo texto está en [AYUDA.md](AYUDA.md).

## 0.3.0 — 17/12/2026
- **Generador de claves configurable** (longitud, mínimos de mayúsculas/minúsculas/números/especiales, especiales permitidos, evitar caracteres que se confunden), con botón **Otra**, **medidor de fortaleza** (bits de entropía) y **tiempo medio de fuerza bruta** estimado. Se recuerda la última configuración. Disponible al crear y al editar. Ventana de tamaño fijo.
- **Nueva entrada**: selector de carpeta (preseleccionada la de lo elegido), línea «Se va a crear en: …», aviso si va a la raíz, formulario modal. Crear una entrada mientras se edita otra no saca de la edición.
- **Mover / renombrar** con árbol de carpetas, botón **Crear carpeta** y vista previa del destino; no ofrece mover una carpeta dentro de sí misma.
- Al editar solo se muestran **Generar clave, Guardar y Cancelar**.
- Si vence la sesión de GPG y se cancela la frase al verificar, el aviso dice claramente que **sí se guardó** pero no se pudo comprobar.
- Corregido: **bucle infinito de pedido de frase** tras equivocarse (la lista se reconstruía al volver el foco y disparaba otra lectura).
- Corregido: la selección ya no se mueve al abrir/cancelar Nueva; «Insertar formato» no se «va a cualquier lado»; ventanas Formato y Nueva con el cuadro de texto a tamaño correcto.
- Licencia MIT, `instalar.sh` para el menú de aplicaciones, documentación.

## 0.2.0 — 17/12/2026
- Un clic en la entrada la muestra. Íconos. **Copia de seguridad** y **Restaurar** (con validación; no borra lo actual). **Formato** (plantilla editable). **Acerca de**.

## 0.1 — 17/12/2026
- Primera versión: árbol que siempre lee el disco, ver/editar/crear/mover/borrar con verificación por relectura, sincronización con git.
