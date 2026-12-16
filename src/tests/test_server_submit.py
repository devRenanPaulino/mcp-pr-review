import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from pr_review_mcp import server
from pr_review_mcp.cache import TTLCache
from pr_review_mcp.github_client import GitHubError, OwnPullRequestError
from pr_review_mcp.models import ChangedFile, PullRequest

URL = "https://github.com/NexaGS/app/pull/7"
PATCH = "@@ -1,2 +1,3 @@\n a\n-b\n+c\n+d\n"  # linhas novas aceitas: 1, 2, 3


def montar_pr() -> PullRequest:
  return PullRequest(
    repo="NexaGS/app", number=7, url=URL, title="t", description="", author="a",
    source_branch="x", target_branch="main", state="open", is_draft=False,
    head_sha="abc1234def", base_sha="b",
    files=(ChangedFile("src/App.java", "modified", 2, 1, PATCH),),
  )  # fmt: skip


def achado(line=2, severity="important", **extra):
  return {"path": "src/App.java", "line": line, "severity": severity,
          "category": "Desempenho", "message": "consome muito", **extra}  # fmt: skip


@pytest.fixture
def github(monkeypatch):
  """Troca a busca e a publicação por falsas. `publicados` guarda o que seria enviado."""
  publicados: list[dict] = []

  async def busca(ref):
    return montar_pr()

  async def publica(ref, payload):
    publicados.append(payload)
    return "https://github.com/NexaGS/app/pull/7#review-1"

  monkeypatch.setattr(server, "fetch_pull_request", busca)
  monkeypatch.setattr(server, "submit_review", publica)
  monkeypatch.setattr(server, "_pr_cache", TTLCache(ttl_seconds=600))
  return publicados


def run(coro):
  return asyncio.run(coro)


def test_dry_run_ligado_nao_publica_e_devolve_so_a_previa(github):
  texto = run(server.pr_submit_review(URL, [achado()], dry_run=True))
  assert texto.startswith("PRÉVIA: nada foi publicado")
  assert "## Veredito: Aprovado com ressalvas" in texto
  assert github == []


def test_sem_dry_run_publica_direto_por_padrao(github):
  texto = run(server.pr_submit_review(URL, [achado()]))
  assert texto.startswith("PUBLICADO:")
  assert len(github) == 1


def test_publicar_envia_o_review_e_devolve_link_e_texto(github):
  texto = run(server.pr_submit_review(URL, [achado(), achado(3, "critical")], dry_run=False))
  assert texto.startswith("PUBLICADO: https://github.com/NexaGS/app/pull/7#review-1")
  assert "Mudanças solicitadas" in texto
  (payload,) = github
  assert payload["event"] == "REQUEST_CHANGES"
  assert [c["line"] for c in payload["comments"]] == [2, 3]


def test_linha_fora_do_diff_bloqueia_a_publicacao_e_explica(github):
  texto = run(server.pr_submit_review(URL, [achado(2), achado(50)], dry_run=False))
  assert texto.startswith("NADA FOI PUBLICADO")
  assert "App.java:50" in texto and "não aparece no diff" in texto
  assert github == []


def test_linha_fora_do_diff_aparece_tambem_na_previa(github):
  texto = run(server.pr_submit_review(URL, [achado(50)], dry_run=True))
  assert "Comentários com problema (1)" in texto


def test_severidade_invalida_vira_tool_error_com_mensagem(github):
  with pytest.raises(ToolError, match="critical, important"):
    run(server.pr_submit_review(URL, [achado(severity="grave")]))


def test_link_invalido_vira_tool_error(github):
  with pytest.raises(ToolError):
    run(server.pr_submit_review("https://github.com/x", [achado()]))


def test_propria_pr_cai_para_comment_e_avisa(monkeypatch, github):
  eventos = []

  async def publica(ref, payload):
    eventos.append(payload["event"])
    if payload["event"] != "COMMENT":
      raise OwnPullRequestError("Can not approve your own pull request")
    return "https://github.com/NexaGS/app/pull/7#review-2"

  monkeypatch.setattr(server, "submit_review", publica)
  texto = run(server.pr_submit_review(URL, [achado(severity="critical")], dry_run=False))
  assert eventos == ["REQUEST_CHANGES", "COMMENT"]
  assert "como comentário" in texto and texto.startswith("PUBLICADO")


def test_falha_ao_publicar_nao_perde_o_review(monkeypatch, github):
  async def quebra(ref, payload):
    raise GitHubError("O GitHub recusou o token (401).")

  monkeypatch.setattr(server, "submit_review", quebra)
  with pytest.raises(ToolError) as e:
    run(server.pr_submit_review(URL, [achado()], dry_run=False))
  assert "recusou o token" in str(e.value)
  assert "NÃO foi publicado" in str(e.value)
  assert "consome muito" in str(e.value)  # a cópia do review vem junto


def test_sem_achados_aprova(github):
  texto = run(server.pr_submit_review(URL, [], dry_run=False))
  assert "## Veredito: Aprovado" in texto
  assert github[0]["event"] == "APPROVE"


def test_veredito_considera_tambem_o_achado_com_linha_errada(github):
  # O crítico tem linha inválida, mas o problema existe: o veredito não pode ignorar ele.
  texto = run(server.pr_submit_review(URL, [achado(2), achado(50, "critical")], dry_run=True))
  assert "## Veredito: Mudanças solicitadas" in texto


def test_resumo_da_llm_vai_no_corpo_do_review_e_na_previa(github):
  run(server.pr_submit_review(URL, [achado()], summary="A PR ajusta o cache."))
  assert "A PR ajusta o cache." in github[0]["body"]
  previa = run(server.pr_submit_review(URL, [achado()], summary="A PR ajusta o cache.", dry_run=True))
  assert "### Resumo\n\nA PR ajusta o cache." in previa


def test_propria_pr_mantem_o_resumo_e_avisa_na_conclusao(monkeypatch, github):
  corpos = []

  async def publica(ref, payload):
    corpos.append((payload["event"], payload["body"]))
    if payload["event"] != "COMMENT":
      raise OwnPullRequestError("Can not approve your own pull request")
    return "https://github.com/NexaGS/app/pull/7#review-3"

  monkeypatch.setattr(server, "submit_review", publica)
  run(server.pr_submit_review(URL, [achado(severity="critical")], summary="Resumo X."))
  evento, corpo = corpos[-1]
  assert evento == "COMMENT"
  assert "Resumo X." in corpo and "própria PR" in corpo
