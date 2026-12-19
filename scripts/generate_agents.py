"""Gera os arquivos de agente (agents/) a partir do roteiro em review_guide.py.

Uso, na raiz do repositório: uv run python scripts/generate_agents.py
"""

from pathlib import Path

from pr_review_mcp.review_guide import REVIEW_GUIDE

DESCRIPTION = (
    "Revisa Pull Requests do GitHub com o servidor MCP pr-review: lê o diff, aponta problemas "
    "por linha com severidade e publica o review. Use quando o usuário enviar o link de uma PR."
)
INTRO = "O usuário vai te enviar o link de uma Pull Request. Revise-a seguindo o roteiro abaixo."

AGENTS = {
    "pr-reviewer.claude.md": "pr-reviewer",  # copiar para .claude/agents/pr-reviewer.md
    "pr-reviewer.agent.md": "PR Reviewer",  # copiar para .github/agents/ (Copilot)
}


def render(name: str) -> str:
    return f"---\nname: {name}\ndescription: {DESCRIPTION}\n---\n\n{INTRO}\n\n{REVIEW_GUIDE}"


def main() -> None:
    folder = Path(__file__).resolve().parent.parent / "agents"
    folder.mkdir(exist_ok=True)
    for filename, name in AGENTS.items():
        (folder / filename).write_text(render(name), encoding="utf-8", newline="\n")
        print(f"gerado: agents/{filename}")


if __name__ == "__main__":
    main()
