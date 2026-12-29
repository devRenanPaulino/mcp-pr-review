"""Peças do fluxo de publicar um review: entrada da LLM -> ReviewComment -> prévia em texto."""

from collections.abc import Sequence
from typing import Annotated, NotRequired, TypedDict

from pydantic import Field

from pr_review_mcp.models import PullRequest
from pr_review_mcp.review_format import ReviewComment, format_comment
from pr_review_mcp.review_summary import build_review_body
from pr_review_mcp.review_validation import RejectedComment
from pr_review_mcp.verdict import Severity, Verdict


class CommentInput(TypedDict):
  """Um achado da revisão, como a LLM envia."""

  path: Annotated[str, Field(description="Caminho do arquivo, igual ao mostrado por pr_diff.")]
  line: Annotated[
    int,
    Field(description="Número da linha (coluna da esquerda de pr_diff, só linhas novas). Início do trecho."),
  ]
  severity: Annotated[
    str, Field(description="Um de: critical, important, good_practice, suggestion.")
  ]
  category: Annotated[
    str, Field(description="Assunto em uma ou duas palavras: Segurança, Desempenho, Regra de negócio...")
  ]
  message: Annotated[str, Field(description="O problema e por que importa, curto e objetivo.")]
  suggestion: NotRequired[Annotated[str, Field(description="Como corrigir, se houver caminho claro.")]]
  prevention: NotRequired[
    Annotated[
      str,
      Field(
        description="Como evitar que o mesmo tipo de problema volte (prática durável, ponto de atenção). "
        "Use só quando houver algo concreto a dizer."
      ),
    ]
  ]
  end_line: NotRequired[
    Annotated[int, Field(description="Última linha, se o problema ocupa um trecho (mesmo bloco do diff).")]
  ]


SEVERITY_VALUES = ", ".join(s.value for s in Severity)


def to_review_comments(raw: Sequence[CommentInput]) -> list[ReviewComment]:
  comments: list[ReviewComment] = []
  for n, item in enumerate(raw, start=1):
    try:
      severity = Severity(item["severity"])
    except ValueError:
      raise ValueError(
        f"Comentário {n}: severidade '{item['severity']}' inválida. Use: {SEVERITY_VALUES}."
      ) from None
    except KeyError:
      raise ValueError(f"Comentário {n}: falta o campo 'severity'.") from None

    try:
      comments.append(
        ReviewComment(
          path=item["path"],
          line=item["line"],
          severity=severity,
          category=item["category"],
          message=item["message"],
          suggestion=item.get("suggestion"),
          end_line=item.get("end_line"),
          prevention=item.get("prevention"),
        )
      )
    except KeyError as e:
      raise ValueError(f"Comentário {n}: falta o campo {e}.") from None
  return comments


def _where(comment: ReviewComment) -> str:
  if comment.end_line is not None and comment.end_line != comment.line:
    return f"{comment.path}:{comment.line}-{comment.end_line}"
  return f"{comment.path}:{comment.line}"


def format_preview(
  pr: PullRequest,
  comments: Sequence[ReviewComment],
  verdict: Verdict,
  rejected: Sequence[RejectedComment] = (),
  summary: str = "",
) -> str:
  """O review inteiro em texto: serve de prévia (dry_run) e de cópia para o chat."""
  severities = [c.severity for c in comments] + [r.comment.severity for r in rejected]
  blocks = [
    f"# Review de {pr.repo}#{pr.number} (commit {pr.head_sha[:7]})",
    build_review_body(severities, verdict, summary),
  ]

  if comments:
    blocks.append(f"## Comentários nas linhas ({len(comments)})")
    for c in comments:
      blocks.append(f"### {_where(c)}\n\n{format_comment(c)}")

  if rejected:
    lines = [f"- `{_where(r.comment)}`: {r.reason}" for r in rejected]
    blocks.append(f"## Comentários com problema ({len(rejected)})\n\n" + "\n".join(lines))

  return "\n\n".join(blocks)
