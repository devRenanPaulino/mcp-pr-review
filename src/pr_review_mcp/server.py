from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from pr_review_mcp.github_client import GitHubError, fetch_pull_request
from pr_review_mcp.github_url import parse_pr_url
from pr_review_mcp.overview import format_overview

mcp = MCPServer("pr-review")


@mcp.tool()
async def inspecionar_pr_url(url: str) -> str:
    """Lê uma Pull Request do GitHub a partir do link e devolve a visão geral:
    título, descrição, autor, branches e arquivos alterados.
    Use como primeiro passo para revisar uma PR."""
    try:
        ref = parse_pr_url(url)
        pr = await fetch_pull_request(ref)
    except (ValueError, GitHubError) as e:
        # Falhas esperadas viram ToolError: a mensagem chega até a LLM.
        raise ToolError(str(e)) from e
    return format_overview(pr)


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
