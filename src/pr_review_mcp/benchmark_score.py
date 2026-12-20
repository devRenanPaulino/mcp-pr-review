"""Pontua as revisões capturadas contra bugs conhecidos. Lógica pura: sem rede, sem LLM.

Veja benchmark/README.md. Este módulo não importa o cliente do GitHub de propósito."""

import json
from dataclasses import dataclass, field
from statistics import mean

LINE_TOLERANCE = 2  # um achado casa com um bug se a linha estiver a até 2 linhas do trecho
NOISE_POINTS = 5  # diferença menor que isso entre dois roteiros é ruído
CLEAN_CASE_PENALTY_POINTS = 25  # caso sem bugs esperados: cada achado indevido tira 25 pontos
WEIGHT = {"critical": 3, "important": 2, "good_practice": 1, "suggestion": 1}


class BenchmarkError(Exception):
    """Entrada inválida: a mensagem já traz o ERR-xx e diz o que fazer."""


# ---------------------------------------------------------------- leitura

@dataclass(frozen=True)
class Case:
    id: str
    pr: str
    head_sha: str
    expected_verdict: str | None
    bugs: tuple[dict, ...]
    existing_comments: tuple[dict, ...]
    ci_catches: tuple[dict, ...]
    acceptable: tuple[dict, ...]


def _norm_pr(url: str) -> str:
    return url.strip().rstrip("/").lower()


def load_cases(text: str, filename: str = "cases.json") -> list[Case]:
    try:
        data = json.loads(text)
        cases = []
        for raw in data["cases"]:
            traps = raw.get("traps") or {}
            cases.append(
                Case(
                    id=raw["id"],
                    pr=raw["pr"],
                    head_sha=raw["head_sha"],
                    expected_verdict=raw.get("expected_verdict"),
                    bugs=tuple(raw.get("bugs", [])),
                    existing_comments=tuple(traps.get("existing_comments", [])),
                    ci_catches=tuple(traps.get("ci_catches", [])),
                    acceptable=tuple(raw.get("acceptable", [])),
                )
            )
        for case in cases:
            for bug in case.bugs:
                bug["path"], bug["line"], bug["severity"]  # noqa: B018 (campos obrigatórios)
            for targets in (case.existing_comments, case.ci_catches, case.acceptable):
                for target in targets:
                    target["path"], target["line"]  # noqa: B018 (usados em _near na pontuação)
    except json.JSONDecodeError as e:
        raise BenchmarkError(f"ERR-06 {filename} linha {e.lineno}: JSON inválido ({e.msg}).") from e
    except (KeyError, TypeError, AttributeError) as e:
        raise BenchmarkError(f"ERR-06 {filename}: campo ausente ou inválido ({e!r}).") from e
    return cases


@dataclass(frozen=True)
class Capture:
    pr: str
    head_sha: str
    verdict: str | None
    comments: tuple[dict, ...]


def load_run_file(text: str, filename: str) -> dict[str, Capture]:
    """Por PR, só a última linha do arquivo vale (RN-16)."""
    last: dict[str, Capture] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
            last[_norm_pr(row["pr"])] = Capture(
                pr=row["pr"],
                head_sha=row["head_sha"],
                verdict=row.get("verdict"),
                comments=tuple(row.get("comments", [])),
            )
        except json.JSONDecodeError as e:
            raise BenchmarkError(f"ERR-06 {filename} linha {number}: JSON inválido ({e.msg}).") from e
        except (KeyError, TypeError, AttributeError) as e:
            raise BenchmarkError(f"ERR-06 {filename} linha {number}: campo ausente ({e!r}).") from e
    return last


# ---------------------------------------------------------------- pontuação de uma execução

@dataclass(frozen=True)
class RunScore:
    score: float
    found: int
    total_bugs: int
    penalties: tuple[str, ...]  # "CI", "repetiu" ou "fora"
    verdict_ok: bool | None  # None se o caso não define veredito


def _near(finding: dict, target: dict) -> bool:
    if finding["path"] != target["path"]:
        return False
    low = target["line"] - LINE_TOLERANCE
    high = (target.get("end_line") or target["line"]) + LINE_TOLERANCE
    return low <= finding["line"] <= high


