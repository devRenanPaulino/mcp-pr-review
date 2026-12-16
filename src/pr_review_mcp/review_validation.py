"""Confere se cada comentário da LLM aponta para uma linha que o GitHub aceita.

O GitHub só deixa comentar linhas que aparecem no diff do PR. Se um único
comentário apontar para fora, ele recusa o review inteiro. 
"""

from collections.abc import Iterable
from dataclasses import dataclass

from pr_review_mcp.diff import parse_hunks
from pr_review_mcp.models import PullRequest
from pr_review_mcp.review_format import ReviewComment


@dataclass(frozen=True)
class RejectedComment:
  comment: ReviewComment
  reason: str


@dataclass(frozen=True)
class ValidationResult:
  valid: tuple[ReviewComment, ...]
  rejected: tuple[RejectedComment, ...]


def commentable_lines(patch: str) -> frozenset[int]:
  """Números de linha do código NOVO que o GitHub aceita comentar (linhas + e de contexto)."""
  return frozenset(
    line.new_line
    for hunk in parse_hunks(patch)
    for line in hunk.lines
    if line.new_line is not None
  )


def _problem(comment: ReviewComment, lines_by_path: dict[str, frozenset[int] | None]) -> str | None:
  if comment.path not in lines_by_path:
    return f"O arquivo '{comment.path}' não faz parte deste PR."

  lines = lines_by_path[comment.path]
  if lines is None:
    return f"O arquivo '{comment.path}' não tem diff disponível (binário ou grande demais)."

  last = comment.end_line if comment.end_line is not None else comment.line
  if last < comment.line:
    return f"end_line ({last}) não pode ser menor que line ({comment.line})."

  missing = [n for n in range(comment.line, last + 1) if n not in lines]
  if missing:
    return (
      f"A linha {missing[0]} de '{comment.path}' não aparece no diff. "
      "Comente só linhas numeradas por pr_diff, dentro do mesmo trecho."
    )
  return None


def validate_comments(comments: Iterable[ReviewComment], pr: PullRequest) -> ValidationResult:
  lines_by_path = {
    f.path: commentable_lines(f.patch) if f.patch else None
    for f in pr.files
  }

  valid: list[ReviewComment] = []
  rejected: list[RejectedComment] = []

  for comment in comments:
    reason = _problem(comment, lines_by_path)
    if reason is None:
      valid.append(comment)
    else:
      rejected.append(RejectedComment(comment, reason))

  return ValidationResult(valid=tuple(valid), rejected=tuple(rejected))
