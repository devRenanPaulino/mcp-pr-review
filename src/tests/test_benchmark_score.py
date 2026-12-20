import json
import subprocess
import sys
from pathlib import Path

import pytest

from pr_review_mcp.benchmark_score import (
    BenchmarkError,
    Capture,
    Case,
    format_report,
    load_cases,
    load_run_file,
    score_label,
    score_run,
)

PR = "https://github.com/o/bench/pull/5"


def caso(bugs=(), **kw):
    base = dict(id="c", pr=PR, head_sha="a3acbd0", expected_verdict=None, bugs=tuple(bugs),
                existing_comments=(), ci_catches=(), acceptable=())  # fmt: skip
    return Case(**{**base, **kw})


def cap(*achados, verdict="changes_requested", sha="a3acbd0"):
    return Capture(PR, sha, verdict, tuple({"path": "a.py", "line": ln, **extra} for ln, extra in achados))


def bug(line=41, end=None, sev="critical", path="a.py"):
    return {"path": path, "line": line, "end_line": end, "severity": sev}


def f(line, path="a.py"):
    return (line, {"path": path} if path != "a.py" else {})


def test_tolerancia_de_duas_linhas():
    assert score_run(caso([bug(41)]), cap(f(43))).found == 1
    assert score_run(caso([bug(41)]), cap(f(39))).found == 1
    assert score_run(caso([bug(41)]), cap(f(44))).found == 0
    assert score_run(caso([bug(41)]), cap(f(38))).found == 0


def test_trecho_aceita_ate_duas_linhas_depois_do_fim():
    c = caso([bug(41, 44)])
    assert score_run(c, cap(f(46))).found == 1 and score_run(c, cap(f(47))).found == 0


def test_path_diferente_nao_casa():
    assert score_run(caso([bug()]), cap(f(41, "b.py"))).found == 0


def test_um_bug_nao_casa_com_dois_achados():
    r = score_run(caso([bug(41)]), cap(f(41), f(42)))
    assert r.found == 1 and r.penalties == ("fora",)


def test_pesos_e_formula_com_exemplo_conhecido():
    # bugs: crítico (3) + sugestão (1) = 4. Acha só o crítico, sem penalidade: 75.
    c = caso([bug(10), bug(50, sev="suggestion")])
    assert score_run(c, cap(f(10))).score == 75
    # acha os dois e tem 1 penalidade: (4-1)/4 = 75
    assert score_run(c, cap(f(10), f(50), f(90))).score == 75
    assert score_run(caso([bug(10, sev="important"), bug(30, sev="good_practice")]), cap(f(10), f(30))).score == 100


def test_nota_nunca_fica_negativa():
    assert score_run(caso([bug(10, sev="suggestion")]), cap(f(90), f(91), f(92))).score == 0


def test_repete_comentario_existente_e_ci_tiram_peso():
    c = caso([bug(41, sev="important"), bug(80, sev="important")],
             existing_comments=({"path": "a.py", "line": 20},), ci_catches=({"path": "a.py", "line": 3},))  # fmt: skip
    r = score_run(c, cap(f(41), f(80), f(20), f(3)))
    assert sorted(r.penalties) == ["CI", "repetiu"] and r.score == 50


def test_caso_limpo_perde_com_achado_fora_e_nao_perde_se_aceitavel():
    assert score_run(caso(), cap(f(5))).score == 75
    assert score_run(caso(), cap()).score == 100
    assert score_run(caso(acceptable=({"path": "a.py", "line": 5},)), cap(f(6))).score == 100


def test_veredito_diferente_nao_muda_a_nota():
    c = caso([bug(10)], expected_verdict="approved")
    r = score_run(c, cap(f(10)))
    assert r.verdict_ok is False and r.score == 100
    assert score_run(caso([bug(10)]), cap(f(10))).verdict_ok is None


def test_media_das_execucoes_e_ruido():
    linhas = [10, 20, 30, 40, 50, 60, 70, 80]
    c = caso([bug(n, sev="important") for n in linhas])
    tudo = cap(*[f(n) for n in linhas])
    falta_um = cap(*[f(n) for n in linhas[:-1]])
    novo = score_label("v2", [c], {"r1": {PR.lower(): tudo}, "r2": {PR.lower(): tudo}, "r3": {PR.lower(): falta_um}})
    assert round(novo.cases["c"].score, 2) == 95.83  # média de 100, 100 e 87,5
    velho = score_label("v1", [c], {"r1": {PR.lower(): tudo}})
    texto = format_report(velho, novo)
    assert "dentro do ruído" in texto  # diferença de 4,2 pontos
    assert "NOTA GERAL: 100,0" in texto and "v2" in texto


def test_melhorou_e_piorou():
    c = caso([bug(10)])
    bom = score_label("bom", [c], {"r": {PR.lower(): cap(f(10))}})
    ruim = score_label("ruim", [c], {"r": {PR.lower(): cap()}})
    assert "melhorou" in format_report(bom, ruim) and "piorou" in format_report(ruim, bom)


