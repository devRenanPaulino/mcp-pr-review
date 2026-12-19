"""Monta o JSON que o GitHub espera para criar um review (sem falar com a internet)."""

from collections.abc import Sequence

from pr_review_mcp.models import PullRequest
from pr_review_mcp.review_format import ReviewComment, format_comment
from pr_review_mcp.review_summary import build_review_body
from pr_review_mcp.verdict import Verdict, decide_verdict

def build_review_payload(
  pr: PullRequest,
  comments: Sequence[ReviewComment],
  verdict: Verdict | None = None,
  *,
  summary: str = "",
) -> dict:
  """O review é sempre publicado como COMMENT: o servidor comenta, nunca aprova nem reprova.

  O veredito calculado aparece só no texto, como recomendação."""
  severities = [c.severity for c in comments]
  verdict = verdict or decide_verdict(severities)

  return {
    "commit_id": pr.head_sha,
    "event": "COMMENT",
    "body": build_review_body(severities, verdict, summary),
    "comments": [_to_github_comment(c) for c in comments],
  }


def _to_github_comment(comment: ReviewComment) -> dict:
  last = comment.end_line if comment.end_line is not None else comment.line
  item = {
    "path": comment.path,
    "line": last,  # no GitHub, `line` é a ÚLTIMA linha do trecho
    "side": "RIGHT",
    "body": format_comment(comment),
  }
  if last > comment.line:
    item["start_line"] = comment.line
    item["start_side"] = "RIGHT"
  return item
