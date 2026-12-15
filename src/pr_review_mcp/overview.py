"""Transforma uma PullRequest no texto que a LLM vai ler."""

from pr_review_mcp.models import PullRequest

MAX_DESCRIPTION_CHARS = 4000
MAX_FILES_LISTED = 200


def format_overview(pr: PullRequest) -> str:
    additions = sum(f.additions for f in pr.files)
    deletions = sum(f.deletions for f in pr.files)
    state = pr.state + (" (rascunho)" if pr.is_draft else "")

    description = pr.description.strip() or "(sem descrição)"
    if len(description) > MAX_DESCRIPTION_CHARS:
        description = description[:MAX_DESCRIPTION_CHARS] + "\n… (descrição cortada)"

    lines = [
        f"# PR #{pr.number}: {pr.title}",
        f"- Repositório: {pr.repo}",
        f"- Autor: {pr.author}",
        f"- Branches: `{pr.source_branch}` para `{pr.target_branch}`",
        f"- Estado: {state}",
        f"- Commit analisado: `{pr.head_sha[:7]}`",
        f"- Arquivos alterados: {len(pr.files)} (+{additions} −{deletions})",
        f"- Link: {pr.url}",
        "",
        "## Descrição",
        description,
        "",
        "## Arquivos alterados",
    ]
    for f in pr.files[:MAX_FILES_LISTED]:
        lines.append(f"- `{f.path}` ({f.status}, +{f.additions} −{f.deletions})")
    hidden = len(pr.files) - MAX_FILES_LISTED
    if hidden > 0:
        lines.append(f"- … e mais {hidden} arquivos")
    lines += [
        "",
        "## Próximo passo",
        "Leia as alterações de código com a tool `pr_diff` (comece pela página 1).",
    ]
    return "\n".join(lines)
