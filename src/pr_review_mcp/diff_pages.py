"""Monta as páginas de diff de uma PR: escolhe os arquivos, desenha e pagina."""

from dataclasses import dataclass

from pr_review_mcp.diff_format import format_file_blocks
from pr_review_mcp.file_filter import skip_reason
from pr_review_mcp.models import PullRequest
from pr_review_mcp.pagination import paginate

DEFAULT_PAGE_CHARS = 40_000
HEADROOM = 600  # folga para o título e a cerca de código de cada bloco
MAX_PATHS_IN_ERROR = 40

LEGEND = (
    "Legenda: o número à esquerda é a linha no arquivo NOVO (use side RIGHT ao comentar). "
    "Linhas com prefixo L foram removidas e mostram o número no arquivo ANTIGO (side LEFT)."
)


@dataclass(frozen=True)
class SkippedFile:
    path: str
    reason: str


@dataclass(frozen=True)
class DiffPages:
    pages: tuple[str, ...]
    skipped: tuple[SkippedFile, ...]


def _normalize(path: str) -> str:
    path = path.strip().replace("\\", "/")
    while path.startswith(("./", "/")):
        path = path[2:] if path.startswith("./") else path[1:]
    return path


def build_diff_pages(
    pr: PullRequest,
    *,
    files: list[str] | None = None,
    include_generated: bool = False,
    max_chars: int = DEFAULT_PAGE_CHARS,
) -> DiffPages:
    """Gera as páginas de diff.

    Se `files` for informado, só esses arquivos entram, e o filtro de gerados
    não se aplica (quem pediu o arquivo quer vê-lo).
    """
    by_path = {f.path: f for f in pr.files}
    skipped: list[SkippedFile] = []

    if files:
        wanted = list(dict.fromkeys(_normalize(p) for p in files))
        unknown = [p for p in wanted if p not in by_path]
        if unknown:
            shown = ", ".join(list(by_path)[:MAX_PATHS_IN_ERROR])
            raise ValueError(
                f"Estes arquivos não fazem parte da PR: {', '.join(unknown)}. "
                f"Arquivos da PR: {shown}"
            )
        selected = [by_path[p] for p in wanted]
    else:
        selected = []
        for file in pr.files:
            reason = None if include_generated else skip_reason(file.path)
            if reason:
                skipped.append(SkippedFile(file.path, reason))
            else:
                selected.append(file)

    budget = max(max_chars - HEADROOM, 1000)
    blocks = [block for file in selected for block in format_file_blocks(file, budget)]
    return DiffPages(tuple(paginate(blocks, max_chars)), tuple(skipped))


def format_diff_page(pr: PullRequest, result: DiffPages, page: int) -> str:
    """O texto final de uma página, com cabeçalho, legenda e orientação de navegação."""
    total = len(result.pages)
    skipped_text = ""
    if result.skipped:
        items = ", ".join(f"`{s.path}` ({s.reason})" for s in result.skipped)
        skipped_text = f"\nArquivos ignorados por não precisarem de revisão: {items}.\n"

    if total == 0:
        return (
            f"# Diff da PR #{pr.number} ({pr.repo})\n{skipped_text}\n"
            "Não há alterações para revisar: todos os arquivos foram ignorados. "
            "Use include_generated=true para vê-los."
        )
    if not 1 <= page <= total:
        raise ValueError(f"A página {page} não existe. A PR tem {total} página(s) de diff.")

    header = f"# Diff da PR #{pr.number} ({pr.repo}) · página {page}/{total}\n\n{LEGEND}\n"
    if page == 1:
        header += skipped_text
    footer = (
        f"— Página {page}/{total}. Continue com page={page + 1}."
        if page < total
        else f"— Página {page}/{total} (última). Você leu todas as alterações."
    )
    return f"{header}\n{result.pages[page - 1]}\n\n{footer}"
