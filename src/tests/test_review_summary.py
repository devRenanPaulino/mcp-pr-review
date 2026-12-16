from pr_review_mcp.review_summary import OWN_PR_NOTE, build_review_body, explain_verdict
from pr_review_mcp.verdict import Severity, Verdict

C = Severity.CRITICAL
I = Severity.IMPORTANT  # noqa: E741
G = Severity.GOOD_PRACTICE


def test_conclusao_de_cada_veredito():
  assert explain_verdict([], Verdict.APPROVE) == "**Aprovado:** nenhum problema crítico ou importante."
  assert explain_verdict([I, I], Verdict.APPROVE_WITH_CAVEATS) == (
    "**Aprovado com ressalvas:** 2 problemas importantes para corrigir, sem nenhum crítico."
  )
  assert "1 problema importante para" in explain_verdict([I], Verdict.APPROVE_WITH_CAVEATS)


def test_motivo_quando_ha_critico():
  texto = explain_verdict([C, I], Verdict.REQUEST_CHANGES)
  assert texto == "**Mudanças solicitadas:** 1 problema crítico. Corrija antes de aprovar."
  assert "3 problemas críticos" in explain_verdict([C, C, C], Verdict.REQUEST_CHANGES)


def test_motivo_quando_passa_do_limite_de_importantes():
  texto = explain_verdict([I] * 4, Verdict.REQUEST_CHANGES)
  assert "4 problemas importantes (o limite para aprovar é 3)" in texto
  assert "crítico" not in texto


def test_motivo_com_critico_e_excesso_de_importantes_junta_os_dois():
  texto = explain_verdict([C] + [I] * 5, Verdict.REQUEST_CHANGES)
  assert "1 problema crítico e 5 problemas importantes" in texto


def test_corpo_tem_veredito_totais_resumo_e_conclusao_nessa_ordem():
  corpo = build_review_body([C, G], Verdict.REQUEST_CHANGES, "  A PR muda o login.  ")
  titulo = corpo.index("## Veredito: Mudanças solicitadas")
  totais = corpo.index("🔴 Críticos: 1")
  resumo = corpo.index("### Resumo\n\nA PR muda o login.")
  conclusao = corpo.index("### Conclusão")
  assert titulo < totais < resumo < conclusao


def test_sem_resumo_a_secao_nao_aparece():
  corpo = build_review_body([], Verdict.APPROVE, "   ")
  assert "### Resumo" not in corpo
  assert "### Conclusão" in corpo


def test_aviso_de_propria_pr_entra_na_conclusao():
  corpo = build_review_body([C], Verdict.REQUEST_CHANGES, "", OWN_PR_NOTE)
  assert corpo.endswith(OWN_PR_NOTE)
  assert corpo.index("### Conclusão") < corpo.index(OWN_PR_NOTE)
