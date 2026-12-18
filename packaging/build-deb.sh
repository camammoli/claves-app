#!/bin/sh
# Arma claves_<versión>_all.deb en ./dist (no necesita root: usa fakeroot si está). Uso: packaging/build-deb.sh
set -e
AQUI="$(cd "$(dirname "$0")/.." && pwd)"
VER=$(sed -n "s/^VERSION = '\(.*\)'/\1/p" "$AQUI/claves.py")
TMP=$(mktemp -d); P="$TMP/claves_${VER}_all"
install -d "$P/DEBIAN" "$P/usr/lib/claves" "$P/usr/bin" "$P/usr/share/applications" "$P/usr/share/pixmaps" "$P/usr/share/doc/claves"
install -m 644 "$AQUI/claves.py" "$AQUI/claves.png" "$P/usr/lib/claves/"
printf '#!/bin/sh\nexec python3 /usr/lib/claves/claves.py "$@"\n' > "$P/usr/bin/claves"; chmod 755 "$P/usr/bin/claves"
install -m 644 "$AQUI/claves.png" "$P/usr/share/pixmaps/claves.png"
cat > "$P/usr/share/applications/claves.desktop" <<D
[Desktop Entry]
Type=Application
Name=Claves
Comment=Almacén de claves (pass) con cuaderno impreso
Exec=claves
Icon=claves
Terminal=false
Categories=Utility;Security;
D
install -m 644 "$AQUI/README.md" "$AQUI/AYUDA.md" "$P/usr/share/doc/claves/"
gzip -9n -c "$AQUI/CHANGELOG.md" > "$P/usr/share/doc/claves/CHANGELOG.md.gz"
printf 'claves (%s) unstable; urgency=low\n\n  * Versión %s. Historial completo en CHANGELOG.md.gz.\n\n -- Carlos Mammoli <camammoli@users.noreply.github.com>  %s\n' "$VER" "$VER" "$(date -R)" | gzip -9n > "$P/usr/share/doc/claves/changelog.gz"
cat > "$P/usr/share/doc/claves/copyright" <<C
Claves - (c) 2026 Carlos Mammoli - MG Digital
Licencia MIT. Texto completo: https://opensource.org/license/mit
Código: https://github.com/camammoli/claves-app
C
SIZE=$(du -sk "$P/usr" | cut -f1)
cat > "$P/DEBIAN/control" <<C
Package: claves
Version: $VER
Section: utils
Priority: optional
Architecture: all
Depends: python3, python3-gi, python3-cairo, gir1.2-gtk-3.0, pass, gnupg
Recommends: git, xdg-utils, evince | okular | atril | xpdf
Installed-Size: $SIZE
Maintainer: Carlos Mammoli <camammoli@users.noreply.github.com>
Homepage: https://github.com/camammoli/claves-app
Description: ventana simple para el almacén de claves de «pass», con cuaderno impreso
 Reemplazo de QtPass: lee siempre el disco, verifica cada guardado y no
 pisa cambios ajenos. Copia clave y usuario, genera claves, mueve carpetas,
 hace copias de seguridad y arma un cuaderno de claves en PDF (A5/A4) para
 imprimir como respaldo en papel. No tiene criptografía propia: usa pass, GPG y git.
C
mkdir -p "$AQUI/dist"
if command -v fakeroot >/dev/null; then fakeroot dpkg-deb --build "$P" "$AQUI/dist/" >/dev/null; else dpkg-deb --root-owner-group --build "$P" "$AQUI/dist/" >/dev/null; fi
rm -rf "$TMP"; echo "Listo: dist/claves_${VER}_all.deb"
