"""Publicação atômica do estado do JARVIS para a miniaba de monitoramento.

A interface só lê um JSON local; nunca instancia outro agente nem acessa
o microfone. Dados não incluem o texto da conversa.
"""
from __future__ import annotations

import json
import logging
import os
import tempfile
import time
from pathlib import Path

from config.settings import settings

logger = logging.getLogger("jarvis.activity")

VALID_STATES = frozenset({
    "iniciando", "aguardando", "ouvindo", "processando",
    "respondendo", "desligando", "erro",
})
STATUS_PATH = settings.base_dir / "logs" / "jarvis_activity.json"


def publish(state: str, description: str = "") -> None:
    """Troca o arquivo de estado atomicamente e restringe acesso ao dono."""
    if state not in VALID_STATES:
        raise ValueError("Estado de atividade desconhecido")
    payload = {
        "version": 1,
        "pid": os.getpid(),
        "timestamp": time.time(),
        "state": state,
        "description": description[:140],
    }
    tmp_path = None
    try:
        STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".jarvis-activity-", suffix=".tmp", dir=STATUS_PATH.parent)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(payload, stream, ensure_ascii=False)
        os.replace(tmp_path, STATUS_PATH)
    except OSError as exc:
        logger.debug("Não foi possível publicar atividade: %s", exc)
    finally:
        if tmp_path:
            try:
                Path(tmp_path).unlink(missing_ok=True)
            except OSError:
                pass


def read_status() -> dict:
    """Leitura tolerante a arquivo ausente/incompleto."""
    try:
        data = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("version") != 1:
            return {}
        return data
    except (OSError, ValueError, TypeError):
        return {}
