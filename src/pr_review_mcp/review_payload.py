"""Monta o JSON que o GitHub espera para criar um review (sem falar com a internet)."""

from collections.abc import Sequence

from pr_review_mcp.models import PullRequest
from pr_review_mcp.review_format import ReviewComment, format_comment
from pr_review_mcp.review_summary import OWN_PR_NOTE, build_review_body
from pr_review_mcp.verdict import Verdict, decide_verdict

# O GitHub só conhece APPROVE, REQUEST_CHANGES e COMMENT. "Aprovado com ressalvas"
# vira APPROVE, e as ressalvas aparecem no texto do resumo.
GITHUB_EVENT = {
  Verdict.APPROVE: "APPROVE",
  Verdict.APPROVE_WITH_CAVEATS: "APPROVE",
  Verdict.REQUEST_CHANGES: "REQUEST_CHANGES",
}


def build_review_payload(
  pr: PullRequest,
  comments: Sequence[ReviewComment],
  verdict: Verdict | None = None,
  *,
  event: str | None = None,
  summary: str = "",
) -> dict:
  """`event` permite forçar outro tipo (ex.: COMMENT, quando o autor da PR é o próprio revisor)."""
  severities = [c.severity for c in comments]
  verdict = verdict or decide_verdict(severities)
  # Se o evento foi trocado por COMMENT (própria PR), o resumo avisa o motivo.
  note = OWN_PR_NOTE if event == "COMMENT" and GITHUB_EVENT[verdict] != "COMMENT" else ""

  return {
    "commit_id": pr.head_sha,
    "event": event or GITHUB_EVENT[verdict],
    "body": build_review_body(severities, verdict, summary, note),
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
