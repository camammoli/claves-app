#!/bin/sh
# Instala el acceso en el menú de aplicaciones (solo para tu usuario). Uso: ./instalar.sh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/share/applications"
mkdir -p "$DEST"
sed "s|@DIR@|$DIR|g" "$DIR/claves.desktop" > "$DEST/claves.desktop"
update-desktop-database "$DEST" 2>/dev/null || true
echo "Listo: buscá «Claves» en el menú de aplicaciones."
