#!/usr/bin/env python3
"""Diagnóstico somente leitura; nunca imprime chaves ou tokens."""
from __future__ import annotations

import importlib.util
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from config.settings import settings  # noqa: E402
from core.brain import LocalProvider, OllamaHealth  # noqa: E402
from integrations.rotina import RotinaClient, RotinaError  # noqa: E402


def _line(ok: bool, label: str, detail: str = "") -> None:
    suffix = f" — {detail}" if detail else ""
    print(f"[{'OK' if ok else 'ERRO'}] {label}{suffix}")


def _systemd_status() -> tuple[bool, str]:
    unit = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "systemd/user/jarvis.service"
    if not unit.exists():
        return False, "unidade não instalada"
    try:
        result = subprocess.run(["systemctl", "--user", "is-enabled", "jarvis.service"],
                                capture_output=True, text=True, timeout=3)
        return result.returncode == 0, (result.stdout or result.stderr).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)


def run_doctor() -> int:
    print("JARVIS DOCTOR\n")
    linux = platform.system() == "Linux"
    distro = ""
    try:
        distro = Path("/etc/os-release").read_text(encoding="utf-8").lower()
    except OSError:
        pass
    kali = linux and ("id=kali" in distro or "kali" in distro)
    _line(kali, "Kali Linux" if kali else f"Sistema {platform.system()}", platform.platform())
    _line(sys.version_info >= (3, 10), f"Python {platform.python_version()}", sys.executable)
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    _line(in_venv, "venv", sys.prefix if in_venv else "ambiente virtual não ativo")

    try:
        import pyaudio

        audio = pyaudio.PyAudio()
        inputs = sum(1 for i in range(audio.get_device_count()) if audio.get_device_info_by_index(i).get("maxInputChannels", 0) > 0)
        outputs = sum(1 for i in range(audio.get_device_count()) if audio.get_device_info_by_index(i).get("maxOutputChannels", 0) > 0)
        audio.terminate()
        _line(inputs > 0, "Microphone", f"{inputs} dispositivo(s) de entrada")
        _line(outputs > 0, "Audio output", f"{outputs} dispositivo(s) de saída")
    except Exception as exc:
        _line(False, "Microphone", str(exc))
        backend = "wpctl" if shutil.which("wpctl") else "pactl" if shutil.which("pactl") else ""
        if backend:
            command = [backend, "status"] if backend == "wpctl" else [backend, "info"]
            try:
                probe = subprocess.run(command, capture_output=True, text=True, timeout=3)
                _line(probe.returncode == 0, "Audio output", f"backend {backend} respondeu" if probe.returncode == 0 else f"backend {backend} sem servidor de áudio")
            except (OSError, subprocess.SubprocessError) as audio_exc:
                _line(False, "Audio output", str(audio_exc))
        else:
            _line(False, "Audio output", "wpctl/pactl não encontrados")

    openwakeword_available = importlib.util.find_spec("openwakeword") is not None
    if openwakeword_available:
        _line(True, "Wake engine", "openWakeWord disponível")
    elif settings.wake_word_engine.strip().lower() in {"auto", "stt"}:
        _line(True, "Wake engine", "STT ativo; openWakeWord opcional neste Python")
    else:
        _line(False, "Wake engine", "openWakeWord solicitado, mas pacote indisponível")
    provider = LocalProvider()
    server_state, server_detail = provider.server_status()
    state, detail = provider.health_check()
    _line(server_state == OllamaHealth.ONLINE, "Ollama", server_detail)
    _line(state == OllamaHealth.MODEL_READY, settings.local_llm_model, detail)

    try:
        from nexus.providers import discover as discover_nexus

        for nexus_provider in discover_nexus().values():
            _line(
                nexus_provider.available,
                f"NEXUS {nexus_provider.label}",
                nexus_provider.model,
            )
        _line(True, "NEXUS JARVIS interno", "memória + tools + permissões")
    except Exception as exc:
        _line(False, "NEXUS", str(exc))

    try:
        from plugins.registry import build_default_plugin_registry
        from tools.registry import ToolRegistry

        plugin_registry = build_default_plugin_registry(ToolRegistry())
        rows = plugin_registry.status_rows()
        online_plugins = [row["id"] for row in rows if row["available"]]
        _line(
            True,
            "NEXUS Plugins",
            f"{len(online_plugins)}/{len(rows)} disponíveis"
            + (f" ({', '.join(online_plugins[:8])})" if online_plugins else ""),
        )
    except Exception as exc:
        _line(False, "NEXUS Plugins", str(exc))

    try:
        health = RotinaClient(timeout=2).health()
        _line(health.get("status") == "ok", "ROTINA API", settings.rotina_url)
    except RotinaError as exc:
        _line(False, "ROTINA API", str(exc))
    systemd_ok, systemd_detail = _systemd_status()
    _line(systemd_ok, "systemd service", systemd_detail)
    # Pastas de runtime são criadas sob demanda. Ausência de uma pasta
    # ainda não criada não significa que o usuário não tem permissão.
    def writable_runtime_dir(directory: Path) -> tuple[bool, str]:
        if directory.is_dir():
            return os.access(directory, os.W_OK | os.X_OK), str(directory)
        if directory.exists():
            return False, f"{directory} existe, mas não é um diretório"
        ancestor = directory
        while not ancestor.exists() and ancestor != ancestor.parent:
            ancestor = ancestor.parent
        allowed = ancestor.is_dir() and os.access(ancestor, os.W_OK | os.X_OK)
        return allowed, f"{directory} ainda não existe (diretório pai: {ancestor})"

    log_ok, log_detail = writable_runtime_dir(settings.log_path.parent)
    db_ok, db_detail = writable_runtime_dir(settings.db_path.parent)
    _line(log_ok, "Logs directory", log_detail)
    _line(db_ok, "Database directory", db_detail)
    return 0 if state == OllamaHealth.MODEL_READY and log_ok and db_ok else 1


if __name__ == "__main__":
    raise SystemExit(run_doctor())
