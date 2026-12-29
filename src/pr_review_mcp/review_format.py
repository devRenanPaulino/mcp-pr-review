from dataclasses import dataclass
from pr_review_mcp.verdict import Severity, Verdict
from collections.abc import Iterable

SEVERITY_LABELS = {
    Severity.CRITICAL: "🔴 **Crítico**",
    Severity.IMPORTANT: "🟡 **Importante**",
    Severity.GOOD_PRACTICE: "🔵 **Boas práticas**",
    Severity.SUGGESTION: "💡 **Sugestão**",
}

SUMMARY_LABELS = {
    Severity.CRITICAL: "🔴 Críticos",
    Severity.IMPORTANT: "🟡 Importantes",
    Severity.GOOD_PRACTICE: "🔵 Boas práticas",
    Severity.SUGGESTION: "💡 Sugestões",
}

VERDICT_TEXT = {
    Verdict.APPROVE: "Aprovado",
    Verdict.APPROVE_WITH_CAVEATS: "Aprovado com ressalvas",
    Verdict.REQUEST_CHANGES: "Mudanças solicitadas",
}

@dataclass(frozen=True)
class ReviewComment:
  path: str
  line: int
  severity: Severity
  category: str
  message: str
  suggestion: str | None = None
  end_line: int | None = None
  prevention: str | None = None  # como evitar que o mesmo problema volte (prática durável)

def count_by_severity(severities: Iterable[Severity]) -> dict[Severity, int]:
  counts = {
    Severity.CRITICAL: 0,
    Severity.IMPORTANT: 0,
    Severity.GOOD_PRACTICE: 0,
    Severity.SUGGESTION: 0,
  }

  for severity in severities:
    counts[severity] += 1
  return counts

def format_comment(comment: ReviewComment) -> str:
  parts = [
    f"{SEVERITY_LABELS[comment.severity]} · {comment.category}",
    comment.message,
  ]
  if comment.suggestion:
    parts.append(f"**Sugestão:** {comment.suggestion}")
  if comment.prevention:
    parts.append(f"**Para não voltar a acontecer:** {comment.prevention}")
  return "\n\n".join(parts)

def format_summary(severities: Iterable[Severity], verdict: Verdict) -> str:
  counts = count_by_severity(severities)
  totals = " · ".join(f"{SUMMARY_LABELS[s]}: {counts[s]}" for s in Severity)
  return f"## Veredito: {VERDICT_TEXT[verdict]}\n\n{totals}"
