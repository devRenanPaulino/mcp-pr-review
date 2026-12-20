"""Captura opcional dos reviews, para medir o roteiro no benchmark (veja benchmark/README.md).

Só age se a variável PR_REVIEW_CAPTURE_FILE estiver definida. Nunca bloqueia o review."""

import json
import logging
import os
from collections.abc import Sequence

from pr_review_mcp.review_format import ReviewComment
from pr_review_mcp.verdict import Verdict

logger = logging.getLogger(__name__)

CAPTURE_ENV = "PR_REVIEW_CAPTURE_FILE"

VERDICT_NAME = {
    Verdict.APPROVE: "approved",
    Verdict.APPROVE_WITH_CAVEATS: "approved_with_caveats",
    Verdict.REQUEST_CHANGES: "changes_requested",
}


def record(
    *,
    url: str,
    head_sha: str,
    dry_run: bool,
    rejected: int,
    verdict: Verdict,
    comments: Sequence[ReviewComment],
) -> None:
    """Acrescenta uma linha JSON ao arquivo da execução. Qualquer falha vira só um aviso."""
    path = os.environ.get(CAPTURE_ENV)
    if not path:
        return
    line = {
        "pr": url,
        "head_sha": head_sha,
        "dry_run": dry_run,
        "rejected": rejected,
        "verdict": VERDICT_NAME[verdict],
        "comments": [
            {
                "path": c.path,
                "line": c.line,
                "end_line": c.end_line,
                "severity": c.severity.value,
                "category": c.category,
            }
            for c in comments
        ],
    }
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except Exception as e:  # noqa: BLE001 (o review já foi publicado: nada aqui pode derrubá-lo)
        # Sem o conteúdo dos comentários no log: só o tipo do erro.
        logger.warning("captura do benchmark falhou: %s", type(e).__name__)
