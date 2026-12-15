from dataclasses import replace

from pr_review_mcp.models import ChangedFile, PullRequest
from pr_review_mcp.overview import MAX_DESCRIPTION_CHARS, MAX_FILES_LISTED, format_overview


def arquivo(n: int = 1) -> ChangedFile:
    return ChangedFile(f"src/F{n}.java", "modified", additions=3, deletions=1)


BASE = PullRequest(
    repo="NexaGS/nexa-springboot",
    number=8,
    url="https://github.com/NexaGS/nexa-springboot/pull/8",
    title="fix: altera o import",
    description="Login inválido caía no handler genérico",
    author="devRenanPaulino",
    source_branch="fix/login",
    target_branch="main",
    state="open",
    is_draft=False,
    head_sha="aaa",
    base_sha="bbb",
    files=(arquivo(1), arquivo(2)),
)


def test_mostra_o_essencial_da_pr():
    texto = format_overview(BASE)
    assert "# PR #8: fix: altera o import" in texto
    assert "Autor: devRenanPaulino" in texto
    assert "`fix/login` para `main`" in texto
    assert "Commit analisado: `aaa`" in texto
    assert "Arquivos alterados: 2 (+6 −2)" in texto
    assert "- `src/F1.java` (modified, +3 −1)" in texto
    assert "Login inválido caía no handler genérico" in texto


def test_marca_rascunho():
    assert "open (rascunho)" in format_overview(replace(BASE, is_draft=True))


def test_pr_sem_descricao():
    assert "(sem descrição)" in format_overview(replace(BASE, description="   "))


def test_descricao_enorme_e_cortada():
    texto = format_overview(replace(BASE, description="x" * (MAX_DESCRIPTION_CHARS + 500)))
    assert "(descrição cortada)" in texto
    assert "x" * (MAX_DESCRIPTION_CHARS + 1) not in texto


def test_lista_enorme_de_arquivos_e_resumida():
    arquivos = tuple(arquivo(n) for n in range(MAX_FILES_LISTED + 7))
    texto = format_overview(replace(BASE, files=arquivos))
    assert "e mais 7 arquivos" in texto
    assert f"src/F{MAX_FILES_LISTED}.java" not in texto


def test_aponta_para_a_tool_de_diff():
    texto = format_overview(BASE)
    assert "## Próximo passo" in texto
    assert "`pr_diff`" in texto
