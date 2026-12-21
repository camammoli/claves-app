# Preguntas frecuentes (FAQ)

Si tu problema no está acá, abrí un *issue*: https://github.com/camammoli/claves-app/issues
(Cada problema nuevo que aparece se suma a esta lista.)

## Instalación

### Al instalar el .deb dice «E: Unsupported file ./claves_0.4.10_all.deb given on commandline»
`apt` no encontró el archivo o lo que bajaste no es un paquete. Causas típicas:
1. El archivo está en otra carpeta (por ejemplo `Descargas`) y estás parado en otra. `./` significa «la carpeta donde estoy», y `su` o `sudo` no te cambian de carpeta.
2. El navegador guardó la **página web** de GitHub con nombre `.deb` en lugar del paquete (pesa muy poco, o `file claves_0.4.10_all.deb` dice «HTML document»).

Solución: bajarlo desde la terminal y usar la ruta completa.

    wget https://github.com/camammoli/claves-app/releases/download/v0.4.10/claves_0.4.10_all.deb
    sha256sum claves_0.4.10_all.deb      # tiene que coincidir con el que figura en el Release
    su -c "apt install $PWD/claves_0.4.10_all.deb"

También está en el espejo de Codeberg: `https://codeberg.org/camammoli/claves-app/releases/download/v0.4.10/claves_0.4.10_all.deb`.

(Dentro de `su` ya sos root y no hace falta `sudo`. Si no tenés `wget`, `curl -LO` con la misma dirección hace lo mismo.)

## Uso
### ¿Por qué me pide la frase de GPG?
Porque el agente de GPG olvida la frase después de un rato (configurable en gpg-agent). Es de GPG, no de Claves.

### Dice «esta entrada cambió en el disco…»
Alguien o algo la modificó después de que la abriste. Copiá tu texto, tocá «Recargar», abrila de nuevo y volvé a aplicar tu cambio.

### No encuentro «Sincronizar» activo
Tu almacén no tiene remoto de git configurado.

### ¿Dónde se guardan mis ajustes?
En ~/.config/claves/ (plantilla.txt y generador.json). No contienen claves.

### Probar sin riesgo
`python3 claves.py --store RUTA` usa otro almacén (por ejemplo una copia) en lugar del real.

## Cuaderno impreso

### ¿Por qué imprimir las claves en papel?
Porque un almacén cifrado depende de la llave GPG, de su frase y del disco a la vez: si falla una sola, se pierden todas juntas. El papel no depende de nada de eso. Guardalo bajo llave, reimprimilo cada tres meses y destruilo el viejo.

### ¿El PDF queda guardado en mi compu?
No, salvo que toques «Guardar PDF…». Se arma en memoria (`/dev/shm`) con permisos solo tuyos y se borra al cerrar Claves. Si lo guardás, borralo y vaciá la papelera cuando termines de imprimir.

### Tengo muchas claves y salen muchas hojas
Usá **Formato compacto** (letra más chica, dos columnas, entradas pegadas): con 271 entradas el cuaderno A5 pasa de unas 55 páginas a 13. Después podés imprimirlo varias páginas por hoja.
