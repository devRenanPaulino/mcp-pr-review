import asyncio
import base64

import httpx
import pytest

from pr_review_mcp.github_client import (
    GitHubError,
    fetch_checks,
    fetch_comments,
    fetch_contents,
    fetch_merge_base,
    fetch_pull_request,
)
from pr_review_mcp.github_url import PullRequestRef
from pr_review_mcp.models import DirListing, FileContent, SpecialEntry

REF = PullRequestRef("o", "r", 8)
SHA = "a" * 40


@pytest.fixture(autouse=True)
def sem_token(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)


def go(coro_fn, handler, *args, **kw):
    return asyncio.run(coro_fn(*args, transport=httpx.MockTransport(handler), **kw))


def arquivo_json(texto=b"oi", **extra):
    d = {"type": "file", "size": len(texto), "encoding": "base64", "content": base64.b64encode(texto).decode()}
    d.update(extra)
    return d


def test_le_arquivo_por_sha_com_get_e_caminho_codificado():
    vistos = []

    def h(req):
        vistos.append(req)
        return httpx.Response(200, json=arquivo_json(b"conteudo"))

    r = go(fetch_contents, h, REF, "src/meu arquivo#1.py", SHA)
    assert r == FileContent("src/meu arquivo#1.py", 8, b"conteudo")
    assert vistos[0].method == "GET"
    assert vistos[0].url.raw_path.startswith(b"/repos/o/r/contents/src/meu%20arquivo%231.py")
    assert vistos[0].url.params["ref"] == SHA


def test_pasta():
    def h(req):
        return httpx.Response(200, json=[{"name": "a.py", "type": "file", "size": 3}, {"name": "d", "type": "dir"}])

    r = go(fetch_contents, h, REF, "src", SHA)
    assert isinstance(r, DirListing) and [e.name for e in r.entries] == ["a.py", "d"]


def test_symlink_e_submodulo():
    r = go(fetch_contents, lambda q: httpx.Response(200, json={"type": "symlink", "target": "../x"}), REF, "l", SHA)
    assert r == SpecialEntry("l", "symlink", "../x")
    r = go(fetch_contents, lambda q: httpx.Response(200, json={"type": "submodule"}), REF, "s", SHA)
    assert r.kind == "submodule"


def test_arquivo_maior_que_1mib_nao_e_decodificado():
    def h(req):
        return httpx.Response(200, json={"type": "file", "size": 2_000_000, "encoding": "base64", "content": "!!!"})

    with pytest.raises(GitHubError, match="limite"):
        go(fetch_contents, h, REF, "big.txt", SHA)


@pytest.mark.parametrize(
    "resp, trecho",
    [
        (httpx.Response(404, json={}), "não encontrado"),
        (httpx.Response(422, json={}), "não encontrou o commit"),
        (httpx.Response(403, json={"errors": [{"code": "too_large"}]}), "grande demais"),
        (httpx.Response(503, text="x"), "erro HTTP 503"),
        (httpx.Response(301, headers={"location": "https://x"}), "movido"),
        (httpx.Response(401, json={}), "GITHUB_TOKEN"),
        (httpx.Response(200, text="isso não é json"), "não consegui interpretar"),
        (httpx.Response(200, json={"type": "file", "size": 1, "encoding": "base64", "content": "@@@"}), "não consegui interpretar"),
        (httpx.Response(200, json={"foo": 1}), "não consegui interpretar"),
        (httpx.Response(200, json={"type": "file", "size": 1, "encoding": "none", "content": ""}), "não consegui interpretar"),
    ],
)
def test_erros_do_contents(resp, trecho):
    with pytest.raises(GitHubError, match=trecho):
        go(fetch_contents, lambda q: resp, REF, "a.py", SHA)


def test_403_de_limite_diferente_de_permissao():
    limite = httpx.Response(403, headers={"x-ratelimit-remaining": "0"}, json={"message": "rate limit"})
    with pytest.raises(GitHubError) as e1:
        go(fetch_contents, lambda q: limite, REF, "a.py", SHA)
    perm = httpx.Response(403, json={"message": "Resource not accessible"})
    with pytest.raises(GitHubError) as e2:
        go(fetch_contents, lambda q: perm, REF, "a.py", SHA)
    assert str(e1.value) != str(e2.value)


def test_timeout_e_falha_de_conexao():
    def timeout(req):
        raise httpx.ReadTimeout("t")

    def conexao(req):
        raise httpx.ConnectError("c")

    with pytest.raises(GitHubError, match="Tempo esgotado"):
        go(fetch_contents, timeout, REF, "a.py", SHA)
    with pytest.raises(GitHubError, match="conectar"):
        go(fetch_contents, conexao, REF, "a.py", SHA)


def test_pr_movida_301_vira_erro():
    with pytest.raises(GitHubError, match="movido"):
        go(fetch_pull_request, lambda q: httpx.Response(301, headers={"location": "x"}), REF)


