# Claves

Ventana (GTK3) para el almacén de [`pass`](https://www.passwordstore.org/) en Linux (probada en Debian). Nació como reemplazo de QtPass,
que al mover entradas entre carpetas no refrescaba: dejaba editar entradas que ya no estaban o no guardaba los cambios.

**Cómo evita eso:** no guarda copia del árbol; lee el disco al abrir, al volver a la ventana y después de cada acción. Al guardar,
verifica releyendo y no pisa si la entrada cambió o ya no existe (el texto queda en pantalla). Todo lo hace el comando `pass`
(GPG, recifrado, `mv`, `rm`) y git: la app **no tiene criptografía propia** ni guarda claves en ningún otro lado.
La clave (o el usuario, que es la segunda línea) se copia al portapapeles y se borra sola a los 45 segundos; el tiempo se elige en Configuración, donde también se puede ocultar el contenido tras un rato sin actividad.

**Repositorio y descargas:** https://github.com/camammoli/claves-app (espejo: https://codeberg.org/camammoli/claves-app) · Licencia MIT.

## Por qué el cuaderno impreso
Un almacén cifrado depende de la llave GPG, de su frase y de que el disco siga existiendo: si falla una, se pierden todas las claves juntas.
Una copia en papel no depende de nada de eso. En la práctica (la de esta familia), el cuaderno impreso permitió recuperar un montón de claves
que se daban por perdidas. El botón **Cuaderno** arma ese PDF (A5/A4, compacto opcional, portada e índice opcionales). Va bajo llave y se destruye al reemplazarlo.

## Qué hace
- Árbol de carpetas y entradas; un clic en una entrada la muestra; buscador por nombre.
- Crear entradas (con selector de carpeta), editar, mover/renombrar (árbol de carpetas), borrar con confirmación, y **Nueva carpeta** (cuelga de la elegida o de la raíz).
- **Copiar clave** y **Copiar usuario** al portapapeles, que se borra solo a los N segundos.
- **Generador de claves** configurable, con medidor de fortaleza y tiempo estimado de fuerza bruta.
- **Formato**: plantilla editable que se sugiere en las entradas nuevas.
- **Configuración**: segundos de portapapeles y ocultar los datos tras un rato sin actividad.
- **Cuaderno impreso**: PDF (A5/A4) con portada e índice opcionales, formato compacto en dos columnas, renglón de notas y selección en árbol (a cualquier profundidad); armado en memoria. Es el respaldo en papel que no depende de GPG.
- **Copia de seguridad** (`.tar.gz` verificado) y **Restaurar** (valida el archivo; nunca borra lo actual, lo deja al lado).
- **Sincronizar** (`git pull --rebase` + `git push`, si el almacén tiene remoto), **Ayuda** (F1) y **Acerca de**.

## Capturas
![Ventana principal](docs/img/principal.png)

Modo compacto, para pantallas chicas (se activa solo si la pantalla es menor que 1280×720, o a mano en Configuración):

![Ventana en modo compacto](docs/img/principal-compacto.png)

| Armar el cuaderno | Una página del cuaderno | Formato compacto (dos columnas) |
|---|---|---|
| ![Ventana del cuaderno](docs/img/cuaderno-ventana.png) | ![Página del cuaderno](docs/img/cuaderno-pagina.png) | ![Cuaderno compacto](docs/img/cuaderno-compacto.png) |

(Datos de ejemplo inventados; las capturas se hicieron con un almacén de prueba.)

## Instalar con el paquete .deb (lo más fácil)
Bajá `claves_<versión>_all.deb` de [Releases en GitHub](https://github.com/camammoli/claves-app/releases) (o del espejo en [Codeberg](https://codeberg.org/camammoli/claves-app/releases)) e instalalo:

    sudo apt install ./claves_0.4.10_all.deb

(trae como dependencias `pass`, `gnupg`, `python3-gi`, `python3-cairo` y GTK 3). Después buscá «Claves» en el menú. Para armar el `.deb` vos mismo: `packaging/build-deb.sh`.

### Desde el código
    sudo apt install pass git gnupg python3-gi python3-cairo gir1.2-gtk-3.0
    git clone https://github.com/camammoli/claves-app.git && cd claves-app   # o desde https://codeberg.org/camammoli/claves-app
    python3 claves.py                # usa ~/.password-store (o PASSWORD_STORE_DIR)
    python3 claves.py --store RUTA   # otro almacén (para probar sobre una copia)
    ./instalar.sh                    # opcional: acceso «Claves» en el menú de aplicaciones

Requiere un almacén ya creado con `pass init` y una llave GPG con agente/pinentry funcionando.

## Preguntas frecuentes
**Al instalar el .deb dice «E: Unsupported file … given on commandline».** Casi siempre es que el archivo no está en la carpeta donde estás, o que el navegador guardó la página de GitHub en lugar del paquete. Bajalo con `wget` y usá la ruta completa: la solución paso a paso está en [FAQ.md](FAQ.md).

Todas las preguntas (instalación, uso, cuaderno): **[FAQ.md](FAQ.md)**.

## Pruebas
    python3 tests/test_store.py      # almacén descartable con llave GPG de prueba; NO toca tu almacén real
La lógica (guardar con verificación, mover, borrar, copia/restauración, plantilla, generador, opciones, cuaderno en PDF) tiene pruebas automáticas.
La ventana se probó a mano con un almacén de prueba.

## Archivos de configuración (por usuario)
- `~/.config/claves/plantilla.txt` — formato sugerido.
- `~/.config/claves/generador.json` — última configuración del generador.
- `~/.config/claves/opciones.json` — segundos de portapapeles y de ocultar por inactividad.
- `~/.config/claves/cuaderno.json` — fecha del último cuaderno armado (para el aviso de los 90 días).
(Se puede cambiar la carpeta con `CLAVES_CONFIG_DIR`.)

## Seguridad: lo que conviene saber
- Una copia de seguridad es una copia del almacén **cifrado**: protegela igual que el almacén (sirve solo con tu llave GPG).
- El tiempo de fuerza bruta es una estimación para claves **generadas al azar**, a 10.000 millones de intentos por segundo.
- Sin garantía. Hacé una copia de seguridad antes de usarla por primera vez con tu almacén real.

## Documentación
- [AYUDA.md](AYUDA.md) — la ayuda completa (la misma que muestra el botón **Ayuda** / tecla F1).
- [CHANGELOG.md](CHANGELOG.md) — historial de versiones.
- [FAQ.md](FAQ.md) — preguntas frecuentes (instalación, uso, cuaderno).
- [PENDIENTES.md](PENDIENTES.md) — funciones, diseño y documentación previstos.

## Licencia y autoría
MIT (ver [LICENSE](LICENSE)). Idea, pedidos y pruebas: Carlos Mammoli. Programada con ayuda de Claude (Anthropic). Beta tester: Eliana Noelia Gómez.

## Hacia dónde va (roadmap)
Ver [PENDIENTES.md](PENDIENTES.md). Lo próximo: bloqueo por pérdida de foco, exportar a texto plano (cifrado por defecto, CSV para otros gestores), recordatorio para reimprimir el cuaderno,
respaldo en papel de la llave GPG, interfaz bilingüe y guías de GPG y de sincronización con GitHub.
¿Una idea o un error? Abrí un *issue* en https://github.com/camammoli/claves-app/issues
