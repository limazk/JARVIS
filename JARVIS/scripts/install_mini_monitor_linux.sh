#!/usr/bin/env bash
# Instala a miniaba no autostart da sessão gráfica Linux, sem mexer no serviço JARVIS.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "Ambiente virtual não encontrado: $PY" >&2
  exit 1
fi
if ! "$PY" -c 'import tkinter' >/dev/null 2>&1; then
  echo "Tkinter indisponível neste Python. No Kali, experimente: sudo apt install python3-tk" >&2
  exit 1
fi

mkdir -p "$HOME/.local/bin" "$HOME/.config/autostart"
WRAPPER="$HOME/.local/bin/jarvis-mini-monitor"
cat > "$WRAPPER" <<EOF
#!/usr/bin/env bash
cd "$ROOT" || exit 1
exec "$PY" "$ROOT/mini_monitor.py"
EOF
chmod 755 "$WRAPPER"
cat > "$HOME/.config/autostart/jarvis-mini-monitor.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=JARVIS — Mini Monitor
Comment=Miniaba flutuante de atividades do JARVIS
Exec=$WRAPPER
Terminal=false
X-GNOME-Autostart-enabled=true
Categories=Utility;
EOF

echo "Miniaba instalada. Execute: $WRAPPER"
echo "Ela abrirá automaticamente ao iniciar sua sessão gráfica."
echo "Fechar a miniaba não interrompe o serviço jarvis.service."
