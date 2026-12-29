from pr_review_mcp.models import ChangedFile, PullRequest
from pr_review_mcp.review_payload import build_review_payload
from pr_review_mcp.review_format import ReviewComment
from pr_review_mcp.verdict import Severity, Verdict


def pr() -> PullRequest:
  return PullRequest(
    repo="o/r", number=1, url="u", title="t", description="", author="a",
    source_branch="b", target_branch="main", state="open", is_draft=False,
    head_sha="abc1234def", base_sha="b", files=(ChangedFile("a.py", "modified", 1, 1, "@@ -1 +1 @@\n-a\n+b\n"),),
  )  # fmt: skip


def comment(sev=Severity.CRITICAL, line=5, end_line=None, suggestion=None) -> ReviewComment:
  return ReviewComment("a.py", line, sev, "Segurança", "problema", suggestion, end_line)


def test_commit_e_veredito_vem_dos_comentarios():
  p = build_review_payload(pr(), [comment()])
  assert p["commit_id"] == "abc1234def"
  assert p["event"] == "COMMENT"
  assert p["body"].startswith("## Veredito: Mudanças solicitadas")


def test_aprovado_com_ressalvas_so_aparece_no_texto_e_o_evento_segue_comment():
  p = build_review_payload(pr(), [comment(Severity.IMPORTANT)])
  assert p["event"] == "COMMENT"
  assert "Aprovado com ressalvas" in p["body"]


def test_sem_comentarios_aprova():
  p = build_review_payload(pr(), [])
  assert p["event"] == "COMMENT"
  assert p["comments"] == []


def test_nunca_aprova_nem_reprova_no_github_seja_qual_for_o_veredito():
  for sev in Severity:
    assert build_review_payload(pr(), [comment(sev)])["event"] == "COMMENT"
  assert build_review_payload(pr(), [comment(Severity.IMPORTANT)] * 5)["event"] == "COMMENT"


def test_comentario_de_uma_linha_nao_tem_start_line():
  c = build_review_payload(pr(), [comment(line=7)])["comments"][0]
  assert c["path"] == "a.py" and c["line"] == 7 and c["side"] == "RIGHT"
  assert "start_line" not in c
  assert c["body"].startswith("🔴 **Crítico** · Segurança")


def test_trecho_usa_line_como_ultima_linha_e_start_line_como_primeira():
  c = build_review_payload(pr(), [comment(line=7, end_line=12)])["comments"][0]
  assert (c["start_line"], c["line"]) == (7, 12)
  assert c["start_side"] == "RIGHT"


def test_end_line_igual_a_line_conta_como_uma_linha_so():
  c = build_review_payload(pr(), [comment(line=7, end_line=7)])["comments"][0]
  assert "start_line" not in c


def test_corpo_do_review_inclui_o_resumo_da_llm_e_a_conclusao():
  p = build_review_payload(pr(), [comment()], summary="A PR muda o login.")
  assert "### Resumo\n\nA PR muda o login." in p["body"]
  assert "### Conclusão" in p["body"]


def test_nao_ha_aviso_de_propria_pr_no_corpo():
  assert "própria PR" not in build_review_payload(pr(), [comment()])["body"]


def test_prevention_aparece_no_comentario_publicado_depois_da_sugestao():
  c = ReviewComment("a.py", 5, Severity.IMPORTANT, "Regra", "problema", "corrija", None, "revise todos os fechamentos")
  corpo = build_review_payload(pr(), [c])["comments"][0]["body"]
  assert "**Sugestão:** corrija" in corpo
  assert corpo.index("**Sugestão:**") < corpo.index("**Para não voltar a acontecer:** revise todos os fechamentos")


def test_sem_prevention_o_comentario_nao_muda():
  assert "Para não voltar" not in build_review_payload(pr(), [comment()])["comments"][0]["body"]
