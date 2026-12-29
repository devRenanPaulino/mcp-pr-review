import pytest

from pr_review_mcp.models import ChangedFile, PullRequest
from pr_review_mcp.review_flow import format_preview, to_review_comments
from pr_review_mcp.review_format import ReviewComment
from pr_review_mcp.review_validation import RejectedComment
from pr_review_mcp.verdict import Severity, Verdict

RAW = {"path": "a.py", "line": 3, "severity": "critical", "category": "Segurança", "message": "m"}


def pr() -> PullRequest:
  return PullRequest(
    repo="o/r", number=9, url="u", title="t", description="", author="a",
    source_branch="b", target_branch="main", state="open", is_draft=False,
    head_sha="abc1234def", base_sha="b", files=(),
  )  # fmt: skip


def test_converte_texto_em_enum_e_opcionais_ficam_vazios():
  (c,) = to_review_comments([RAW])
  assert c.severity is Severity.CRITICAL
  assert c.suggestion is None and c.end_line is None


def test_converte_opcionais_quando_enviados():
  (c,) = to_review_comments([{**RAW, "suggestion": "faça X", "end_line": 5}])
  assert (c.suggestion, c.end_line) == ("faça X", 5)


def test_severidade_invalida_lista_as_aceitas_e_diz_qual_comentario():
  with pytest.raises(ValueError) as e:
    to_review_comments([RAW, {**RAW, "severity": "grave"}])
  texto = str(e.value)
  assert "Comentário 2" in texto and "grave" in texto
  assert "critical, important, good_practice, suggestion" in texto


def test_campo_faltando_diz_qual():
  sem_path = {k: v for k, v in RAW.items() if k != "path"}
  with pytest.raises(ValueError, match="path"):
    to_review_comments([sem_path])


def test_previa_tem_resumo_comentarios_e_problemas():
  ok = ReviewComment("a.py", 3, Severity.CRITICAL, "Segurança", "vazou token", None, 5)
  ruim = RejectedComment(ReviewComment("b.py", 99, Severity.SUGGESTION, "x", "m"), "fora do diff")
  texto = format_preview(pr(), [ok], Verdict.REQUEST_CHANGES, [ruim])
  assert texto.startswith("# Review de o/r#9 (commit abc1234)")
  assert "## Veredito: Mudanças solicitadas" in texto
  assert "🔴 Críticos: 1" in texto and "💡 Sugestões: 1" in texto  # conta também o recusado
  assert "### a.py:3-5" in texto and "vazou token" in texto
  assert "`b.py:99`: fora do diff" in texto


def test_previa_sem_achados_nao_tem_secoes_vazias():
  texto = format_preview(pr(), [], Verdict.APPROVE)
  assert "Comentários" not in texto


def test_prevention_passa_da_entrada_para_o_comentario():
  (c,) = to_review_comments([{**RAW, "prevention": "teste todo fechamento"}])
  assert c.prevention == "teste todo fechamento"
  (d,) = to_review_comments([RAW])
  assert d.prevention is None
