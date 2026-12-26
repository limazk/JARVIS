#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
BIN_DIR="$HOME/.local/bin"
mkdir -p "$APP_DIR" "$BIN_DIR"

if [[ ! -f "$DIR/.venv/bin/python" ]]; then
  "$PYTHON" -m venv "$DIR/.venv"
fi
"$DIR/.venv/bin/python" -m pip install --upgrade pip
"$DIR/.venv/bin/python" -m pip install "pywebview>=5,<7" "qtpy>=2,<3" "PySide6>=6,<7"

cat > "$BIN_DIR/rotina-desktop" <<EOF
#!/usr/bin/env bash
exec "$DIR/.venv/bin/python" "$DIR/desktop.py" "\$@"
EOF
chmod +x "$BIN_DIR/rotina-desktop"

cat > "$APP_DIR/rotina.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ROTINA
Comment=Painel de rotina, finanças e negócios
Exec=$BIN_DIR/rotina-desktop
Terminal=false
Categories=Office;Utility;
StartupNotify=true
Icon=$DIR/rotina-icon.svg
EOF

# Atalho clicável na área de trabalho, quando a pasta existir.
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
if [[ -n "$DESKTOP_DIR" && -d "$DESKTOP_DIR" ]]; then
  cp "$APP_DIR/rotina.desktop" "$DESKTOP_DIR/ROTINA.desktop"
  chmod +x "$DESKTOP_DIR/ROTINA.desktop"
  echo "Atalho criado em: $DESKTOP_DIR/ROTINA.desktop"
fi

echo "ROTINA instalado. Abra 'ROTINA' pelo menu de aplicativos."
echo "Atualização automática: consulta a branch main ao abrir, apenas em checkout Git limpo."
echo "ROTINA usa PySide6/Qt no desktop, sem depender de bindings GTK no venv."
