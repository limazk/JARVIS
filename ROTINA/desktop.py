#!/usr/bin/env python3
"""ROTINA Desktop: janela própria, API local e integração com serviço existente."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PREFERRED_PORT = int(os.environ.get("ROTINA_PORT", "8766"))


def is_rotina(port):
    try:
        with urlopen(f"http://{HOST}:{port}/api/health", timeout=0.65) as r:
            payload = json.load(r)
        return payload.get("status") == "ok" and payload.get("service") == "ROTINA"
    except (OSError, ValueError, URLError):
        return False


def check_updates():
    if os.environ.get("ROTINA_AUTO_UPDATE", "1") == "0":
        return
    try:
        result = subprocess.run(
            [sys.executable, str(HERE / "update.py"), "--apply"],
            cwd=HERE, capture_output=True, text=True, timeout=35,
        )
        print("[ROTINA updater]", (result.stdout or result.stderr).strip(), flush=True)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print("[ROTINA updater] sem atualização:", exc, flush=True)


def start_server():
    # Porta 8765 pertence ao ATLAS LIFE em algumas instalações; não reutilizá-la.
    for port in dict.fromkeys((PREFERRED_PORT, 8766)):
        if is_rotina(port):
            return port, None
    port = PREFERRED_PORT
    # Se houver outro serviço na porta, não fechar nem reutilizar seu processo.
    if not is_free(port):
        raise RuntimeError(f"Porta {port} ocupada por outro serviço. Configure ROTINA_PORT.")
    process = subprocess.Popen(
        [sys.executable, str(HERE / "server.py"), "--port", str(port), "--no-browser"],
        cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    for _ in range(60):
        if is_rotina(port):
            return port, process
        if process.poll() is not None:
            break
        time.sleep(0.15)
    process.terminate()
    raise RuntimeError("O servidor ROTINA não iniciou. Execute python server.py para investigar.")


def is_free(port):
    import socket
    with socket.socket() as sock:
        return sock.connect_ex((HOST, port)) != 0


def main():
    # Atualizar arquivos antes de abrir a janela, sem encerrar um serviço já ativo.
    # Serviços existentes passam a usar o novo backend após seu próximo reinício.
    check_updates()
    port, process = start_server()
    try:
        import webview
    except ImportError:
        if process:
            process.terminate()
        raise SystemExit("Falta pywebview. Instale com ./install_linux.sh")
    try:
        # Tela de entrada renderizada diretamente no desktop: não depende
        # de qual instância do servidor local atende à porta.
        welcome = (HERE / "welcome.html").read_text(encoding="utf-8")
        welcome = welcome.replace(
            "ROTINA_DESTINATION_URL", f"http://{HOST}:{port}/?desktop_enter=1"
        )
        webview.create_window(
            "ROTINA — Desktop", html=welcome,
            width=1440, height=900, min_size=(900, 620),
            background_color="#020203", text_select=True,
        )
        webview.start(gui="qt", debug=False)
    finally:
        # Não encerrar o serviço systemd existente, apenas o servidor iniciado aqui.
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
