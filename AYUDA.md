# Claves — ayuda

Claves es una ventana para usar tu almacén de claves de `pass` sin escribir comandos. Todo lo que hace lo hace el programa `pass` (cifrado con GPG) y `git`; Claves no guarda claves en ningún otro lugar ni tiene cifrado propio. Tecla F1 = esta ayuda.

## Qué es y qué incluye
- **Qué es:** una ventana simple para el almacén de `pass`. Nació porque QtPass no refrescaba al mover carpetas (editaba entradas fantasma o no guardaba). Claves lee siempre el disco, verifica cada guardado y no pisa cambios ajenos.
- **Qué incluye hoy:** ver/copiar clave y usuario, crear/editar/mover/borrar, carpetas nuevas, generador con medidor de fortaleza, formato sugerido, copia de seguridad y restaurar, sincronizar con git, ocultar datos por inactividad, y el **cuaderno impreso**.
- **Qué NO es:** no tiene criptografía propia (todo lo hace `pass`, GPG y git) y no guarda claves en ningún otro lado.
- **Proyecto abierto (MIT):** https://github.com/camammoli/claves-app — ahí están el código, las versiones, el historial de cambios y donde se avisan errores o ideas. También hay un botón «Ver en GitHub» abajo, en esta ventana.

## Por qué existe el cuaderno impreso
- Un almacén cifrado es seguro, pero depende de tres cosas a la vez: la llave GPG, su frase y que el disco (o el repositorio) siga existiendo. Si falla una sola, **todas las claves se pierden juntas**.
- Una copia en papel no depende de nada de eso: no necesita energía, ni programa, ni llave. Se lee con los ojos.
- Pasó en la vida real: en esta familia, el cuaderno impreso permitió **recuperar un montón de claves que se daban por perdidas**; sin él casi no habría quedado ninguna, y muchas se recuperaron copiándolas a mano desde el papel.
- Cubre lo que no cubre la copia de seguridad digital: disco roto, llave o frase perdida, compu robada, ransomware, olvido o fallecimiento (alguien de confianza puede leerlo y usarlo).
- El precio: el papel tiene las claves en claro. Por eso: guardarlo bajo llave (caja fuerte, cajón con llave), no dejarlo a la vista, y destruirlo (trituradora) cuando lo reemplaces por uno nuevo.
- Mantenerlo al día: reimprimirlo cada tres meses (la ventana del cuaderno te avisa cuando pasaron más de 90 días) y siempre después de cambios importantes.

## Empezar
- A la izquierda está la lista de carpetas y entradas. Un clic en una entrada muestra su contenido a la derecha (si tu llave GPG necesita la frase, aparece la ventana para escribirla).
- La primera línea de cada entrada es la clave; el resto es libre (usuario, fecha, comentarios, direcciones, etc.).
- El cuadro «Buscar» filtra por nombre de entrada, no por el contenido (el contenido está cifrado y solo se lee entrada por entrada).
- Abajo a la izquierda se ve cuántas entradas tiene el almacén.
- La lista siempre se lee del disco: al abrir, al volver a la ventana, y después de cada acción. Si cambiaste algo desde otro programa o desde otra computadora, aparece solo (o tocá «Recargar»).

## Ver y copiar una clave
- **Clave al portapapeles**: copia solo la primera línea al portapapeles, para pegarla en otro lado (no duplica la entrada).
- **Usuario al portapapeles**: copia solo la segunda línea (el usuario), también para pegarla en otro lado.
- Lo copiado se borra solo del portapapeles pasados unos segundos (si no copiaste otra cosa mientras tanto). El tiempo se elige en **Configuración** (de 5 a 600 segundos, 45 de fábrica).

## Configuración
La opción **Configuración** del menú **☰** (arriba a la derecha) tiene tres opciones, que se recuerdan para la próxima vez:
- **Borrar lo copiado a los … segundos**: cuánto tiempo queda la clave o el usuario en el portapapeles.
- **Ocultar los datos tras … segundos sin actividad**: si abrís Claves y la dejás sola ese tiempo sin tocar el teclado ni el mouse, deja de mostrar el contenido de la entrada (la lista de nombres sigue a la vista). Para volver a verlo, tocá **Mostrar**. **0** = desactivado (de fábrica). No se oculta mientras estás editando o creando una entrada, para no perder lo que escribiste.
- **Tamaño de la ventana**: *Automático* (compacto si la pantalla es menor que 1280×720), *Compacto* o *Clásico*. El modo compacto achica la lista, deja los botones de abajo solo con ícono (el nombre sale al apoyar el mouse) y abre la ventana más chica.
- **Mostrar**: vuelve a leer la entrada. Sirve cuando un clic no pudo descifrar (por ejemplo, si cancelaste la ventana de la frase).
- Si te equivocás con la frase de GPG, la ventana de la frase la pide de nuevo unas pocas veces y después Claves muestra el aviso «No se pudo leer». No insiste: tocá «Mostrar» cuando quieras reintentar.

