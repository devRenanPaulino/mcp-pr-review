import os

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from pr_review_mcp.cache import TTLCache
from pr_review_mcp.diff_pages import DEFAULT_PAGE_CHARS, build_diff_pages, format_diff_page
from pr_review_mcp.github_client import GitHubError, fetch_pull_request
from pr_review_mcp.github_url import parse_pr_url
from pr_review_mcp.models import PullRequest
from pr_review_mcp.overview import format_overview

mcp = MCPServer("pr-review")

# Guarda a PR por 10 minutos: ler 5 páginas de diff não precisa de 5 buscas no GitHub,
# e todas as páginas vêm do mesmo commit (o que garante uma leitura consistente).
CACHE_TTL_SECONDS = 600
_pr_cache: TTLCache[PullRequest] = TTLCache(ttl_seconds=CACHE_TTL_SECONDS)


async def _load_pull_request(url: str, *, fresh: bool) -> PullRequest:
    ref = parse_pr_url(url)
    key = (ref.owner.lower(), ref.repo.lower(), ref.number)
    pr = None if fresh else _pr_cache.get(key)
    if pr is None:
        pr = await fetch_pull_request(ref)
        _pr_cache.set(key, pr)
    return pr


def _page_chars() -> int:
    """Tamanho de cada página do diff. Ajustável por PR_REVIEW_PAGE_CHARS (útil para modelos pequenos)."""
    try:
        return max(int(os.environ.get("PR_REVIEW_PAGE_CHARS", DEFAULT_PAGE_CHARS)), 2000)
    except ValueError:
        return DEFAULT_PAGE_CHARS


@mcp.tool()
async def inspecionar_pr_url(url: str, refresh: bool = False) -> str:
    """Lê uma Pull Request do GitHub a partir do link e devolve a visão geral:
    título, descrição, autor, branches e arquivos alterados.
    Use como primeiro passo para revisar uma PR. Os dados ficam guardados por
    10 minutos; use refresh=true se a PR recebeu commits novos desde a última leitura."""
    try:
        pr = await _load_pull_request(url, fresh=refresh)
    except (ValueError, GitHubError) as e:
        # Falhas esperadas viram ToolError: a mensagem chega até a LLM.
        raise ToolError(str(e)) from e
    return format_overview(pr)


@mcp.tool()
async def pr_diff(
    url: str,
    page: int = 1,
    files: list[str] | None = None,
    include_generated: bool = False,
) -> str:
    """Mostra as alterações de código (o diff) de uma Pull Request, com o número de
    cada linha, dividido em páginas. Leia todas as páginas, da 1 até a última.
    Lockfiles, binários e arquivos gerados ficam de fora (include_generated=true
    para vê-los). Use `files` com caminhos da PR para ver só alguns arquivos."""
    try:
        pr = await _load_pull_request(url, fresh=False)
        result = build_diff_pages(
            pr, files=files, include_generated=include_generated, max_chars=_page_chars()
        )
        return format_diff_page(pr, result, page)
    except (ValueError, GitHubError) as e:
        raise ToolError(str(e)) from e


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
