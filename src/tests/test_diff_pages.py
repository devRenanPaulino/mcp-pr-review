import pytest

from pr_review_mcp.diff_pages import build_diff_pages, format_diff_page
from pr_review_mcp.models import ChangedFile, PullRequest

PATCH = "@@ -1,2 +1,2 @@\n a\n-b\n+B\n"


def arquivo(path, patch=PATCH) -> ChangedFile:
    return ChangedFile(path, "modified", additions=1, deletions=1, patch=patch)


def pr(*arquivos) -> PullRequest:
    return PullRequest(
        repo="NexaGS/app", number=7, url="u", title="t", description="", author="a",
        source_branch="x", target_branch="main", state="open", is_draft=False,
        head_sha="h", base_sha="b", files=tuple(arquivos),
    )  # fmt: skip


PR = pr(arquivo("src/App.java"), arquivo("package-lock.json"), arquivo("assets/logo.png", None))


def test_ignora_lockfiles_e_binarios_e_informa_quais_e_por_que():
    resultado = build_diff_pages(PR)
    assert len(resultado.pages) == 1
    assert "src/App.java" in resultado.pages[0]
    assert "package-lock.json" not in resultado.pages[0]
    assert [(s.path, s.reason) for s in resultado.skipped] == [
        ("package-lock.json", "lockfile"),
        ("assets/logo.png", "binário ou mídia"),
    ]


def test_include_generated_traz_tudo():
    resultado = build_diff_pages(PR, include_generated=True)
    assert resultado.skipped == ()
    assert "package-lock.json" in resultado.pages[0]
    assert "assets/logo.png" in resultado.pages[0]


def test_files_restringe_e_ignora_o_filtro_de_gerados():
    resultado = build_diff_pages(PR, files=["./package-lock.json"])
    assert resultado.skipped == ()
    assert "package-lock.json" in resultado.pages[0]
    assert "src/App.java" not in resultado.pages[0]


def test_files_com_caminho_inexistente_lista_os_arquivos_da_pr():
    with pytest.raises(ValueError, match="não fazem parte da PR: nao/existe.py") as erro:
        build_diff_pages(PR, files=["nao/existe.py"])
    assert "src/App.java" in str(erro.value)


def test_pagina_quando_o_diff_nao_cabe_em_uma_pagina():
    muitos = pr(*[arquivo(f"src/F{n}.java", PATCH * 1) for n in range(30)])
    resultado = build_diff_pages(muitos, max_chars=1500)
    assert len(resultado.pages) > 1
    juntas = "\n".join(resultado.pages)
    assert all(f"src/F{n}.java" in juntas for n in range(30))


def test_tudo_ignorado_nao_gera_paginas():
    so_lock = pr(arquivo("yarn.lock"))
    resultado = build_diff_pages(so_lock)
    assert resultado.pages == ()
    texto = format_diff_page(so_lock, resultado, page=1)
    assert "todos os arquivos foram ignorados" in texto and "include_generated" in texto


def test_pagina_tem_cabecalho_legenda_e_orientacao_para_a_proxima():
    muitos = pr(*[arquivo(f"src/F{n}.java") for n in range(30)])
    resultado = build_diff_pages(muitos, max_chars=1500)
    total = len(resultado.pages)
    primeira = format_diff_page(muitos, resultado, page=1)
    assert f"página 1/{total}" in primeira
    assert "side RIGHT" in primeira
    assert "Continue com page=2" in primeira
    ultima = format_diff_page(muitos, resultado, page=total)
    assert "(última)" in ultima and "Continue" not in ultima


def test_lista_de_ignorados_aparece_so_na_primeira_pagina():
    resultado = build_diff_pages(PR)
    assert "package-lock.json" in format_diff_page(PR, resultado, page=1)


@pytest.mark.parametrize("pagina", [0, -1, 2])
def test_pagina_inexistente_explica_quantas_existem(pagina):
    resultado = build_diff_pages(PR)
    with pytest.raises(ValueError, match="A PR tem 1 página"):
        format_diff_page(PR, resultado, page=pagina)