## Editar una entrada
- **Editar** habilita el texto. Mientras editás (o creás una entrada nueva) solo están disponibles cuatro botones: **Generar clave**, **Insertar formato**, **Guardar** (**Crear** en una entrada nueva) y **Cancelar**. Los botones generales de arriba (Nueva, Nueva carpeta, Sincronizar, Cuaderno y el menú ☰) quedan deshabilitados hasta que termines; F1 tampoco abre la ayuda.
- **Generar clave** abre el generador y pone la clave elegida como primera línea (reemplaza la que había).
- **Insertar formato** agrega la plantilla (ver «Formato») al final del texto, sin preguntar, y deja el cursor al principio de lo agregado; si el texto está vacío, la pone entera.
- **Guardar** cifra, escribe y vuelve a leer la entrada para comprobar que quedó igual. Si la entrada cambió en el disco mientras la editabas (otra ventana, otra computadora, sincronización) o ya no existe, **no guarda** para no pisar nada; tu texto sigue en pantalla para que lo copies.
- Si tardaste mucho y venció la sesión de GPG: guardar funciona igual (cifrar no pide frase); para comprobar, GPG puede pedirte la frase otra vez. Si la cancelás, el texto igual quedó guardado y Claves te avisa que no pudo comprobarlo; abrila de nuevo y confirmá.
- **Cancelar** descarta los cambios. Si elegís otra entrada en la lista mientras editás, te pregunta si querés descartar.

## Crear una entrada (botón Nueva)
- Es un formulario que bloquea el resto de la ventana hasta que lo cerrás.
- **Carpeta**: arranca en la carpeta de lo que tenías elegido (si era una entrada, su carpeta). Podés elegir otra de la lista, o la raíz.
- **Nombre**: el de la entrada. Podés escribir subcarpetas, por ejemplo «Banco/Galicia».
- Debajo siempre dice «Se va a crear en: …» con la ruta completa. Si no hay carpeta, te pregunta antes de crearla suelta en la raíz.
- El texto parte del **Formato** (ver más abajo). Si dejás la primera línea sin cambiar, te avisa antes de guardar.
- **Generar clave…** abre el generador y reemplaza la primera línea.
- Mientras creás una entrada, el resto de la ventana está bloqueado; lo mismo al editar: primero terminá (Guardar/Crear) o cancelá.
- El formulario tiene **Generar clave**, **Insertar formato** (agrega la plantilla al final), **Cancelar** y **Crear**.

## Cuaderno impreso (botón Cuaderno)
**Cómo usarlo, paso a paso**
1. Tocá **Cuaderno** (arriba a la derecha).
2. Marcá lo que querés en el **árbol** de carpetas y entradas: marcar una carpeta marca todo lo que tiene adentro, y podés destildar entradas sueltas o subcarpetas enteras, a cualquier profundidad (una carpeta con solo algunas marcadas aparece a medias). Hay **Marcar todas**, **Desmarcar todas**, **Expandir todo**, **Contraer todo**, un buscador y un contador de entradas marcadas. Si es un cuaderno personal, elegí solo las tuyas; si es para la familia, la carpeta compartida.
3. Elegí el **papel**: A5 (tipo cuaderno) o A4. Marcá **Formato compacto** si querés ahorrar hojas (letra chica, dos columnas). Decidí si querés **Portada**, **Índice** y el renglón de **Notas**.
4. Tocá **Armar PDF**. Si GPG pide la frase, escribila. Esperá a que termine de leer.
5. En «Cuaderno listo»: **Abrir para imprimir** (se abre en el visor de PDF; imprimí desde ahí, incluso varias páginas por hoja) o **Guardar PDF…** (para imprimirlo desde otra computadora).
6. Guardá el papel bajo llave. Si guardaste el PDF, borralo y vaciá la papelera cuando termines.

