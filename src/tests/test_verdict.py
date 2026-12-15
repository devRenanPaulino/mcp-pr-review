"""Prova: severidade e veredito da revisão (vale 10 pontos).

Rode com:  uv run pytest src/tests/test_verdict.py -v
A nota aparece no fim da saída.
"""

import pytest

from pr_review_mcp import verdict
from pr_review_mcp.verdict import Severity, Verdict, decide_verdict

C = Severity.CRITICAL
I = Severity.IMPORTANT  # noqa: E741
G = Severity.GOOD_PRACTICE
S = Severity.SUGGESTION


# ---------------------------------------------------------------- Questão 1 (2 pontos)
@pytest.mark.pontos(1)
def test_q1_menu_de_severidade_tem_as_quatro_opcoes():
    assert {s.name: s.value for s in Severity} == {
        "CRITICAL": "critical",
        "IMPORTANT": "important",
        "GOOD_PRACTICE": "good_practice",
        "SUGGESTION": "suggestion",
    }
    assert isinstance(Severity.CRITICAL, str)  # é texto: serve para falar com a LLM


@pytest.mark.pontos(1)
def test_q1_valor_fora_do_menu_e_recusado_e_valor_do_menu_e_aceito():
    assert Severity("critical") is Severity.CRITICAL
    assert Severity("suggestion") is Severity.SUGGESTION
    for invalido in ("importante", "grave", ""):
        with pytest.raises(ValueError):
            Severity(invalido)


# ---------------------------------------------------------------- Questão 2 (1 ponto)
@pytest.mark.pontos(1)
def test_q2_menu_de_veredito_tem_as_tres_opcoes():
    assert {v.name: v.value for v in Verdict} == {
        "APPROVE": "APPROVE",
        "APPROVE_WITH_CAVEATS": "APPROVE_WITH_CAVEATS",
        "REQUEST_CHANGES": "REQUEST_CHANGES",
    }


# ---------------------------------------------------------------- Questão 3 (4 pontos)
@pytest.mark.pontos(1)
def test_q3a_sem_apontamentos_ou_so_leves_aprova():
    for lista in ([], [G], [S], [G] * 50, [S] * 50, [G, S] * 20):
        assert decide_verdict(lista) is Verdict.APPROVE, lista


@pytest.mark.pontos(1)
def test_q3b_de_1_a_3_importantes_aprova_com_ressalvas():
    for lista in ([I], [I] * 3, [I] * 3 + [G] * 10 + [S] * 10):
        assert decide_verdict(lista) is Verdict.APPROVE_WITH_CAVEATS, lista


@pytest.mark.pontos(1)
def test_q3c_mais_de_3_importantes_reprova():
    for lista in ([I] * 4, [I] * 4 + [G] * 10 + [S] * 10, [I] * 20):
        assert decide_verdict(lista) is Verdict.REQUEST_CHANGES, lista


@pytest.mark.pontos(1)
def test_q3d_qualquer_critico_reprova_mesmo_com_o_resto_perfeito():
    for lista in ([C], [C] + [G] * 50, [C] + [S] * 50, [C, I], [C] * 3 + [I] * 3):
        assert decide_verdict(lista) is Verdict.REQUEST_CHANGES, lista


# ---------------------------------------------------------------- Questão 4 (1 ponto)
@pytest.mark.pontos(1)
def test_q4_o_limite_e_uma_constante_e_nao_um_numero_solto_no_codigo(monkeypatch):
    assert verdict.MAX_IMPORTANT_FOR_APPROVAL == 3
    monkeypatch.setattr(verdict, "MAX_IMPORTANT_FOR_APPROVAL", 5)
    assert decide_verdict([I] * 5) is Verdict.APPROVE_WITH_CAVEATS
    assert decide_verdict([I] * 6) is Verdict.REQUEST_CHANGES


# ---------------------------------------------------------------- Questão 5 (2 pontos)
@pytest.mark.pontos(1)
def test_q5a_a_ordem_dos_apontamentos_nao_importa():
    assert decide_verdict([G, I, S, C, I]) is Verdict.REQUEST_CHANGES
    assert decide_verdict([S, I, G, I]) is Verdict.APPROVE_WITH_CAVEATS
    assert decide_verdict([I, I, I, G, I]) is Verdict.REQUEST_CHANGES


@pytest.mark.pontos(1)
def test_q5b_aceita_qualquer_iteravel_e_le_uma_vez_so():
    assert decide_verdict(s for s in [I, I]) is Verdict.APPROVE_WITH_CAVEATS  # gerador só anda uma vez
    assert decide_verdict((C,)) is Verdict.REQUEST_CHANGES
    assert decide_verdict(iter([])) is Verdict.APPROVE
    assert decide_verdict(iter([I] * 4)) is Verdict.REQUEST_CHANGES
