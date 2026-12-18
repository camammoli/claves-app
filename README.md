# Claves

Ventana (GTK3) para el almacén de [`pass`](https://www.passwordstore.org/) en Linux (probada en Debian). Nació como reemplazo de QtPass,
que al mover entradas entre carpetas no refrescaba: dejaba editar entradas que ya no estaban o no guardaba los cambios.

**Cómo evita eso:** no guarda copia del árbol; lee el disco al abrir, al volver a la ventana y después de cada acción. Al guardar,
verifica releyendo y no pisa si la entrada cambió o ya no existe (el texto queda en pantalla). Todo lo hace el comando `pass`
(GPG, recifrado, `mv`, `rm`) y git: la app **no tiene criptografía propia** ni guarda claves en ningún otro lado.
La clave (o el usuario, que es la segunda línea) se copia al portapapeles y se borra sola a los 45 segundos; el tiempo se elige en Configuración, donde también se puede ocultar el contenido tras un rato sin actividad.

## Qué hace
- Árbol de carpetas y entradas; un clic en una entrada la muestra; buscador.
- Crear (con selector de carpeta), editar, mover/renombrar (árbol de carpetas + «Crear carpeta»), borrar con confirmación.
- **Generador de claves** configurable, con medidor de fortaleza y tiempo estimado de fuerza bruta.
- **Formato**: plantilla editable que se sugiere en las entradas nuevas.
- **Cuaderno impreso**: PDF (A5/A4) con portada, índice con páginas y un renglón de notas por entrada, armado en memoria; es el respaldo en papel que no depende de GPG.
- **Copia de seguridad** (`.tar.gz` verificado) y **Restaurar** (valida el archivo; nunca borra lo actual, lo deja al lado).
- **Sincronizar** (`git pull --rebase` + `git push`, si el almacén tiene remoto) **Ayuda** (F1) y **Acerca de**.

## Instalar (Debian/Ubuntu)
    sudo apt install pass git python3-gi gir1.2-gtk-3.0
    git clone https://github.com/camammoli/claves-app.git && cd claves-app
    python3 claves.py                # usa ~/.password-store (o PASSWORD_STORE_DIR)
    python3 claves.py --store RUTA   # otro almacén (para probar sobre una copia)
    ./instalar.sh                    # opcional: acceso «Claves» en el menú de aplicaciones

Requiere un almacén ya creado con `pass init` y una llave GPG con agente/pinentry funcionando.

## Pruebas
    python3 tests/test_store.py      # almacén descartable con llave GPG de prueba; NO toca tu almacén real
La lógica (guardar con verificación, mover, borrar, copia/restauración, plantilla, generador) tiene pruebas automáticas.
La ventana se probó a mano con un almacén de prueba.

## Archivos de configuración (por usuario)
- `~/.config/claves/plantilla.txt` — formato sugerido.
- `~/.config/claves/generador.json` — última configuración del generador.
(Se puede cambiar la carpeta con `CLAVES_CONFIG_DIR`.)

## Seguridad: lo que conviene saber
- Una copia de seguridad es una copia del almacén **cifrado**: protegela igual que el almacén (sirve solo con tu llave GPG).
- El tiempo de fuerza bruta es una estimación para claves **generadas al azar**, a 10.000 millones de intentos por segundo.
- Sin garantía. Hacé una copia de seguridad antes de usarla por primera vez con tu almacén real.

## Documentación
- [AYUDA.md](AYUDA.md) — la ayuda completa (la misma que muestra el botón **Ayuda** / tecla F1).
- [CHANGELOG.md](CHANGELOG.md) — historial de versiones.
- [PENDIENTES.md](PENDIENTES.md) — ideas para más adelante.

## Licencia y autoría
MIT (ver [LICENSE](LICENSE)). Idea, pedidos y pruebas: Carlos Mammoli. Programada con ayuda de Claude (Anthropic). Beta tester: Eliana Noelia Gómez.
