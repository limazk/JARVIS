"""Miniaba flutuante independente do processo de voz do JARVIS (Linux).

Uso: .venv/bin/python mini_monitor.py
Requer tkinter no Python do ambiente. Não abre microfone, Ollama ou LLM.
"""
from __future__ import annotations

import subprocess
import sys
import time
import tkinter as tk
from tkinter import font as tkfont

from core.activity import read_status

BG = "#09131f"
CARD = "#102436"
ACCENT = "#29d8ee"
TEXT = "#eef8ff"
MUTED = "#95adbd"
GREEN = "#50e4a0"
ORANGE = "#ffc56b"
WIDTH = 340
COMPACT_HEIGHT = 238
EXPANDED_HEIGHT = 370

LABELS = {
    "iniciando": "Inicializando...",
    "aguardando": "Aguardando 'Jarvis'",
    "ouvindo": "Ouvindo comando...",
    "processando": "Processando solicitação...",
    "respondendo": "Respondendo por voz...",
    "desligando": "Encerrando...",
    "erro": "Erro no assistente",
}


def service_active(name: str) -> bool:
    """Consulta systemd --user sem levantar um segundo JARVIS."""
    try:
        result = subprocess.run(
            ["systemctl", "--user", "is-active", "--quiet", name],
            timeout=1.0, capture_output=True, check=False,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class MiniMonitor:
    def __init__(self) -> None:
        self.window = tk.Tk()
        self.window.title("JARVIS — monitor")
        self.window.configure(bg=BG)
        self.window.geometry(f"{WIDTH}x{COMPACT_HEIGHT}+80+110")
        self.window.resizable(False, False)
        self.window.attributes("-topmost", True)
        self.window.protocol("WM_DELETE_WINDOW", self.window.destroy)
        self.expanded = False
        self.pinned = True
        self._drag = None
        self._last_heartbeat = 0.0
        self._service_online = False
        self._rotina_online = False
        self._state = "offline"

        header = tk.Frame(self.window, bg=BG, padx=15, pady=9)
        header.pack(fill="x")
        self._drag_handle = header
        title = tk.Label(header, text="◈  J A R V I S", fg=TEXT, bg=BG,
                         font=("DejaVu Sans", 15, "bold"))
        title.pack(side="left")
        self._bind_drag(header, title)

        self.pin_button = self._button(header, "📌", self.toggle_pin)
        self.pin_button.pack(side="right", padx=(8, 0))
        self._button(header, "×", self.window.destroy).pack(side="right")
        self.badge = tk.Label(header, text="● Verificando", bg=BG,
                              fg=MUTED, font=("DejaVu Sans", 9, "bold"))
        self.badge.pack(side="right", padx=(0, 10))

        body = tk.Frame(self.window, bg=CARD, padx=15, pady=13)
        body.pack(fill="x", padx=11)
        self.state_label = tk.Label(
            body, text="Verificando serviço...", bg=CARD,
            fg=ACCENT, font=("DejaVu Sans", 12, "bold"),
            anchor="w"
        )
        self.state_label.pack(fill="x")
        self.description_label = tk.Label(
            body, text="Monitor independente do microfone", bg=CARD,
            fg=MUTED, font=("DejaVu Sans", 9),
            anchor="w", justify="left", wraplength=287
        )
        self.description_label.pack(fill="x", pady=(8, 6))

        # Barras gráficas decorativas: não simulam volume real do microfone.
        bars = tk.Frame(body, bg=CARD)
        bars.pack(fill="x", pady=3)
        for index in range(36):
            height = 4 + ((index * 17 + index * index * 7) % 22)
            tk.Frame(bars, bg=ACCENT, width=4, height=height).pack(
                side="left", padx=2, anchor="center"
            )

        footer = tk.Frame(self.window, bg=BG, padx=14, pady=11)
        footer.pack(fill="x")
        self.rotina_label = tk.Label(
            footer, text="ROTINA: verificando", bg=BG, fg=MUTED,
            font=("DejaVu Sans", 9)
        )
        self.rotina_label.pack(side="left")
        self.expand_button = self._button(footer, "Detalhes ▾", self.toggle_details)
        self.expand_button.pack(side="right")

        self.details = tk.Frame(self.window, bg=BG, padx=16, pady=5)
        self.last_update = tk.Label(
            self.details, bg=BG, fg=MUTED, anchor="w", justify="left",
            font=("DejaVu Sans", 9)
        )
        self.last_update.pack(fill="x", pady=(4, 4))
        self.pid_label = tk.Label(
            self.details, bg=BG, fg=MUTED, anchor="w",
            font=("DejaVu Sans", 9)
        )
        self.pid_label.pack(fill="x", pady=(4, 4))
        self.help_label = tk.Label(
            self.details, bg=BG, fg=MUTED, justify="left", anchor="w",
            wraplength=300, text="A miniaba só mostra atividade publicada pelo serviço.\n"
            "Fechar esta janela não desliga o JARVIS.",
            font=("DejaVu Sans", 9)
        )
        self.help_label.pack(fill="x", pady=(4, 4))

        self.refresh()

    @staticmethod
    def _button(parent, label: str, action):
        return tk.Button(
            parent, text=label, command=action, fg=ACCENT,
            bg=BG, activeforeground=TEXT, activebackground=CARD,
            bd=0, cursor="hand2", font=("DejaVu Sans", 10),
            highlightthickness=0
        )

    def _bind_drag(self, *widgets) -> None:
        for widget in widgets:
            widget.bind("<Button-1>", self.start_drag)
            widget.bind("<B1-Motion>", self.drag)

    def start_drag(self, event) -> None:
        self._drag = (event.x_root - self.window.winfo_x(),
                      event.y_root - self.window.winfo_y())

    def drag(self, event) -> None:
        if self._drag is None:
            return
        x, y = self._drag
        self.window.geometry(f"+{max(0, event.x_root - x)}+{max(0, event.y_root - y)}")

    def toggle_pin(self) -> None:
        self.pinned = not self.pinned
        self.window.attributes("-topmost", self.pinned)
        self.pin_button.configure(text="📌" if self.pinned else "◇")

    def toggle_details(self) -> None:
        self.expanded = not self.expanded
        if self.expanded:
            self.details.pack(fill="x", pady=(0, 4))
        else:
            self.details.pack_forget()
        self.window.geometry(
            f"{WIDTH}x{EXPANDED_HEIGHT if self.expanded else COMPACT_HEIGHT}"
        )
        self.expand_button.configure(text="Recolher ▴" if self.expanded else "Detalhes ▾")

    def refresh(self) -> None:
        now = time.monotonic()
        if now - self._last_heartbeat >= 4:
            self._service_online = service_active("jarvis.service")
            self._rotina_online = service_active("jarvis-rotina.service")
            self._last_heartbeat = now
        status = read_status()
        if not self._service_online:
            state, description = "offline", "Serviço jarvis.service desligado"
        else:
            state = str(status.get("state", "iniciando"))
            description = str(status.get("description") or "Aguardando atualização")
            # Estado somente do processo presente. Nunca exibir atividade
            # de um processo anterior após reiniciar o serviço.
            try:
                pid = int(status.get("pid", 0))
                if pid <= 0 or not ( __import__("pathlib").Path("/proc") / str(pid)).exists():
                    state, description = "iniciando", "Aguardando estado do novo processo"
            except (TypeError, ValueError):
                state, description = "iniciando", "Aguardando estado do novo processo"

        self.badge.configure(
            text="● Ativo" if self._service_online else "● Desligado",
            fg=GREEN if self._service_online else MUTED,
        )
        self.state_label.configure(text=LABELS.get(state, "Estado indisponível"),
                                   fg=ACCENT if self._service_online else ORANGE)
        self.description_label.configure(text=description)
        self.rotina_label.configure(
            text="● ROTINA online" if self._rotina_online else "○ ROTINA offline",
            fg=GREEN if self._rotina_online else MUTED,
        )
        timestamp = status.get("timestamp")
        self.last_update.configure(
            text=("Última mudança: " + time.strftime("%H:%M:%S", time.localtime(timestamp)))
            if isinstance(timestamp, (int, float)) and self._service_online
            else "Última mudança: indisponível"
        )
        self.pid_label.configure(
            text="Processo JARVIS: " + str(status.get("pid", "?"))
            if self._service_online else "Processo JARVIS: parado"
        )
        self.window.after(1000, self.refresh)

    def run(self) -> None:
        self.window.mainloop()


if __name__ == "__main__":
    try:
        MiniMonitor().run()
    except tk.TclError as exc:
        print(f"Miniaba indisponível: {exc}", file=sys.stderr)
        raise SystemExit(1)
