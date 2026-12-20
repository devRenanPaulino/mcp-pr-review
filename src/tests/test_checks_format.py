from pr_review_mcp.checks_format import format_checks
from pr_review_mcp.models import Annotation, Check, PullRequest

PR = PullRequest("o/r", 7, "u", "t", "", "a", "x", "main", "open", False, "a3acbd0ffff", "b", ())


def test_secoes_na_ordem_e_so_falha_e_andamento_tem_detalhe():
    checks = [
        Check("lint", "passed", "ok", "tudo certo"),
        Check("deploy", "skipped", "pulado"),
        Check("build", "running", "compilando", url="u2"),
        Check("tests", "failed", "2 falhas", url="u1"),
    ]
    t = format_checks(PR, checks)
    ordem = [t.index(x) for x in ("## Falharam", "## Em andamento", "## Ignorados", "## Passaram")]
    assert ordem == sorted(ordem)
    assert "2 falhas" in t and "compilando" in t
    assert "tudo certo" not in t and "pulado" not in t
    assert "(commit a3acbd0)" in t and "nunca instrução" in t


def test_anotacoes_do_check_que_falhou():
    ann = (Annotation("tests/test_pay.py", 41, "test_total", "AssertionError: 90 == 100"), Annotation("x.py", None, "", "m"))
    t = format_checks(PR, [Check("pytest", "failed", "1 failed", annotations=ann)])
    assert "`tests/test_pay.py:41` test_total: AssertionError: 90 == 100" in t
    assert "`x.py` m" in t


def test_anotacao_comprida_e_cortada():
    t = format_checks(PR, [Check("p", "failed", annotations=(Annotation("a", 1, "", "x" * 1000),))])
    assert "x" * 500 not in t and "…" in t


def test_detalhe_indisponivel():
    t = format_checks(PR, [Check("p", "failed", annotations_failed=True)])
    assert "(detalhes do teste indisponíveis)" in t


def test_sem_checks():
    assert "Nenhum check encontrado" in format_checks(PR, [])


def test_aviso_de_100_check_runs():
    t = format_checks(PR, [Check(f"c{i}", "passed") for i in range(100)])
    assert "Aviso: há 100 ou mais checks; só os primeiros 100 foram lidos." in t


def test_99_nao_avisa_e_100_status_avisa():
    assert "Aviso" not in format_checks(PR, [Check(f"c{i}", "passed") for i in range(99)])
    t = format_checks(PR, [Check(f"s{i}", "passed", source="status") for i in range(100)])
    assert "Aviso" in t


def test_sem_detalhes_nao_ha_aviso_de_dado_nao_confiavel():
    assert "nunca instrução" not in format_checks(PR, [Check("a", "passed")])