**Detalles**
- Arma un **PDF para imprimir** con tus claves, pensado como respaldo en papel que no depende de GPG, del disco ni de ningún programa.
- Elegís qué incluir en un árbol con casillas (todo por defecto, hasta el nivel de entradas sueltas), el papel (**A5** para cuaderno o **A4**) y si querés el renglón «Notas» en cada entrada.
- Tiene portada y **índice con número de página** (los dos se pueden quitar con sus casillas), fecha y versión al pie de cada hoja, letra monoespaciada grande que distingue 0/O y 1/l/I, la clave (primera línea) en negrita y un renglón para anotar cambios a mano.
- Lee las entradas con GPG (si pide la frase, escribila). El PDF se arma en **memoria** (`/dev/shm`, permisos solo tuyos) y se borra solo al cerrar Claves.
- **Formato compacto**: letra más chica, dos columnas por hoja y entradas pegadas (sin renglón de notas por defecto). Con 271 entradas, el cuaderno A5 pasa de unas 55 páginas a 13. Después podés imprimirlo varias páginas por hoja.
- **Marcar todas / Desmarcar todas**, **Expandir / Contraer todo** y un buscador para elegir rápido, con el conteo de entradas marcadas.
- **Guardar PDF…** lo copia donde elijas (con permisos solo para vos). **Abrir para imprimir** lo muestra en el visor de PDF.
- Cuidado: el papel (y el PDF) tienen las claves en claro. Guardalo bajo llave, destruilo cuando lo reemplaces y, si guardaste el PDF, borralo y vaciá la papelera. Si la impresora es de red, el texto viaja sin cifrar.
- La ventana te dice cuándo fue el último cuaderno y te avisa si pasaron más de 90 días: conviene reimprimirlo cada tres meses.
- Las entradas que no se puedan leer se listan al final; no entran al cuaderno.

## Crear una carpeta (botón Nueva carpeta)
- Está arriba, al lado de **Nueva**. Abre un formulario con **Dentro de** (la carpeta donde va a colgar) y **Nombre**.
- **Dentro de** arranca en la carpeta que tengas elegida; si tenías una entrada elegida, en la carpeta de esa entrada; si no había nada elegido, en la raíz. Podés elegir otra de la lista o la raíz.
- El nombre puede llevar subcarpetas, por ejemplo «Bancos/Galicia».
- Debajo siempre dice «Se va a crear en: …» con la ruta completa.
- Al crearla queda elegida en la lista. (Una carpeta vacía existe en tu disco, pero git la registra recién cuando tiene alguna entrada adentro.)

## Generador de claves
- **Longitud total**: de 4 a 256 caracteres.
- **Mayúsculas, minúsculas, números, especiales**: tildá los tipos que querés y, para cada uno, el **mínimo** de caracteres de ese tipo. El resto se completa al azar con los tipos activados.
- **Especiales permitidos**: la lista de símbolos que puede usar (editable). Algunos sitios no aceptan ciertos símbolos: sacalos de acá.
- **Evitar caracteres que se confunden**: quita O, 0, o, I, l, 1, |, comillas. Útil si vas a leer o tipear la clave a mano.
- **Otra**: genera otra clave con los mismos parámetros. También se genera una nueva sola cada vez que cambiás algo.
- **Generar** usa exactamente la clave que ves en la vista previa. **Valores originales** restablece la configuración. Tu última configuración se recuerda.
- Si la configuración es imposible (por ejemplo, mínimos que suman más que la longitud) lo avisa en rojo.
- Se usa un generador aleatorio seguro del sistema (módulo `secrets` de Python).

## Medidor de fortaleza
- **Entropía (bits)**: mide cuántas combinaciones posibles tiene una clave generada al azar: longitud × log2(cantidad de caracteres posibles). Cada bit de más duplica el trabajo de quien intente adivinarla. 40 bits ≈ 1,1 billones de combinaciones.
- La barra y la palabra: menos de 40 bits muy débil · 40–60 débil · 60–80 aceptable · 80–100 fuerte · más de 100 muy fuerte.
- **Tiempo medio de fuerza bruta**: lo que tardaría en promedio (la mitad de las combinaciones) alguien que prueba todas, suponiendo 10.000 millones de intentos por segundo. Es una cuenta de aritmética, no hay ninguna computadora probando nada.
- Ese supuesto es muy exigente (equivale a una placa de video potente contra un sitio con protección débil). Contra sitios con buena protección, o contra tu propio almacén (cuya frase GPG se procesa con muchas repeticiones), harían falta muchísimos más años.
- Solo vale para claves generadas al azar. Una clave inventada por una persona («Galicia2024!») es mucho más débil de lo que cuentan sus caracteres. Por eso conviene usar el generador.

## Mover / renombrar
- Elegí una entrada o carpeta y tocá **Mover / renombrar**.
- **Nombre**: cambialo para renombrar (sin «/»).
- **Carpeta de destino**: elegila en el árbol (arranca en la carpeta actual). Al mover una carpeta no se ofrecen ella misma ni sus subcarpetas.
- **Crear carpeta…**: crea una carpeta nueva dentro de la que tengas elegida y la deja seleccionada. (Una carpeta vacía existe en tu disco, pero git la registra recién cuando tiene alguna entrada adentro.)
- «Quedará en: …» muestra el resultado final. Si ya existe algo con ese nombre en el destino, no mueve.
- Mover una carpeta con `pass mv` vuelve a cifrar las entradas para la llave de la carpeta de destino (por ejemplo, si una carpeta compartida usa otra llave). Después comprueba que el origen desapareció y el destino existe.

