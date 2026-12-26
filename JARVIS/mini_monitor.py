"""JARVIS Mini Monitor V2 — janela flutuante de atividade para Linux.

Interface exclusivamente de leitura. Não cria outra instância do agente,
não inicializa microfone e não envia comandos à IA.
"""
from __future__ import annotations

import math
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path

from core.activity import read_status

# Contraste alto e áreas clicáveis maiores para legibilidade em desktops.
C = {
    "bg": "#000000",
    "panel": "#080808",
    "panel_hover": "#141414",
    "outline": "#222222",
    "cyan": "#63E9F5",
    "cyan_dark": "#163138",
    "text": "#F5F5F7",
    "muted": "#9A9AA2",
    "green": "#6EE7AB",
    "amber": "#FFCB77",
    "red": "#FF7D91",
}
W = 414
H_SMALL = 315
H_LARGE = 465
LABELS = {
    "iniciando": ("Inicializando", "Preparando os serviços do JARVIS"),
    "aguardando": ("Aguardando “Jarvis”", "Pronto para receber uma chamada"),
    "ouvindo": ("Ouvindo comando", "Capturando sua solicitação"),
    "processando": ("Processando", "Interpretando a solicitação"),
    "respondendo": ("Respondendo", "Reproduzindo resposta por voz"),
    "desligando": ("Encerrando", "Liberando recursos"),
    "erro": ("Atenção", "Verifique os registros do serviço"),
    "offline": ("Desligado", "O serviço jarvis.service não está ativo"),
}


