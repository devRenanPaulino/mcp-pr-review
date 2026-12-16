"""Texto do resumo do review: veredito, resumo curto da LLM e conclusão com o motivo."""

from collections.abc import Iterable

from pr_review_mcp.review_format import count_by_severity, format_summary
from pr_review_mcp.verdict import MAX_IMPORTANT_FOR_APPROVAL, Severity, Verdict

OWN_PR_NOTE = (
  "> O GitHub não permite aprovar nem pedir mudanças na própria PR, então este review foi "
  "publicado como comentário. O veredito acima continua valendo."
)


def _plural(n: int, singular: str, plural: str) -> str:
  return f"{n} {singular if n == 1 else plural}"


def explain_verdict(severities: Iterable[Severity], verdict: Verdict) -> str:
  """A conclusão em uma frase, com o motivo do veredito."""
  counts = count_by_severity(severities)
  critical = counts[Severity.CRITICAL]
  important = counts[Severity.IMPORTANT]

  if verdict is Verdict.REQUEST_CHANGES:
    reasons = []
    if critical:
      reasons.append(_plural(critical, "problema crítico", "problemas críticos"))
    if important > MAX_IMPORTANT_FOR_APPROVAL:
      reasons.append(
        f"{_plural(important, 'problema importante', 'problemas importantes')} "
        f"(o limite para aprovar é {MAX_IMPORTANT_FOR_APPROVAL})"
      )
    return f"**Mudanças solicitadas:** {' e '.join(reasons)}. Corrija antes de aprovar."

  if verdict is Verdict.APPROVE_WITH_CAVEATS:
    return (
      f"**Aprovado com ressalvas:** {_plural(important, 'problema importante', 'problemas importantes')} "
      "para corrigir, sem nenhum crítico."
    )

  return "**Aprovado:** nenhum problema crítico ou importante."


def build_review_body(
  severities: Iterable[Severity],
  verdict: Verdict,
  summary: str = "",
  note: str = "",
) -> str:
  """O texto do topo do review: veredito, totais, resumo da LLM e conclusão."""
  severities = list(severities)
  parts = [format_summary(severities, verdict)]
  if summary.strip():
    parts.append(f"### Resumo\n\n{summary.strip()}")
  conclusion = explain_verdict(severities, verdict)
  if note:
    conclusion += f"\n\n{note}"
  parts.append(f"### Conclusão\n\n{conclusion}")
  return "\n\n".join(parts)