## Borrar
- **Borrar** pide confirmación e indica cuántas entradas se pierden si es una carpeta. Solo se recupera desde una copia de seguridad o desde el historial de git del almacén.

## Formato (plantilla)
- El botón **Formato** edita el texto que se sugiere al crear una entrada (por defecto: clave / password, usuario, # fecha, # comentarios). Cada persona tiene el suyo.
- **Volver al original** restablece la plantilla de fábrica. No puede quedar vacía.
- Se guarda en ~/.config/claves/plantilla.txt.

## Copia de seguridad y Restaurar
- **Copia de seguridad** pregunta dónde guardar y crea un archivo .tar.gz con todo el almacén (entradas cifradas, .gpg-id e historial git). Después lo abre y verifica que tenga las mismas entradas.
- La copia sigue cifrada: sirve solo con tu llave GPG. Aun así, guardala en un lugar seguro (otro disco, pendrive) y no la subas a servicios públicos.
- **Restaurar** pregunta de dónde leer, revisa el archivo (rechaza rutas raras o enlaces peligrosos) y te muestra cuántas entradas tiene la copia contra las que tenés. Tu almacén actual **no se borra**: queda al lado con el nombre «…antes_de_restaurar_fecha», por si querés volver atrás.
- Conviene hacer una copia antes de cambios grandes (mover muchas entradas, restaurar, borrar carpetas).

## Sincronizar
- Solo está disponible si la carpeta del almacén es un repositorio git (`pass git init`) y tiene un remoto configurado; si no, el botón aparece gris (con la razón en el cuadro que sale al pasar el mouse). Hace `git pull --rebase` y `git push`. Si hay un conflicto lo informa y no toca nada más.
- Los cambios hechos con Claves se guardan en el historial de git del almacén (lo hace `pass`).

## Preguntas frecuentes
- **¿Por qué me pide la frase de GPG?** Porque el agente de GPG olvida la frase después de un rato (configurable en gpg-agent). Es de GPG, no de Claves.
- **Dice «esta entrada cambió en el disco…»**: alguien o algo la modificó después de que la abriste. Copiá tu texto, tocá «Recargar», abrila de nuevo y volvé a aplicar tu cambio.
- **No encuentro «Sincronizar» activo**: tu almacén no tiene remoto de git configurado.
- **¿Dónde se guardan mis ajustes?** En ~/.config/claves/ (plantilla.txt y generador.json). No contienen claves.
- **Probar sin riesgo**: `python3 claves.py --store RUTA` usa otro almacén (por ejemplo una copia) en lugar del real.

## Seguridad
- Las claves viven solo en tu almacén de `pass`, cifradas con GPG. Claves las descifra únicamente cuando mirás una entrada.
- El texto descifrado está en pantalla mientras la entrada esté abierta; cerrá la ventana o elegí otra entrada al terminar.
- Sin garantía: hacé una copia de seguridad antes de usarla por primera vez con tu almacén real.

## Hacia dónde va (roadmap)
Ideas anotadas, todavía sin hacer (el orden puede cambiar):
- **Bloqueo por pérdida de foco:** si la ventana pasa un rato sin foco, se bloquea y hay que escribir de nuevo la frase de GPG (con 0 = apagado).
- **Exportar a texto plano** para migrar a otro sistema: por defecto cifrado con otra frase; también CSV (Bitwarden, KeePass, navegador) y texto legible, estos con confirmación y aviso de borrar el archivo después.
- **Recordatorio automático** dentro de la app para reimprimir el cuaderno cada tres meses, e **imprimir directo** desde la app.
- **Respaldo en papel de la llave GPG** (paperkey o código QR): el cuaderno cubre las claves, pero no la llave; sin llave y sin frase, el almacén no se abre.
- **Interfaz en varios idiomas**, empezando por español e inglés.
- **Guías** para preparar GPG y para sincronizar con GitHub (repositorio privado).
- Menú del botón secundario en la lista, arrastrar entradas a una carpeta y mover varias a la vez.
La lista viva está en PENDIENTES.md del proyecto.

## Proyecto, código y contacto
- Código, versiones y errores: https://github.com/camammoli/claves-app
- Licencia MIT: se puede usar, copiar y modificar libremente.
- Idea, pedidos y pruebas: Carlos Mammoli. Programada con ayuda de Claude (Anthropic). Beta tester: Eliana Noelia Gómez.
