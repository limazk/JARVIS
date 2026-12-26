"""Regressions for opt-in voice continuation in the systemd runtime."""
from types import SimpleNamespace

from core import background


class FakeAgent:
    def __init__(self):
        self.requests = []

    def process(self, text, response_mode="text"):
        self.requests.append((text, response_mode))
        return "Resposta de teste"


def _runtime(monkeypatch, texts):
    runtime = background.BackgroundRuntime()
    runtime.agent = FakeAgent()
    spoken = []
    monkeypatch.setattr(runtime, "_speak", spoken.append)
    monkeypatch.setattr(runtime, "_prefetch_rotina_health", lambda: None)
    next_texts = iter(texts)

    def listen_once_detailed(**kwargs):
        return SimpleNamespace(text=next(next_texts, None), reason="ok")

    monkeypatch.setattr(background.listener, "listen_once_detailed", listen_once_detailed)
    return runtime, spoken


def test_no_followups_by_default(monkeypatch):
    runtime, spoken = _runtime(monkeypatch, ["pergunta que não deve ser ouvida"])
    monkeypatch.setattr(background.settings, "voice_followup_enabled", False)
    runtime._on_wake("quanto é dois mais dois")
    assert runtime.agent.requests == [("quanto é dois mais dois", "voice")]
    assert spoken == ["Resposta de teste"]


def test_followup_uses_existing_context_without_new_wake_word(monkeypatch):
    runtime, spoken = _runtime(monkeypatch, ["e quanto é três mais três", None])
    monkeypatch.setattr(background.settings, "voice_followup_enabled", True)
    monkeypatch.setattr(background.settings, "voice_followup_turns", 2)
    monkeypatch.setattr(background.settings, "voice_followup_timeout", 5.0)
    runtime._on_wake("quanto é dois mais dois")
    assert runtime.agent.requests == [
        ("quanto é dois mais dois", "voice"),
        ("e quanto é três mais três", "voice"),
    ]
    assert len(spoken) == 2


def test_followup_stop_phrase_exits_without_tool_call(monkeypatch):
    runtime, spoken = _runtime(monkeypatch, ["encerrar conversa"])
    monkeypatch.setattr(background.settings, "voice_followup_enabled", True)
    monkeypatch.setattr(background.settings, "voice_followup_turns", 2)
    monkeypatch.setattr(background.settings, "voice_followup_timeout", 5.0)
    runtime._on_wake("qual é o status")
    assert runtime.agent.requests == [("qual é o status", "voice")]
    assert len(spoken) == 1
