# Pendientes

Ideas pedidas para más adelante (no hechas):

- [ ] **Bloqueo por pérdida de foco** (pedido 18/12): parámetro en Configuración, en segundos. **0 = apagado.** Si la ventana pierde el foco durante N segundos, la app se **bloquea**: oculta lo que se ve, y además hace que `pass` no revele las claves hasta volver a ingresar la frase GPG (olvidar la frase en gpg-agent, por ejemplo con `gpgconf --reload gpg-agent` o `gpg-connect-agent reloadagent`). Es distinto del «Ocultar los datos tras N s sin tocar teclado ni mouse» que ya existe (ese cuenta inactividad, no foco, y no toca gpg-agent). Decidir: qué pasa con una edición sin guardar al bloquear, y si pide la frase de nuevo al volver.
- [ ] **Publicar el lanzamiento en Reddit** (guía acordada 18/12; Carlos ya tiene cuenta nueva): 1) calentar la cuenta unos días (comentar en r/linuxespanol sin promocionar, perfil completo); 2) leer reglas de cada comunidad (autopromoción, flair, karma/antigüedad mínimos); 3) una sola comunidad y una sola vez: primero r/linuxespanol en español, unos días después r/debian en inglés, nunca lo mismo en varios lados el mismo día; 4) decir que sos el autor, usar los textos de ~/Escritorio/claves-lanzamiento/mensajes-lanzamiento.md (historia del papel + enlace al repo + 1–2 capturas de docs/img); 5) quedarse un par de horas contestando comentarios, aceptar críticas (sobre todo de seguridad) y arreglar errores reales; 6) día de semana a la tarde/noche (hora Argentina); no dar datos personales en los comentarios.

- [ ] **Documentación: instalar y preparar GPG** (pedido 18/12): crear la llave (`gpg --full-generate-key`), elegir frase, `pass init`, copia de seguridad de la llave (y papel), usar `pass` por primera vez, qué hacer si se pierde la frase.
- [ ] **Documentación: habilitar GitHub para sincronizar** (pedido 18/12): repo PRIVADO, llave SSH, `pass git init`/remoto, primer push, qué se sube (solo archivos cifrados) y cómo usar el botón Sincronizar; advertencia de nunca usar un repo público.

- [ ] **App bilingüe / multilingüe** (pedido 18/12): empezar por español + inglés (gettext, cadenas fuera del código, idioma automático según el sistema y elegible en Configuración); después otros idiomas. Va despacio.
- [ ] Video corto (5 min) para el canal de YouTube mostrando el cuaderno impreso.
- [ ] Página del proyecto en mammoli.ar con capturas.
- [ ] Difusión: comunidades de `pass`, r/linuxespanol, r/linux, Mastodon, foros de Debian/Ubuntu en español; repetir cuando salga una versión importante.
- [ ] Publicar el .deb en un repositorio APT propio (hoy se baja desde Releases) y/o empaquetar para Flatpak/AUR.

- [ ] **Exportar a texto plano** para migrar a otro sistema (propuesto 18/12): por defecto un archivo cifrado con otra frase; también CSV (Bitwarden/KeePass/navegador) y texto legible, estos últimos con confirmación y aviso de borrar el archivo después; elegir carpetas; permisos 0600.
- [ ] Recordatorio automático (en la app) de reimprimir el cuaderno cada 3 meses, al abrir Claves.
- [ ] Cuaderno: impresión directa desde la app (hoy se guarda el PDF o se abre en el visor).
- [ ] Respaldo en papel de la **llave GPG** (paperkey / QR) además de las claves.

- [ ] Menú del botón secundario en la lista (Copiar clave, Editar, Mover, Borrar, Nueva en esta carpeta).
- [ ] Arrastrar una entrada a una carpeta para moverla (mismo `pass mv` con verificación).
- [ ] Mover por lotes (varias entradas a la vez).
- [ ] Probar con más usuarios/almacenes reales y con distintos pinentry.

Descartado por ahora: soltar un archivo de texto sobre una entrada.