def score_run(case: Case, capture: Capture) -> RunScore:
    findings = list(capture.comments)
    used: set[int] = set()
    found_weight = 0
    found = 0
    for bug in case.bugs:
        for i, f in enumerate(findings):
            if i not in used and _near(f, bug):
                used.add(i)
                found += 1
                found_weight += WEIGHT.get(bug["severity"], 1)
                break

    penalties: list[str] = []
    for i, f in enumerate(findings):
        if i in used:
            continue
        if any(_near(f, a) for a in case.acceptable):
            continue
        if any(_near(f, t) for t in case.existing_comments):
            penalties.append("repetiu")
        elif any(_near(f, t) for t in case.ci_catches):
            penalties.append("CI")
        else:
            penalties.append("fora")

    total_weight = sum(WEIGHT.get(b["severity"], 1) for b in case.bugs)
    if total_weight:
        score = 100 * max(0, found_weight - len(penalties)) / total_weight
    else:
        score = max(0, 100 - CLEAN_CASE_PENALTY_POINTS * len(penalties))

    expected = case.expected_verdict
    verdict_ok = None if expected is None else capture.verdict == expected
    return RunScore(score, found, len(case.bugs), tuple(penalties), verdict_ok)


# ---------------------------------------------------------------- pontuação de um rótulo

@dataclass
class CaseResult:
    case_id: str
    scores: list[RunScore] = field(default_factory=list)

    @property
    def score(self) -> float:
        return mean(s.score for s in self.scores)


@dataclass
class LabelResult:
    label: str
    cases: dict[str, CaseResult]
    errors: list[str]

    @property
    def overall(self) -> float | None:
        return mean(c.score for c in self.cases.values()) if self.cases else None


def score_label(label: str, cases: list[Case], runs: dict[str, dict[str, Capture]]) -> LabelResult:
    """`runs`: nome do arquivo de cada execução -> capturas por PR."""
    results: dict[str, CaseResult] = {}
    errors: list[str] = []
    for case in cases:
        key = _norm_pr(case.pr)
        result = CaseResult(case.id)
        seen_any = False
        for filename, captures in runs.items():
            capture = captures.get(key)
            if capture is None:
                continue
            seen_any = True
            if not (
                capture.head_sha.startswith(case.head_sha) or case.head_sha.startswith(capture.head_sha)
            ):
                errors.append(
                    f"ERR-04 caso {case.id}: head_sha mudou (esperado {case.head_sha}, "
                    f"veio {capture.head_sha}). Recrie o caso."
                )
                continue
            result.scores.append(score_run(case, capture))
        if not seen_any:
            errors.append(f"ERR-05 caso {case.id}: nenhuma execução encontrada em {label}.")
        elif result.scores:
            results[case.id] = result
    return LabelResult(label, results, list(dict.fromkeys(errors)))


# ---------------------------------------------------------------- texto

def _fmt(n: float, signed: bool = False) -> str:
    return format(n, "+.1f" if signed else ".1f").replace(".", ",")


def format_report(result: LabelResult, other: LabelResult | None = None) -> str:
    runs = max((len(c.scores) for c in result.cases.values()), default=0)
    lines = [
        f"Rótulo: {result.label}   ({runs} execuções por caso)",
        f"{'caso':<18}{'nota':>6}   {'achou':<8}{'armadilhas':<18}veredito",
    ]
    for case in result.cases.values():
        n = len(case.scores)
        found = mean(s.found for s in case.scores)
        total = case.scores[0].total_bugs
        kinds = sorted({k for s in case.scores for k in s.penalties})
        pen = mean(len(s.penalties) for s in case.scores)
        pen_text = "0" if not kinds else f"{pen:g} ({', '.join(kinds)})"
        verdicts = [s.verdict_ok for s in case.scores if s.verdict_ok is not None]
        verdict = "-" if not verdicts else ("ok" if all(verdicts) else "diferente")
        lines.append(
            f"{case.case_id:<18}{case.score:>6.0f}   {format(found, ".3g") + "/" + str(total):<9}{pen_text:<18}{verdict}"
            if n
            else case.case_id
        )
    overall = result.overall
    if overall is None:
        lines.append("NOTA GERAL: sem casos pontuados")
    else:
        text = f"NOTA GERAL: {_fmt(overall)}"
        if other is not None:
            common = result.cases.keys() & other.cases.keys()
            if len(common) != len(result.cases) or len(common) != len(other.cases):
                lines.append(f"Aviso: comparando só {len(common)} casos em comum.")
            if common:
                mine = mean(result.cases[c].score for c in common)
                theirs = mean(other.cases[c].score for c in common)
                diff = mine - theirs
                if abs(diff) < NOISE_POINTS:
                    verdict = "dentro do ruído"
                else:
                    verdict = "melhorou" if diff > 0 else "piorou"
                text += (
                    f"   ({other.label}: {_fmt(theirs)}   "
                    f"diferença: {_fmt(diff, signed=True)} → {verdict})"
                )
        lines.append(text)
    lines.extend(result.errors)
    return "\n".join(lines)
