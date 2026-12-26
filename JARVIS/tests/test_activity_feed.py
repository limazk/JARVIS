"""Tests for the local mini-monitor activity feed."""
from __future__ import annotations

import json

from core import activity


def test_publish_and_read_status(tmp_path, monkeypatch):
    target = tmp_path / "runtime" / "jarvis_activity.json"
    monkeypatch.setattr(activity, "STATUS_PATH", target)
    activity.publish("processando", "Consultando ferramenta")
    result = activity.read_status()
    assert result["version"] == 1
    assert result["state"] == "processando"
    assert result["description"] == "Consultando ferramenta"
    assert result["pid"] > 0
    assert target.exists()
    assert target.stat().st_mode & 0o077 == 0


def test_bad_status_is_safe(tmp_path, monkeypatch):
    target = tmp_path / "broken.json"
    monkeypatch.setattr(activity, "STATUS_PATH", target)
    target.write_text("{oops", encoding="utf-8")
    assert activity.read_status() == {}


def test_invalid_state_not_written(tmp_path, monkeypatch):
    target = tmp_path / "jarvis_activity.json"
    monkeypatch.setattr(activity, "STATUS_PATH", target)
    try:
        activity.publish("segredo", "dado")
    except ValueError:
        pass
    else:
        raise AssertionError("Estado inválido deve ser rejeitado")
    assert not target.exists()
