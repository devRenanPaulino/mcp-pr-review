import json

import pytest

from pr_review_mcp import capture
from pr_review_mcp.review_format import ReviewComment
from pr_review_mcp.verdict import Severity, Verdict

C = ReviewComment("app/pay.py", 41, Severity.CRITICAL, "Regra de negócio", "msg", None, 44)


def gravar(**kw):
    base = dict(url="https://github.com/o/r/pull/3", head_sha="a3acbd0", dry_run=True, rejected=0,
                verdict=Verdict.REQUEST_CHANGES, comments=[C])  # fmt: skip
    capture.record(**{**base, **kw})


def test_sem_variavel_nao_grava_nada(monkeypatch, tmp_path):
    monkeypatch.delenv(capture.CAPTURE_ENV, raising=False)
    monkeypatch.chdir(tmp_path)
    gravar()
    assert list(tmp_path.iterdir()) == []


def test_grava_uma_linha_json_por_chamada(monkeypatch, tmp_path):
    arq = tmp_path / "run1.jsonl"
    monkeypatch.setenv(capture.CAPTURE_ENV, str(arq))
    gravar()
    gravar(dry_run=False, verdict=Verdict.APPROVE, comments=[])
    linhas = [json.loads(x) for x in arq.read_text(encoding="utf-8").splitlines()]
    assert len(linhas) == 2
    assert linhas[0] == {
        "pr": "https://github.com/o/r/pull/3", "head_sha": "a3acbd0", "dry_run": True, "rejected": 0,
        "verdict": "changes_requested",
        "comments": [{"path": "app/pay.py", "line": 41, "end_line": 44, "severity": "critical", "category": "Regra de negócio"}],
    }  # fmt: skip
    assert linhas[1]["verdict"] == "approved" and linhas[1]["comments"] == []


def test_nomes_de_veredito_cobrem_o_enum():
    assert set(capture.VERDICT_NAME) == set(Verdict)


def test_pasta_inexistente_nao_levanta_e_nao_vaza_conteudo(monkeypatch, tmp_path, caplog):
    monkeypatch.setenv(capture.CAPTURE_ENV, str(tmp_path / "nao" / "existe" / "r.jsonl"))
    gravar()
    assert "captura do benchmark falhou" in caplog.text and "msg" not in caplog.text


def test_pr_submit_review_captura_nos_tres_caminhos(monkeypatch, tmp_path):
    import asyncio

    from pr_review_mcp import server
    from pr_review_mcp.cache import TTLCache
    from pr_review_mcp.models import ChangedFile, PullRequest

    url = "https://github.com/o/r/pull/7"
    pr = PullRequest("o/r", 7, url, "t", "", "a", "x", "main", "open", False, "abc1234def", "b",
                     (ChangedFile("a.py", "modified", 1, 1, "@@ -1 +1 @@\n-a\n+b\n"),))  # fmt: skip

    async def fake_pr(ref):
        return pr

    async def fake_submit(ref, payload):
        return "https://github.com/o/r/pull/7#review-1"

    monkeypatch.setattr(server, "fetch_pull_request", fake_pr)
    monkeypatch.setattr(server, "submit_review", fake_submit)
    monkeypatch.setattr(server, "_pr_cache", TTLCache(ttl_seconds=600))
    arq = tmp_path / "r.jsonl"
    monkeypatch.setenv(capture.CAPTURE_ENV, str(arq))

    def achado(line):
        return {"path": "a.py", "line": line, "severity": "critical", "category": "X", "message": "m"}

    run = lambda c: asyncio.run(c)  # noqa: E731
    run(server.pr_submit_review(url, [achado(1)], dry_run=True))
    run(server.pr_submit_review(url, [achado(1)]))
    run(server.pr_submit_review(url, [achado(99)]))
    linhas = [json.loads(x) for x in arq.read_text().splitlines()]
    assert [(x["dry_run"], x["rejected"]) for x in linhas] == [(True, 0), (False, 0), (False, 1)]