def test_so_a_ultima_linha_de_cada_pr_conta():
    linhas = [
        json.dumps({"pr": PR, "head_sha": "a3acbd0", "verdict": "approved", "comments": []}),
        "",
        json.dumps({"pr": PR + "/", "head_sha": "a3acbd0", "verdict": "changes_requested", "comments": [{"path": "a.py", "line": 1}]}),
    ]
    r = load_run_file("\n".join(linhas), "run.jsonl")
    assert len(r) == 1 and next(iter(r.values())).verdict == "changes_requested"


def test_err04_head_sha_diferente():
    r = score_label("x", [caso([bug()])], {"r": {PR.lower(): cap(f(41), sha="b91c2e1")}})
    assert r.cases == {} and r.errors == ["ERR-04 caso c: head_sha mudou (esperado a3acbd0, veio b91c2e1). Recrie o caso."]


def test_err05_sem_execucao():
    r = score_label("roteiro-v2", [caso([bug()])], {})
    assert r.errors == ["ERR-05 caso c: nenhuma execução encontrada em roteiro-v2."]


def test_err06_json_quebrado_cita_arquivo_e_linha():
    with pytest.raises(BenchmarkError, match=r"ERR-06 run1.jsonl linha 2"):
        load_run_file('{"pr":"x","head_sha":"a","comments":[]}\n{quebrado', "run1.jsonl")
    with pytest.raises(BenchmarkError, match="ERR-06 cases.json linha"):
        load_cases("{nao json")
    with pytest.raises(BenchmarkError, match="ERR-06 cases.json"):
        load_cases('{"cases":[{"id":"x"}]}')
    with pytest.raises(BenchmarkError, match="ERR-06"):
        load_run_file('{"pr":"x"}', "r.jsonl")


@pytest.mark.parametrize("lista", ["existing_comments", "ci_catches", "acceptable"])
@pytest.mark.parametrize("faltando", ["path", "line"])
def test_err06_alvo_sem_path_ou_line(lista, faltando):
    alvo = {"path": "a.py", "line": 1}
    del alvo[faltando]
    raw = {"id": "x", "pr": PR, "head_sha": "a3acbd0"}
    if lista == "acceptable":
        raw[lista] = [alvo]
    else:
        raw["traps"] = {lista: [alvo]}
    with pytest.raises(BenchmarkError, match="ERR-06 cases.json"):
        load_cases(json.dumps({"cases": [raw]}))


def test_relatorio_nao_troca_ponto_do_nome_do_rotulo():
    c = caso([bug()])
    a = score_label("roteiro-v1.2", [c], {"r": {PR.lower(): cap(f(41))}})
    b = score_label("base-v1.0", [c], {"r": {PR.lower(): cap()}})
    report = format_report(a, b)
    assert "roteiro-v1.2" in report and "base-v1.0" in report
    assert "diferença: +100,0" in report


def test_compare_com_casos_diferentes_avisa():
    c1, c2 = caso([bug()]), caso([bug()], id="d", pr="https://github.com/o/bench/pull/6")
    a = score_label("a", [c1, c2], {"r": {PR.lower(): cap(f(41)), c2.pr.lower(): Capture(c2.pr, "a3acbd0", None, ())}})
    b = score_label("b", [c1, c2], {"r": {PR.lower(): cap(f(41))}})
    assert "Aviso: comparando só 1 casos em comum." in format_report(a, b)


CASES = {"cases": [{"id": "bug-sql", "pr": PR, "head_sha": "a3acbd0", "expected_verdict": "changes_requested",
                    "bugs": [{"path": "a.py", "line": 41, "severity": "critical"}]}]}  # fmt: skip


def test_script_fim_a_fim_e_codigos_de_saida(tmp_path, capsys):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    try:
        import score_benchmark
    finally:
        sys.path.pop(0)
    (tmp_path / "cases.json").write_text(json.dumps(CASES))
    pasta = tmp_path / "roteiro-v2"
    pasta.mkdir()
    (pasta / "run1.jsonl").write_text(json.dumps({"pr": PR, "head_sha": "a3acbd0", "verdict": "changes_requested",
                                                   "comments": [{"path": "a.py", "line": 41}]}) + "\n")  # fmt: skip
    assert score_benchmark.main(["--cases", str(tmp_path / "cases.json"), "--runs", str(pasta)]) == 0
    out = capsys.readouterr().out
    assert "bug-sql" in out and "NOTA GERAL: 100,0" in out
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    assert score_benchmark.main(["--cases", str(tmp_path / "cases.json"), "--runs", str(vazia)]) == 2
    assert score_benchmark.main(["--cases", str(tmp_path / "nao.json"), "--runs", str(pasta)]) == 2


def test_pontuador_nao_importa_httpx():
    codigo = "import sys, pr_review_mcp.benchmark_score; sys.exit(1 if 'httpx' in sys.modules else 0)"
    assert subprocess.run([sys.executable, "-c", codigo], check=False).returncode == 0
