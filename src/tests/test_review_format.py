"""Prova 2: comentário de revisão e resumo (vale 10 pontos).

Rode com:  uv run pytest src/tests/test_review_format.py -v
A nota aparece no fim da saída.
"""

import dataclasses

import pytest

from pr_review_mcp.review_format import (
    ReviewComment,
    count_by_severity,
    format_comment,
    format_summary,
)
from pr_review_mcp.verdict import Severity, Verdict

C = Severity.CRITICAL
I = Severity.IMPORTANT  # noqa: E741
G = Severity.GOOD_PRACTICE
S = Severity.SUGGESTION


def comentario(**mudancas) -> ReviewComment:
    base = dict(
        path="src/app.py",
        line=10,
        severity=C,
        category="Segurança",
        message="A senha é comparada em texto puro.",
    )
    return ReviewComment(**{**base, **mudancas})


# ---------------------------------------------------------------- Questão 1 (2 pontos)
@pytest.mark.pontos(1)
def test_q1_comentario_guarda_os_campos_e_os_opcionais_comecam_vazios():
    c = comentario()
    assert (c.path, c.line, c.severity, c.category) == ("src/app.py", 10, C, "Segurança")
    assert c.message == "A senha é comparada em texto puro."
    assert c.suggestion is None
    assert c.end_line is None


@pytest.mark.pontos(1)
def test_q1_comentario_nao_pode_ser_alterado_depois_de_criado():
    c = comentario()
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.line = 99  # type: ignore[misc]
    assert comentario() == comentario()  # dois iguais são iguais


# ---------------------------------------------------------------- Questão 2 (2 pontos)
@pytest.mark.pontos(1)
def test_q2_contagem_traz_as_quatro_severidades_mesmo_as_zeradas():
    assert count_by_severity([]) == {C: 0, I: 0, G: 0, S: 0}
    assert count_by_severity([C, I, I, S]) == {C: 1, I: 2, G: 0, S: 1}


@pytest.mark.pontos(1)
def test_q2_contagem_aceita_qualquer_iteravel():
    assert count_by_severity(s for s in [G, G, G]) == {C: 0, I: 0, G: 3, S: 0}
    assert count_by_severity((I, I)) == {C: 0, I: 2, G: 0, S: 0}
    assert count_by_severity(iter([S])) == {C: 0, I: 0, G: 0, S: 1}


# ---------------------------------------------------------------- Questão 3 (3 pontos)
@pytest.mark.pontos(1)
def test_q3_cabecalho_do_comentario_de_cada_severidade():
    esperado = {
        C: "🔴 **Crítico** · Segurança",
        I: "🟡 **Importante** · Segurança",
        G: "🔵 **Boas práticas** · Segurança",
        S: "💡 **Sugestão** · Segurança",
    }
    for severidade, cabecalho in esperado.items():
        texto = format_comment(comentario(severity=severidade))
        assert texto.split("\n\n")[0] == cabecalho


@pytest.mark.pontos(1)
def test_q3_sem_sugestao_o_comentario_tem_so_cabecalho_e_mensagem():
    texto = format_comment(comentario())
    assert texto == (
        "🔴 **Crítico** · Segurança\n\n"
        "A senha é comparada em texto puro."
    )


@pytest.mark.pontos(1)
def test_q3_com_sugestao_ela_vem_por_ultimo_e_texto_vazio_nao_conta():
    texto = format_comment(comentario(suggestion="Use hash com bcrypt."))
    assert texto == (
        "🔴 **Crítico** · Segurança\n\n"
        "A senha é comparada em texto puro.\n\n"
        "**Sugestão:** Use hash com bcrypt."
    )
    assert "Sugestão:" not in format_comment(comentario(suggestion=""))


# ---------------------------------------------------------------- Questão 4 (3 pontos)
@pytest.mark.pontos(1)
def test_q4_resumo_completo():
    texto = format_summary([C, I, I, G, G, G, S], Verdict.REQUEST_CHANGES)
    assert texto == (
        "## Veredito: Mudanças solicitadas\n\n"
        "🔴 Críticos: 1 · 🟡 Importantes: 2 · 🔵 Boas práticas: 3 · 💡 Sugestões: 1"
    )


@pytest.mark.pontos(1)
def test_q4_texto_de_cada_veredito():
    esperado = {
        Verdict.APPROVE: "Aprovado",
        Verdict.APPROVE_WITH_CAVEATS: "Aprovado com ressalvas",
        Verdict.REQUEST_CHANGES: "Mudanças solicitadas",
    }
    for veredito, texto in esperado.items():
        assert format_summary([], veredito).startswith(f"## Veredito: {texto}\n\n")


@pytest.mark.pontos(1)
def test_q4_resumo_sem_apontamentos_mostra_tudo_zerado_e_aceita_gerador():
    texto = format_summary((s for s in []), Verdict.APPROVE)
    assert texto.endswith("🔴 Críticos: 0 · 🟡 Importantes: 0 · 🔵 Boas práticas: 0 · 💡 Sugestões: 0")
