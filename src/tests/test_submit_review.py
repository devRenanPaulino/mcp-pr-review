import asyncio
import json

import httpx
import pytest

from pr_review_mcp.github_client import GitHubError, OwnPullRequestError, submit_review
from pr_review_mcp.github_url import PullRequestRef

REF = PullRequestRef("NexaGS", "app", 7)
PAYLOAD = {"commit_id": "abc", "event": "COMMENT", "body": "x", "comments": []}


@pytest.fixture(autouse=True)
def token(monkeypatch):
  monkeypatch.setenv("GITHUB_TOKEN", "ghp_fake")


def run(handler, payload=PAYLOAD):
  return asyncio.run(submit_review(REF, payload, transport=httpx.MockTransport(handler)))


def test_publica_com_post_no_endereco_certo_e_devolve_o_link():
  vistos = []

  def handler(request: httpx.Request):
    vistos.append(request)
    return httpx.Response(200, json={"html_url": "https://github.com/NexaGS/app/pull/7#r1"})

  assert run(handler) == "https://github.com/NexaGS/app/pull/7#r1"
  req = vistos[0]
  assert req.method == "POST"
  assert req.url.path == "/repos/NexaGS/app/pulls/7/reviews"
  assert json.loads(req.content) == PAYLOAD
  assert req.headers["authorization"] == "Bearer ghp_fake"


def test_sem_token_nao_tenta_publicar(monkeypatch):
  monkeypatch.delenv("GITHUB_TOKEN")
  chamou = []
  with pytest.raises(GitHubError, match="GITHUB_TOKEN"):
    run(lambda r: chamou.append(r) or httpx.Response(200, json={}))
  assert chamou == []


@pytest.mark.parametrize("status,trecho", [(401, "recusou o token"), (403, "escrita"), (404, "escrita")])
def test_erros_de_acesso_dizem_o_que_fazer(status, trecho):
  with pytest.raises(GitHubError, match=trecho):
    run(lambda r: httpx.Response(status, json={"message": "x"}))


def test_422_de_linha_invalida_mostra_o_detalhe_do_github():
  def handler(request):
    return httpx.Response(422, json={"message": "Unprocessable Entity", "errors": ["Line could not be resolved"]})

  with pytest.raises(GitHubError, match="Line could not be resolved"):
    run(handler)


def test_422_da_propria_pr_tem_erro_proprio():
  def handler(request):
    return httpx.Response(422, json={"message": "Unprocessable Entity: Can not approve your own pull request"})

  with pytest.raises(OwnPullRequestError):
    run(handler)


def test_falha_de_rede_vira_mensagem_clara():
  def handler(request):
    raise httpx.ConnectError("sem rede")

  with pytest.raises(GitHubError, match="conectar"):
    run(handler)
