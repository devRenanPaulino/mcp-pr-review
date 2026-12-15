import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from pr_review_mcp import server
from pr_review_mcp.cache import TTLCache
from pr_review_mcp.github_client import GitHubError
from pr_review_mcp.models import ChangedFile, PullRequest

URL = "https://github.com/NexaGS/app/pull/7"
PATCH = "@@ -1 +1 @@\n-a\n+b\n"


def montar_pr(titulo: str) -> PullRequest:
    return PullRequest(
        repo="NexaGS/app", number=7, url=URL, title=titulo, description="", author="a",
        source_branch="x", target_branch="main", state="open", is_draft=False,
        head_sha="abc1234def", base_sha="b",
        files=(ChangedFile("src/App.java", "modified", 1, 1, PATCH),),
    )  # fmt: skip


@pytest.fixture
def github(monkeypatch):
    """Troca a busca real por uma falsa que conta as chamadas e muda o título a cada uma."""
    chamadas: list[object] = []

    async def falso(ref):
        chamadas.append(ref)
        return montar_pr(f"título v{len(chamadas)}")

    monkeypatch.setattr(server, "fetch_pull_request", falso)
    monkeypatch.setattr(server, "_pr_cache", TTLCache(ttl_seconds=600))
    return chamadas


def run(coro):
    return asyncio.run(coro)


def test_duas_leituras_buscam_no_github_uma_vez_so(github):
    run(server.inspecionar_pr_url(URL))
    run(server.inspecionar_pr_url(URL))
    assert len(github) == 1


def test_refresh_busca_de_novo_e_atualiza_o_que_fica_guardado(github):
    assert "título v1" in run(server.inspecionar_pr_url(URL))
    assert "título v2" in run(server.inspecionar_pr_url(URL, refresh=True))
    assert "título v2" in run(server.inspecionar_pr_url(URL))
    assert len(github) == 2


def test_pr_diff_reaproveita_o_que_o_overview_buscou(github):
    run(server.inspecionar_pr_url(URL))
    texto = run(server.pr_diff(URL))
    assert "página 1/1" in texto
    assert len(github) == 1


def test_pr_diff_sozinho_tambem_busca_e_guarda(github):
    run(server.pr_diff(URL))
    run(server.pr_diff(URL))
    assert len(github) == 1


def test_maiusculas_no_link_nao_geram_outra_busca(github):
    run(server.inspecionar_pr_url("https://github.com/NexaGS/App/pull/7"))
    run(server.inspecionar_pr_url("https://github.com/nexags/app/pull/7"))
    assert len(github) == 1


def test_prs_diferentes_nao_se_misturam(github):
    run(server.inspecionar_pr_url("https://github.com/NexaGS/app/pull/7"))
    run(server.inspecionar_pr_url("https://github.com/NexaGS/app/pull/8"))
    assert len(github) == 2


def test_erro_esperado_do_github_chega_como_tool_error_com_a_mensagem(monkeypatch):
    async def falha(ref):
        raise GitHubError("Pull Request não encontrada. Configure o GITHUB_TOKEN.")

    monkeypatch.setattr(server, "fetch_pull_request", falha)
    monkeypatch.setattr(server, "_pr_cache", TTLCache(ttl_seconds=600))
    with pytest.raises(ToolError, match="Configure o GITHUB_TOKEN"):
        run(server.inspecionar_pr_url(URL))
    with pytest.raises(ToolError, match="Configure o GITHUB_TOKEN"):
        run(server.pr_diff(URL))


def test_link_invalido_chega_como_tool_error(github):
    with pytest.raises(ToolError, match="Formato de URL"):
        run(server.pr_diff("https://github.com/NexaGS/app/issues/7"))
    assert github == []  # nem chegou a chamar o GitHub


def test_pagina_inexistente_chega_como_tool_error(github):
    with pytest.raises(ToolError, match="A PR tem 1 página"):
        run(server.pr_diff(URL, page=5))