def is_running(service_name: str) -> bool:
    """Não altera os serviços; consulta apenas o systemd de usuário."""
    try:
        proc = subprocess.run(
            ["systemctl", "--user", "is-active", "--quiet", service_name],
            capture_output=True, timeout=1, check=False
        )
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class MiniMonitor:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("JARVIS · Monitor de atividades")
        self.root.configure(bg=C["bg"])
        self.root.geometry(f"{W}x{H_SMALL}+90+100")
        self.root.minsize(W, H_SMALL)
        self.root.maxsize(W, H_LARGE)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.pinned = True
        self.expanded = False
        self._drag_origin = None
        self._wave_tick = 0
        self._service_active = False
        self._rotina_active = False
        self._last_service_check = 0.0
        self._state = "offline"
        self._activity = {}
        self._state_entered = time.monotonic()
        self._prior_state = None

        self._build()
        self.refresh_status()
        self.animate_wave()

    @staticmethod
    def text(parent, content, *, size=10, color="text", weight="normal", bg="bg", **kwargs):
        return tk.Label(
            parent, text=content, bg=C.get(bg, bg), fg=C.get(color, color),
            font=("DejaVu Sans", size, weight), **kwargs,
        )

    @staticmethod
    def button(parent, content, command, *, color="muted", bg="bg", size=12):
        return tk.Button(
            parent, text=content, command=command, fg=C[color],
            bg=C[bg], activeforeground=C["cyan"], activebackground=C["panel_hover"],
            relief="flat", borderwidth=0, highlightthickness=0,
            cursor="hand2", padx=6, pady=4,
            font=("DejaVu Sans", size, "bold"),
        )

    def _bind_drag(self, *widgets):
        for widget in widgets:
            widget.bind("<ButtonPress-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._drag)

    def _start_drag(self, event):
        self._drag_origin = (
            event.x_root - self.root.winfo_x(),
            event.y_root - self.root.winfo_y(),
        )

    def _drag(self, event):
        if self._drag_origin:
            dx, dy = self._drag_origin
            self.root.geometry(f"+{max(0, event.x_root - dx)}+{max(0, event.y_root - dy)}")

    def _build(self):
        # Barra superior: área de arraste ampla, pin e fechamento.
        header = tk.Frame(self.root, bg=C["bg"], height=60)
        header.pack(fill="x", padx=15, pady=(9, 1))
        header.pack_propagate(False)

        logo = tk.Canvas(header, width=36, height=36, bg=C["bg"], highlightthickness=0)
        logo.pack(side="left", pady=10)
        logo.create_oval(4, 4, 32, 32, outline=C["cyan"], width=2)
        logo.create_oval(11, 11, 25, 25, outline=C["cyan"], width=1)
        logo.create_polygon(18, 10, 12, 23, 24, 23, fill=C["cyan"])
        self._bind_drag(logo)

        title_frame = tk.Frame(header, bg=C["bg"])
        title_frame.pack(side="left", padx=(8, 0), pady=8)
        title = self.text(title_frame, "JARVIS", size=15, weight="bold", anchor="w")
        title.pack(anchor="w")
        subtitle = self.text(title_frame, "MONITOR EM TEMPO REAL", size=8, color="muted", anchor="w")
        subtitle.pack(anchor="w", pady=(1, 0))
        self._bind_drag(title_frame, title, subtitle, header)

        self.close_btn = self.button(header, "×", self.root.destroy, size=17)
        self.close_btn.pack(side="right")
        self.pin_btn = self.button(header, "◆", self.toggle_pin, size=11, color="cyan")
        self.pin_btn.pack(side="right")

        # Faixa discreta de conexão; não confunde serviço ativo com processamento.
        self.connection = tk.Frame(self.root, bg=C["bg"])
        self.connection.pack(fill="x", padx=19, pady=(2, 9))
        self.connection_dot = self.text(self.connection, "●", size=10, color="muted")
        self.connection_dot.pack(side="left")
        self.connection_label = self.text(self.connection, "Verificando serviço…", size=10, color="muted")
        self.connection_label.pack(side="left", padx=(7, 0))

        self.status_card = tk.Frame(
            self.root, bg=C["panel"], highlightbackground=C["outline"],
            highlightcolor=C["outline"], highlightthickness=1,
        )
        self.status_card.pack(fill="x", padx=13, ipady=7)
        state_row = tk.Frame(self.status_card, bg=C["panel"])
        state_row.pack(fill="x", padx=13, pady=(5, 2))
        self.state_icon = self.text(state_row, "◉", size=16, color="cyan", bg="panel")
        self.state_icon.pack(side="left", padx=(0, 9))
        self.state_label = self.text(
            state_row, "Aguardando “Jarvis”", size=14, weight="bold",
            bg="panel", anchor="w"
        )
        self.state_label.pack(side="left", fill="x")
        self.timer_label = self.text(
            state_row, "00:00", size=9, color="muted", bg="panel", anchor="e"
        )
        self.timer_label.pack(side="right")
        self.description = self.text(
            self.status_card, "Pronto para receber uma chamada",
            size=10, color="muted", bg="panel", anchor="w",
            justify="left", wraplength=350
        )
        self.description.pack(fill="x", padx=15, pady=(1, 7))

        self.wave = tk.Canvas(
            self.status_card, width=370, height=48, bg=C["panel"],
            highlightthickness=0
        )
        self.wave.pack(padx=12, pady=(0, 2))

        bottom = tk.Frame(self.root, bg=C["bg"])
        bottom.pack(fill="x", padx=17, pady=(10, 0))
        self.rotina_badge = self.text(
            bottom, "○ ROTINA", color="muted", size=9, anchor="w"
        )
        self.rotina_badge.pack(side="left")
        self.expand_btn = self.button(
            bottom, "Detalhes  ▾", self.toggle_details, color="cyan", size=10
        )
        self.expand_btn.pack(side="right")

        self.detail_area = tk.Frame(self.root, bg=C["bg"])
        separator = tk.Frame(self.detail_area, height=1, bg=C["outline"])
        separator.pack(fill="x", padx=15, pady=(6, 10))

        self.last_state = self.text(
            self.detail_area, "Etapa atual: —", color="text",
            size=10, anchor="w"
        )
        self.last_state.pack(fill="x", padx=19, pady=(0, 7))
        self.duration = self.text(
            self.detail_area, "Tempo na etapa: 00:00", color="muted",
            size=9, anchor="w"
        )
        self.duration.pack(fill="x", padx=19, pady=(0, 7))
        self.updated_at = self.text(
            self.detail_area, "Atualização: —", color="muted",
            size=9, anchor="w"
        )
        self.updated_at.pack(fill="x", padx=19, pady=(0, 5))
        self.process_id = self.text(
            self.detail_area, "Processo: —", color="muted",
            size=9, anchor="w"
        )
        self.process_id.pack(fill="x", padx=19, pady=(0, 5))
        note = self.text(
            self.detail_area,
            "A miniaba é independente. Fechar não desliga o JARVIS.",
            size=8, color="muted", anchor="w",
            wraplength=350, justify="left"
        )
        note.pack(fill="x", padx=19, pady=(5, 0))

    def toggle_pin(self):
        self.pinned = not self.pinned
        self.root.attributes("-topmost", self.pinned)
        self.pin_btn.configure(text="◆" if self.pinned else "◇")

    def toggle_details(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.detail_area.pack(fill="x", pady=(5, 0))
        else:
            self.detail_area.pack_forget()
        self.root.geometry(f"{W}x{H_LARGE if self.expanded else H_SMALL}")
        self.expand_btn.configure(text="Recolher  ▴" if self.expanded else "Detalhes  ▾")

    @staticmethod
    def _valid_activity(data):
        """Rejeita status de processo antigo e descrições não previstas."""
        if not data or not isinstance(data, dict):
            return False
        try:
            pid = int(data.get("pid", 0))
            if pid < 1 or not (Path("/proc") / str(pid)).exists():
                return False
        except (TypeError, ValueError):
            return False
        return True

    def refresh_status(self):
        now = time.monotonic()
        if now - self._last_service_check > 3.0:
            self._service_active = is_running("jarvis.service")
            self._rotina_active = is_running("jarvis-rotina.service")
            self._last_service_check = now

        activity = read_status()
        if not self._service_active:
            state = "offline"
            description = "O serviço jarvis.service não está ativo"
        elif not self._valid_activity(activity):
            state = "iniciando"
            description = "Conectando ao processo JARVIS…"
        else:
            state = str(activity.get("state", "iniciando"))
            description = str(activity.get("description", "")).strip()
            if state not in LABELS:
                state = "erro"
            if not description:
                description = LABELS[state][1]

        self._activity = activity
        if state != self._prior_state:
            self._state_entered = time.monotonic()
            self._prior_state = state
        self._state = state
        age = max(0, int(time.monotonic() - self._state_entered))
        clock = f"{age // 60:02d}:{age % 60:02d}"
        self.timer_label.configure(text=clock)
        self.duration.configure(text=f"Tempo na etapa: {clock}")
        label, _ = LABELS[state]
        online_color = "green" if self._service_active else "muted"
        self.connection_dot.configure(fg=C[online_color])
        self.connection_label.configure(
            text="SISTEMA ONLINE" if self._service_active else "SISTEMA OFFLINE",
            fg=C[online_color],
        )
        self.state_icon.configure(
            text="◉" if state in {"ouvindo", "processando", "respondendo"} else "◎",
            fg=C["amber"] if state == "erro" else C["cyan"] if state != "offline" else C["muted"],
        )
        self.state_label.configure(text=label, fg=C["text"] if state != "offline" else C["muted"])
        self.description.configure(text=description)
        self.rotina_badge.configure(
            text="● ROTINA  ONLINE" if self._rotina_active else "○ ROTINA  OFFLINE",
            fg=C["green"] if self._rotina_active else C["muted"],
        )
        self.last_state.configure(text=f"Etapa atual: {label}")
        stamp = activity.get("timestamp") if self._service_active else None
        self.updated_at.configure(
            text="Atualização: " + time.strftime("%H:%M:%S", time.localtime(stamp))
            if isinstance(stamp, (float, int)) else "Atualização: indisponível"
        )
        self.process_id.configure(
            text=f"Processo: {activity.get('pid', '—')}" if self._service_active
            else "Processo: parado"
        )
        self.root.after(900, self.refresh_status)

    def animate_wave(self):
        """Representação visual do estado, não um medidor real do microfone."""
        self.wave.delete("all")
        self.wave.create_line(0, 24, 370, 24, fill=C["outline"], width=1)
        state = self._state
        active = state in {"ouvindo", "processando", "respondendo"}
        cy = 24
        for i in range(48):
            phase = self._wave_tick * 0.16
            base = abs(math.sin(i * 0.72 + phase) * math.cos(i * 0.31 - phase / 2))
            envelope = math.sin((i + 1) / 49 * math.pi)
            height = 3 + (35 * base * envelope if active else 7 * base * envelope)
            x = 8 + i * 7.45
            color = C["cyan"] if active else C["muted"]
            if not active:
                height = 2 + height * 0.33
            self.wave.create_line(
                x, cy - height / 2, x, cy + height / 2,
                fill=color, width=3, capstyle="round"
            )
        self._wave_tick += 1
        self.root.after(120, self.animate_wave)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    try:
        MiniMonitor().run()
    except tk.TclError as exc:
        print(f"Falha ao abrir a miniaba JARVIS: {exc}", file=sys.stderr)
        raise SystemExit(1)
