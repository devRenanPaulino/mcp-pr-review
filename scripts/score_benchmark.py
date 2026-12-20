"""Pontua as execuções de um rótulo contra os bugs conhecidos e, se pedido, compara com outro.

Uso, na raiz do repositório:
  uv run python scripts/score_benchmark.py --cases benchmark/cases.json --runs benchmark/runs/roteiro-v2 \
      [--compare benchmark/runs/roteiro-v1]

Termina com código 2 se algum caso ficou de fora (ERR-04, ERR-05) ou se um arquivo é inválido (ERR-06).
"""

import argparse
import sys
from pathlib import Path

from pr_review_mcp.benchmark_score import (
    BenchmarkError,
    Case,
    LabelResult,
    format_report,
    load_cases,
    load_run_file,
    score_label,
)


def score_folder(folder: Path, cases: list[Case]) -> LabelResult:
    files = sorted(folder.glob("*.jsonl")) + sorted(folder.glob("*.json"))
    runs = {f.name: load_run_file(f.read_text(encoding="utf-8"), f.name) for f in files}
    return score_label(folder.name, cases, runs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--runs", required=True, type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args(argv)

    try:
        cases = load_cases(args.cases.read_text(encoding="utf-8"), args.cases.name)
        result = score_folder(args.runs, cases)
        other = score_folder(args.compare, cases) if args.compare else None
    except BenchmarkError as e:
        print(e, file=sys.stderr)
        return 2
    except OSError as e:
        print(f"ERR-06 {e.filename}: não consegui ler ({type(e).__name__}).", file=sys.stderr)
        return 2

    print(format_report(result, other))
    return 2 if result.errors else 0


if __name__ == "__main__":
    sys.exit(main())
