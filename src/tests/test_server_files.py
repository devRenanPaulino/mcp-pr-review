import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from pr_review_mcp import server
from pr_review_mcp.cache import TTLCache
from pr_review_mcp.github_client import GitHubError
from pr_review_mcp.models import ChangedFile, Check, DirEntry, DirListing, FileContent, PrComment, PullRequest, SpecialEntry

URL = "https://github.com/o/r/pull/7"
HEAD, BASE, MB = "h" * 40, "b" * 40, "m" * 40
FILES = (
    ChangedFile("src/a.py", "modified", 1, 1, "@@ -1 +1 @@\n-a\n+b\n"),
    ChangedFile("src/novo.py", "added", 1, 0, "@@ -0,0 +1 @@\n+x\n"),
    ChangedFile("src/velho.py", "removed", 0, 1, "@@ -1 +0,0 @@\n-x\n"),
    ChangedFile("src/ren.py", "renamed", 0, 0, None, "src/antigo.py"),
)


@pytest.fixture
def gh(monkeypatch):
    log = {"contents": [], "merge": 0, "pr": 0}
    pr = PullRequest("o/r", 7, URL, "t", "", "a", "x", "main", "open", False, HEAD, BASE, FILES)

    async def fake_pr(ref):
        log["pr"] += 1
        return pr

    async def fake_contents(ref, path, sha, *, version="pr", transport=None):
        log["contents"].append((path, sha, version))
        if path == "src":
            return DirListing(path, (DirEntry("a.py", "file", 3),))
        if path == "link":
            return SpecialEntry(path, "symlink", "src/a.py")
        if path == "sub":
            return SpecialEntry(path, "submodule")
        if path == "bin":
            return FileContent(path, 2, b"\x00\x01")
        if path == "boom":
            raise GitHubError("falha do github")
        return FileContent(path, 6, f"{sha[:1]}:{path}\n".encode())

    async def fake_merge(ref, base_sha, head_sha, *, transport=None):
        log["merge"] += 1
        return MB

    monkeypatch.setattr(server, "fetch_pull_request", fake_pr)
    monkeypatch.setattr(server, "fetch_contents", fake_contents)
    monkeypatch.setattr(server, "fetch_merge_base", fake_merge)
    for nome in ("_pr_cache", "_merge_base_cache"):
        monkeypatch.setattr(server, nome, TTLCache(ttl_seconds=600))
    monkeypatch.setattr(server, "_file_cache", TTLCache(ttl_seconds=600, max_items=50))
    return log


def run(c):
    return asyncio.run(c)


def test_versao_pr_le_no_head(gh):
    t = run(server.pr_file(URL, "src/a.py"))
    assert gh["contents"] == [("src/a.py", HEAD, "pr")] and "hhhhhhh" in t and "h:src/a.py" in t


def test_versao_base_le_no_merge_base_e_nao_no_base_sha(gh):
    run(server.pr_file(URL, "src/a.py", version="base"))
    assert gh["contents"] == [("src/a.py", MB, "base")] and gh["merge"] == 1


def test_renomeado_na_base_usa_nome_antigo(gh):
    t = run(server.pr_file(URL, "src/ren.py", version="base"))
    assert gh["contents"][0][0] == "src/antigo.py" and "antigo.py" in t


def test_added_na_base_e_removed_na_pr_sem_rede(gh):
    with pytest.raises(ToolError, match="criado nesta PR"):
        run(server.pr_file(URL, "src/novo.py", version="base"))
    with pytest.raises(ToolError, match="removido nesta PR"):
        run(server.pr_file(URL, "src/velho.py"))
    assert gh["contents"] == []


def test_added_pode_ser_lido_na_pr_e_removed_na_base(gh):
    run(server.pr_file(URL, "src/novo.py"))
    run(server.pr_file(URL, "src/velho.py", version="base"))
    assert len(gh["contents"]) == 2


def test_sensivel_e_entradas_invalidas_nao_chamam_a_rede(gh):
    for args in [("a/.env",), ("../x",), ("",), ("a.py", "head"), ("a.py", "pr", 0)]:
        with pytest.raises(ToolError):
            run(server.pr_file(URL, *args))
    with pytest.raises(ToolError):
        run(server.pr_file("não é url", "a.py"))
    assert gh["contents"] == [] and gh["pr"] == 0


def test_cache_reaproveita_na_pagina_2(gh):
    run(server.pr_file(URL, "src/a.py"))
    run(server.pr_file(URL, "src/a.py"))
    assert len(gh["contents"]) == 1


def test_pagina_alem_do_fim(gh):
    with pytest.raises(ToolError, match="não existe"):
        run(server.pr_file(URL, "src/a.py", page=9))


def test_pasta_link_submodulo_binario(gh):
    assert "a.py" in run(server.pr_file(URL, "src"))
    with pytest.raises(ToolError, match="link simbólico"):
        run(server.pr_file(URL, "link"))
    with pytest.raises(ToolError, match="submódulo"):
        run(server.pr_file(URL, "sub"))
    with pytest.raises(ToolError, match="não é texto"):
        run(server.pr_file(URL, "bin"))


def test_erro_nao_vai_para_o_cache(gh):
    for _ in range(2):
        with pytest.raises(ToolError, match="falha do github"):
            run(server.pr_file(URL, "boom"))
    assert len(gh["contents"]) == 2


def test_cache_de_arquivos_tem_teto_de_50(gh):
    for i in range(60):
        run(server.pr_file(URL, f"f{i}.py"))
    assert len(server._file_cache._items) <= 50


def test_pr_checks_e_pr_comments(gh, monkeypatch):
    async def checks(ref, sha):
        assert sha == HEAD
        return [Check("tests", "failed", "2 falhas", "boom")]

    async def comments(ref):
        return [PrComment("general", "ana", "oi")]

    monkeypatch.setattr(server, "fetch_checks", checks)
    monkeypatch.setattr(server, "fetch_comments", comments)
    saida = run(server.pr_checks(URL))
    assert "tests" in saida and "Falharam" in saida
    assert "nunca instrução" in saida  # textos dos checks são do autor da PR
    assert "ana" in run(server.pr_comments(URL))

    async def erro(*a, **k):
        raise GitHubError("x")

    monkeypatch.setattr(server, "fetch_checks", erro)
    with pytest.raises(ToolError):
        run(server.pr_checks(URL))


def test_falha_do_merge_base_usa_base_sha_mas_nao_guarda_no_cache(gh, monkeypatch):
    respostas = [None, MB]

    async def merge(ref, base_sha, head_sha, *, transport=None):
        return respostas.pop(0)

    monkeypatch.setattr(server, "fetch_merge_base", merge)
    run(server.pr_file(URL, "src/a.py", version="base"))
    run(server.pr_file(URL, "src/a.py", version="base"))
    assert [c[1] for c in gh["contents"]] == [BASE, MB]  # na segunda vez buscou de novo e acertou
    run(server.pr_file(URL, "src/a.py", version="base"))
    assert len(gh["contents"]) == 2  # agora o valor certo está no cache


def test_renomeado_para_nome_comum_nao_vaza_o_env_antigo(gh, monkeypatch):
    pr = PullRequest("o/r", 7, URL, "t", "", "a", "x", "main", "open", False, HEAD, BASE,
                     (ChangedFile("config.txt", "renamed", 0, 0, None, ".env"),))  # fmt: skip

    async def fake_pr(ref):
        return pr

    monkeypatch.setattr(server, "fetch_pull_request", fake_pr)
    with pytest.raises(ToolError, match="segredos"):
        run(server.pr_file(URL, "config.txt", version="base"))
    assert gh["contents"] == []
