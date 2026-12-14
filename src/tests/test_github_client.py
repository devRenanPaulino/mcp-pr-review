import asyncio

import httpx
import pytest

from pr_review_mcp.github_client import GitHubError, fetch_pull_request
from pr_review_mcp.github_url import PullRequestRef

REF = PullRequestRef("NexaGS", "nexa-springboot", 8)

PR_JSON = {
    "html_url": "https://github.com/NexaGS/nexa-springboot/pull/8",
    "title": "fix: altera o import",
    "body": "Login inválido caía no handler genérico",
    "user": {"login": "devRenanPaulino"},
    "head": {"ref": "fix/login", "sha": "9cebc29"},
    "base": {"ref": "main", "sha": "e10063f"},
    "state": "closed",
    "merged": True,
    "draft": False,
}


def arquivo(n: int) -> dict:
    return {
        "filename": f"src/F{n}.java",
        "status": "modified",
        "additions": 2,
        "deletions": 1,
        "patch": "@@ -1 +1,2 @@\n-a\n+b\n+c",
    }


def run(handler):
    """Roda fetch_pull_request trocando a internet pelo `handler`."""
    transport = httpx.MockTransport(handler)
    return asyncio.run(fetch_pull_request(REF, transport=transport))


def github_falso(pr=PR_JSON, paginas=None, vistos=None):
    """Cria um handler que imita o GitHub. `paginas` é a lista de arquivos de cada página."""
    paginas = paginas if paginas is not None else [[arquivo(1)]]

    def handler(request: httpx.Request) -> httpx.Response:
        if vistos is not None:
            vistos.append(request)
        if request.url.path.endswith("/files"):
            pagina = int(request.url.params["page"])
            lote = paginas[pagina - 1] if pagina <= len(paginas) else []
            return httpx.Response(200, json=lote)
        return httpx.Response(200, json=pr)

    return handler


@pytest.fixture(autouse=True)
def sem_token(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)


def test_monta_a_pr_com_os_campos_certos():
    pr = run(github_falso())
    assert pr.repo == "NexaGS/nexa-springboot"
    assert pr.number == 8
    assert pr.title == "fix: altera o import"
    assert pr.author == "devRenanPaulino"
    assert (pr.source_branch, pr.target_branch) == ("fix/login", "main")
    assert (pr.head_sha, pr.base_sha) == ("9cebc29", "e10063f")
    assert pr.state == "merged"
    assert pr.is_draft is False
    assert len(pr.files) == 1
    assert pr.files[0].path == "src/F1.java"
    assert (pr.files[0].additions, pr.files[0].deletions) == (2, 1)
    assert pr.files[0].patch.startswith("@@")


def test_descricao_nula_vira_texto_vazio():
    pr = run(github_falso(pr={**PR_JSON, "body": None}))
    assert pr.description == ""


def test_pr_aberta_e_rascunho():
    pr = run(github_falso(pr={**PR_JSON, "state": "open", "merged": False, "draft": True}))
    assert pr.state == "open"
    assert pr.is_draft is True


def test_arquivo_sem_patch_fica_com_patch_none():
    binario = {**arquivo(1), "patch": None}
    pr = run(github_falso(paginas=[[binario]]))
    assert pr.files[0].patch is None


def test_busca_todas_as_paginas_de_arquivos():
    pagina1 = [arquivo(n) for n in range(100)]
    pagina2 = [arquivo(n) for n in range(100, 130)]
    vistos: list[httpx.Request] = []
    pr = run(github_falso(paginas=[pagina1, pagina2], vistos=vistos))
    paginas_pedidas = [r.url.params["page"] for r in vistos if r.url.path.endswith("/files")]
    assert len(pr.files) == 130
    assert paginas_pedidas == ["1", "2"]


def test_pagina_cheia_seguida_de_vazia_para_na_segunda():
    vistos: list[httpx.Request] = []
    pr = run(github_falso(paginas=[[arquivo(n) for n in range(100)]], vistos=vistos))
    paginas_pedidas = [r.url.params["page"] for r in vistos if r.url.path.endswith("/files")]
    assert len(pr.files) == 100
    assert paginas_pedidas == ["1", "2"]


def test_envia_os_cabecalhos_da_api_sem_token():
    vistos: list[httpx.Request] = []
    run(github_falso(vistos=vistos))
    headers = vistos[0].headers
    assert headers["accept"] == "application/vnd.github+json"
    assert headers["x-github-api-version"] == "2022-11-28"
    assert "authorization" not in headers


def test_envia_o_token_quando_configurado(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "segredo")
    vistos: list[httpx.Request] = []
    run(github_falso(vistos=vistos))
    assert vistos[0].headers["authorization"] == "Bearer segredo"


@pytest.mark.parametrize(
    ("status", "headers", "trecho_da_mensagem"),
    [
        (404, {}, "não encontrada"),
        (401, {}, "recusou o token"),
        (403, {}, "Sem permissão"),
        (403, {"x-ratelimit-remaining": "0"}, "Limite de requisições"),
        (429, {"x-ratelimit-remaining": "0"}, "Limite de requisições"),
        (500, {}, "HTTP 500"),
    ],
)
def test_erros_do_github_viram_mensagens_claras(status, headers, trecho_da_mensagem):
    def handler(request):
        return httpx.Response(status, headers=headers, json={"message": "x"})

    with pytest.raises(GitHubError, match=trecho_da_mensagem):
        run(handler)


def test_limite_de_requisicoes_informa_quando_reinicia():
    def handler(request):
        headers = {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1800000000"}
        return httpx.Response(403, headers=headers, json={})

    with pytest.raises(GitHubError, match="08:00 UTC"):
        run(handler)


def test_404_cita_a_pr_e_ensina_a_configurar_o_token():
    with pytest.raises(GitHubError) as erro:
        run(lambda request: httpx.Response(404, json={}))
    assert "NexaGS/nexa-springboot#8" in str(erro.value)
    assert "GITHUB_TOKEN" in str(erro.value)


def test_erro_na_lista_de_arquivos_tambem_e_traduzido():
    def handler(request):
        if request.url.path.endswith("/files"):
            return httpx.Response(500, json={})
        return httpx.Response(200, json=PR_JSON)

    with pytest.raises(GitHubError, match="HTTP 500"):
        run(handler)


def test_timeout_vira_mensagem_clara():
    def handler(request):
        raise httpx.ConnectTimeout("")  # o texto do erro do httpx costuma vir vazio

    with pytest.raises(GitHubError, match="Tempo esgotado"):
        run(handler)


def test_falha_de_conexao_vira_mensagem_clara():
    def handler(request):
        raise httpx.ConnectError("")

    with pytest.raises(GitHubError, match="conectar"):
        run(handler)
