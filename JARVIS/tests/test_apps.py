"""Testes do App Launcher (tools/apps.py) — seção 12 do spec."""
import platform

from memory.memory import remember_fact
from tools.apps import _resolve_versioned_path, _strip_possessive, open_application
from tools.base import ToolResult
from tools.browser import KNOWN_WEBSITES


def test_programa_desconhecido_retorna_erro_honesto():
    result = open_application(app_name="programa-que-nao-existe-xyz-123")
    assert result.success is False


def test_site_conhecido_esta_no_dicionario_de_aliases():
    assert "github" in KNOWN_WEBSITES
    assert KNOWN_WEBSITES["github"].startswith("https://")


def test_abrir_no_linux_procura_binario_e_nao_finge_sucesso(monkeypatch):
    if platform.system() == "Windows":
        return  # este teste é sobre o comportamento em outros SOs
    # Simula ausência do navegador independentemente do software do runner.
    monkeypatch.setattr("tools.apps.shutil.which", lambda _name: None)
    result = open_application(app_name="chrome")
    assert result.success is False
    assert "não está instalado" in result.message.lower() or "não consegui" in result.message.lower()


def test_resolucao_via_memoria_de_longo_prazo(monkeypatch):
    # Testes nunca devem abrir aplicações reais (especialmente o VS Code).
    # Simulamos a plataforma, mas exercitamos a resolução de apelidos/memória.
    launches = []

    def fake_launch(target, app_name):
        launches.append((target, app_name))
        return ToolResult(True, f"Abrindo {app_name} (simulado).")

    monkeypatch.setattr("tools.apps._launch", fake_launch)
    remember_fact(fact="meu editor é o VS Code")
    result = open_application(app_name="meu editor")
    assert result.success
    assert len(launches) == 1
    assert launches[0][1].lower() in {"vs code", "vscode", "visual studio code"}


def test_strip_possessive():
    assert _strip_possessive("meu github") == "github"
    assert _strip_possessive("minha calculadora") == "calculadora"
    assert _strip_possessive("github") is None  # sem possessivo -> None


def test_abre_meu_github_resolve_como_site_conhecido(monkeypatch):
    # Não inicie navegador nem editor durante a suíte de testes.
    calls = []

    def fake_open_website(site, **kwargs):
        calls.append(site)
        return ToolResult(True, f"Abrindo {site} (simulado).")

    monkeypatch.setattr("tools.browser.open_website", fake_open_website)
    result = open_application(app_name="meu github")
    assert result.success
    assert calls == ["github"]


def test_resolve_versioned_path_sem_pasta_de_versao_retorna_original(tmp_path):
    # Caminho que não existe e não segue o padrão "app-<versão>" -> devolve
    # o mesmo caminho (deixa o erro real de "arquivo não encontrado" aparecer).
    fake = str(tmp_path / "ProgramaQualquer" / "programa.exe")
    assert _resolve_versioned_path(fake) == fake


def test_resolve_versioned_path_acha_versao_mais_recente(tmp_path):
    # Simula o caso do Discord: a versão configurada (app-1.0.1) não existe
    # mais, mas uma mais nova (app-1.0.9257) está no mesmo lugar.
    (tmp_path / "app-1.0.1").mkdir()
    newer = tmp_path / "app-1.0.9257"
    newer.mkdir()
    (newer / "Discord.exe").write_text("fake exe")

    caminho_antigo = str(tmp_path / "app-1.0.1" / "Discord.exe")
    resolvido = _resolve_versioned_path(caminho_antigo)
    assert resolvido == str(newer / "Discord.exe")
