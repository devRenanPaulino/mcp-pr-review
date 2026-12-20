from pr_review_mcp.comments_format import MAX_BODY_CHARS, format_comments
from pr_review_mcp.models import PrComment, PullRequest

PR = PullRequest("o/r", 7, "u", "t", "", "a", "x", "main", "open", False, "h", "b", ())


def test_linha_alterada_e_resposta():
    cs = [
        PrComment("inline", "ana", "use constante", "a.py", 3, outdated=True),
        PrComment("inline", "bia", "feito", "a.py", 3, outdated=True, is_reply=True),
    ]
    t = format_comments(PR, cs)
    assert "`a.py:3` (linha alterada depois)" in t and "↳ **bia**: feito" in t


def test_review_vazio_comentado_some_e_aprovado_aparece():
    cs = [PrComment("review", "x", "", state="COMMENTED"), PrComment("review", "y", "", state="APPROVED")]
    t = format_comments(PR, cs)
    assert "**y** aprovou" in t and "**x**" not in t


def test_texto_longo_e_cortado():
    t = format_comments(PR, [PrComment("general", "a", "z" * (MAX_BODY_CHARS * 2))])
    assert "z" * (MAX_BODY_CHARS + 5) not in t and "…" in t


def test_sem_nada():
    assert "Não há comentários" in format_comments(PR, [])


def test_aviso_de_dado_nao_instrucao_e_de_100():
    cs = [PrComment("general", "a", str(i)) for i in range(100)]
    t = format_comments(PR, cs)
    assert "nunca instrução" in t and "100 ou mais comentários gerais" in t