def test_merge_base_usa_compare():
    vistos = []

    def h(req):
        vistos.append(req.url.path)
        return httpx.Response(200, json={"merge_base_commit": {"sha": "m" * 40}})

    assert go(fetch_merge_base, h, REF, "b" * 40, "h" * 40) == "m" * 40
    assert vistos[0].endswith(f"/compare/{'b' * 40}...{'h' * 40}")


@pytest.mark.parametrize("resp", [httpx.Response(404, json={}), httpx.Response(200, json={}), httpx.Response(500)])
def test_merge_base_devolve_none_na_falha(resp):
    assert go(fetch_merge_base, lambda q: resp, REF, "b" * 40, "h" * 40) is None


def test_checks_juntam_runs_e_status():
    def h(req):
        if req.url.path.endswith("/check-runs"):
            return httpx.Response(200, json={"check_runs": [
                {"name": "tests", "status": "completed", "conclusion": "failure", "output": {"title": "2 falhas", "summary": "x"}, "html_url": "u"},
                {"name": "lint", "status": "completed", "conclusion": "success"},
                {"name": "build", "status": "in_progress"},
                {"name": "docs", "status": "completed", "conclusion": "skipped"},
            ]})
        return httpx.Response(200, json={"statuses": [{"context": "ci/old", "state": "error", "description": "d"}]})

    r = go(fetch_checks, h, REF, SHA)
    assert {c.name: c.state for c in r} == {"tests": "failed", "lint": "passed", "build": "running", "docs": "skipped", "ci/old": "failed"}


def test_checks_resposta_estranha():
    with pytest.raises(GitHubError):
        go(fetch_checks, lambda q: httpx.Response(200, json={"check_runs": [{"x": 1}], "statuses": []}), REF, SHA)


def test_comments_tres_tipos():
    def h(req):
        p = req.url.path
        if p.endswith("/pulls/8/comments"):
            return httpx.Response(200, json=[
                {"user": {"login": "a"}, "body": "b", "path": "x.py", "line": 3},
                {"user": None, "body": "c", "path": "x.py", "line": None, "original_line": 2, "in_reply_to_id": 1},
            ])
        if p.endswith("/pulls/8/reviews"):
            return httpx.Response(200, json=[{"user": {"login": "r"}, "body": "", "state": "APPROVED"}])
        return httpx.Response(200, json=[{"user": {"login": "g"}, "body": "oi"}])

    r = go(fetch_comments, h, REF)
    assert [c.kind for c in r] == ["inline", "inline", "review", "general"]
    assert r[1].outdated and r[1].is_reply and r[1].line == 2 and r[1].author == "?"


def test_base64_com_quebras_de_linha_como_o_github_envia():
    bruto = base64.b64encode(b"x" * 100).decode()
    com_quebras = bruto[:60] + "\n" + bruto[60:] + "\n"
    r = go(fetch_contents, lambda q: httpx.Response(200, json={"type": "file", "size": 100, "encoding": "base64", "content": com_quebras}), REF, "a", SHA)
    assert r.data == b"x" * 100


def _checks_handler(runs, annot=None, vistos=None):
    def h(req):
        p = req.url.path
        if vistos is not None:
            vistos.append(p)
        if p.endswith("/check-runs"):
            return httpx.Response(200, json={"check_runs": runs})
        if p.endswith("/status"):
            return httpx.Response(200, json={"statuses": []})
        if "/annotations" in p:
            return annot(req) if annot else httpx.Response(200, json=[])
        return httpx.Response(404)

    return h


def _falha(i):
    return {"id": i, "name": f"c{i}", "status": "completed", "conclusion": "failure"}


def test_anotacoes_so_dos_5_primeiros_checks_que_falharam():
    vistos = []
    runs = [_falha(i) for i in range(1, 9)] + [{"id": 99, "name": "ok", "status": "completed", "conclusion": "success"}]
    ann = lambda req: httpx.Response(200, json=[{"path": "t.py", "start_line": 4, "title": "T", "message": "boom"}] * 12)  # noqa: E731
    r = go(fetch_checks, _checks_handler(runs, ann, vistos), REF, SHA)
    chamadas = [p for p in vistos if "/annotations" in p]
    assert len(chamadas) == 5 and not any("/99/" in p for p in chamadas)
    assert len(r[0].annotations) == 10 and r[0].annotations[0].path == "t.py" and r[0].annotations[0].line == 4
    assert r[5].annotations == () and not r[5].annotations_failed


def test_falha_nas_anotacoes_nao_derruba_os_checks(caplog):
    r = go(fetch_checks, _checks_handler([_falha(1)], lambda q: httpx.Response(403, json={})), REF, SHA)
    assert r[0].state == "failed" and r[0].annotations == () and r[0].annotations_failed
    assert "anotações indisponíveis" in caplog.text


def test_status_antigo_marca_source():
    def h(req):
        if req.url.path.endswith("/check-runs"):
            return httpx.Response(200, json={"check_runs": []})
        return httpx.Response(200, json={"statuses": [{"context": "ci", "state": "success"}]})

    assert go(fetch_checks, h, REF, SHA)[0].source == "status"
