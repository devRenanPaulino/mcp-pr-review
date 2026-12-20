"""Conversa com a API REST do GitHub. É o único arquivo que conhece o JSON do GitHub."""

import base64
import binascii
import logging
import os
from collections.abc import Callable
from datetime import datetime, timezone
from urllib.parse import quote

import httpx

from pr_review_mcp.github_url import PullRequestRef
from pr_review_mcp.models import (
    CHECKS_PAGE_SIZE,
    Annotation,
    ChangedFile,
    Check,
    DirEntry,
    DirListing,
    FileContent,
    PrComment,
    PullRequest,
    SpecialEntry,
)

logger = logging.getLogger(__name__)

API_URL = "https://api.github.com"
PER_PAGE = 100  # máximo permitido pelo GitHub
MAX_PAGES = 30  # o GitHub entrega no máximo 3000 arquivos por PR
MAX_FILE_BYTES = 1_048_576  # acima de 1 MiB a API de conteúdo não devolve o texto


class GitHubError(Exception):
    """Falha esperada ao falar com o GitHub. A mensagem já diz ao usuário o que fazer."""


def _headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "pr-review-mcp",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _translate_http_error(response: httpx.Response, ref: PullRequestRef) -> GitHubError:
    """Transforma um status HTTP de erro numa mensagem que diz o que fazer."""
    status = response.status_code
    where = f"{ref.owner}/{ref.repo}#{ref.number}"

    if 300 <= status < 400:
        return GitHubError(
            f"O repositório {ref.owner}/{ref.repo} foi movido ou renomeado. Use o link novo da PR."
        )
    if status == 404:
        return GitHubError(
            f"Pull Request {where} não encontrada. Confira o link. Se o repositório "
            "for privado, configure a variável GITHUB_TOKEN com um token que tenha acesso a ele."
        )
    if status == 401:
        return GitHubError(
            "O GitHub recusou o token (401). Confira se GITHUB_TOKEN está correto e não expirou."
        )
    if status in (403, 429):
        if response.headers.get("x-ratelimit-remaining") == "0":
            reset = response.headers.get("x-ratelimit-reset")
            quando = ""
            if reset and reset.isdigit():
                hora = datetime.fromtimestamp(int(reset), tz=timezone.utc)
                quando = f" O limite reinicia às {hora:%H:%M} UTC."
            return GitHubError(
                "Limite de requisições do GitHub atingido."
                + quando
                + " Configurar GITHUB_TOKEN aumenta bastante esse limite."
            )
        return GitHubError(
            f"Sem permissão para ler {where} (403). O token precisa de leitura em "
            "'Pull requests' e 'Contents'."
        )
    return GitHubError(f"O GitHub respondeu com erro HTTP {status} ao ler {where}.")


async def _get(
    client: httpx.AsyncClient,
    path: str,
    ref: PullRequestRef,
    *,
    translate: Callable[[httpx.Response, PullRequestRef], GitHubError] = _translate_http_error,
    params: dict | None = None,
):
    try:
        response = await client.get(path, params=params)
    except httpx.TimeoutException as e:
        raise GitHubError("Tempo esgotado ao falar com o GitHub. Tente de novo.") from e
    except httpx.RequestError as e:
        raise GitHubError(
            f"Não consegui conectar ao GitHub ({type(e).__name__}). Verifique a internet."
        ) from e
    # O cliente não segue redirecionamento: um 301 (repositório movido) é erro, não resposta válida.
    if response.is_error or 300 <= response.status_code < 400:
        raise translate(response, ref)
    try:
        return response.json()
    except ValueError as e:
        raise GitHubError(
            "O GitHub devolveu uma resposta que não consegui interpretar. Tente de novo."
        ) from e


def _to_changed_file(raw: dict) -> ChangedFile:
    return ChangedFile(
        path=raw["filename"],
        status=raw["status"],
        additions=raw.get("additions", 0),
        deletions=raw.get("deletions", 0),
        patch=raw.get("patch"),
        previous_filename=raw.get("previous_filename"),
    )


async def fetch_pull_request(
    ref: PullRequestRef, *, transport: httpx.AsyncBaseTransport | None = None
) -> PullRequest:
    """Busca os dados da PR e a lista completa de arquivos alterados.

    `transport` existe para os testes: permite trocar a internet por respostas falsas.
    """
    base = f"/repos/{ref.owner}/{ref.repo}/pulls/{ref.number}"
    async with httpx.AsyncClient(
        base_url=API_URL, headers=_headers(), timeout=20, transport=transport
    ) as client:
        pr = await _get(client, base, ref)

        files: list[ChangedFile] = []
        for page in range(1, MAX_PAGES + 1):
            batch = await _get(
                client, f"{base}/files", ref, params={"per_page": PER_PAGE, "page": page}
            )
            files.extend(_to_changed_file(raw) for raw in batch)
            if len(batch) < PER_PAGE:
                break

    return PullRequest(
        repo=f"{ref.owner}/{ref.repo}",
        number=ref.number,
        url=pr.get("html_url", ""),
        title=pr["title"],
        description=pr.get("body") or "",
        author=(pr.get("user") or {}).get("login", ""),
        source_branch=pr["head"]["ref"],
        target_branch=pr["base"]["ref"],
        state="merged" if pr.get("merged") else pr["state"],
        is_draft=bool(pr.get("draft")),
        head_sha=pr["head"]["sha"],
        base_sha=pr["base"]["sha"],
        files=tuple(files),
    )


def _translate_write_error(response: httpx.Response, ref: PullRequestRef) -> GitHubError:
    status = response.status_code
    where = f"{ref.owner}/{ref.repo}#{ref.number}"
    try:
        detail = str(response.json().get("message", ""))
        errors = response.json().get("errors")
        if errors:
            detail += f" {errors}"
    except ValueError:
        detail = ""

    if status == 401:
        return GitHubError(
            "O GitHub recusou o token (401). Confira se GITHUB_TOKEN está correto e não expirou."
        )
    if status in (403, 404):
        return GitHubError(
            f"Sem permissão para publicar em {where} ({status}). O token precisa de escrita em "
            "'Pull requests' (token fine-grained) ou do escopo 'repo' (token clássico). "
            "Sem GITHUB_TOKEN não é possível publicar."
        )
    if status == 422:
        return GitHubError(
            f"O GitHub recusou o review (422): {detail.strip() or 'sem detalhes'}. "
            "Costuma ser uma linha que não está no diff."
        )
    return GitHubError(f"O GitHub respondeu com erro HTTP {status} ao publicar em {where}.")


async def submit_review(
    ref: PullRequestRef, payload: dict, *, transport: httpx.AsyncBaseTransport | None = None
) -> str:
    """Publica o review (resumo + comentários em linha) e devolve o link dele."""
    if not os.environ.get("GITHUB_TOKEN"):
        raise GitHubError(
            "Para publicar o review é preciso configurar a variável GITHUB_TOKEN "
            "com um token que tenha escrita em 'Pull requests'."
        )
    path = f"/repos/{ref.owner}/{ref.repo}/pulls/{ref.number}/reviews"
    async with httpx.AsyncClient(
        base_url=API_URL, headers=_headers(), timeout=30, transport=transport
    ) as client:
        try:
            response = await client.post(path, json=payload)
        except httpx.TimeoutException as e:
            raise GitHubError("Tempo esgotado ao publicar o review. Tente de novo.") from e
        except httpx.RequestError as e:
            raise GitHubError(
                f"Não consegui conectar ao GitHub ({type(e).__name__}). Verifique a internet."
            ) from e
    if response.is_error:
        raise _translate_write_error(response, ref)
    return response.json().get("html_url", "")


# ---------------------------------------------------------------- leitura de arquivos

def _translate_contents_error(
    path: str, sha: str, version: str
) -> Callable[[httpx.Response, PullRequestRef], GitHubError]:
    """Mensagens de erro da leitura de arquivo (o 404 aqui é de arquivo, não de PR)."""

    def translate(response: httpx.Response, ref: PullRequestRef) -> GitHubError:
        status = response.status_code
        repo = f"{ref.owner}/{ref.repo}"
        if status == 404:
            return GitHubError(
                f"Arquivo '{path}' não encontrado na versão {version} (commit {sha[:7]}) de {repo}. "
                "Confira o caminho. Se a PR recebeu commits novos, chame inspecionar_pr_url com "
                "refresh=true. Se o repositório for privado, configure GITHUB_TOKEN."
            )
        if status == 422:
            return GitHubError(
                f"O GitHub não encontrou o commit {sha[:7]}. A PR pode ter recebido push forçado: "
                "chame inspecionar_pr_url com refresh=true e tente de novo."
            )
        if status == 403 and "too_large" in response.text:
            return GitHubError(
                f"O arquivo '{path}' é grande demais para leitura (acima de "
                f"{MAX_FILE_BYTES // 1024} KB). Para ver só o que mudou, "
                f"use pr_diff com files=['{path}']."
            )
        if status >= 500:
            return GitHubError(
                f"O GitHub respondeu com erro HTTP {status} ao ler '{path}'. "
                "Tente de novo em instantes."
            )
        return _translate_http_error(response, ref)

    return translate


def _decode_b64(content: str) -> bytes:
    """O GitHub quebra o base64 em linhas; tirando as quebras, qualquer outro lixo é erro."""
    return base64.b64decode("".join(content.split()), validate=True)


def _unexpected(path: str) -> GitHubError:
    return GitHubError(
        f"O GitHub devolveu uma resposta que não consegui interpretar ao ler '{path}'. "
        "Tente de novo."
    )


async def fetch_contents(
    ref: PullRequestRef,
    path: str,
    sha: str,
    *,
    version: str = "pr",
    transport: httpx.AsyncBaseTransport | None = None,
) -> FileContent | DirListing | SpecialEntry:
    """Lê um arquivo ou pasta do repositório no commit `sha` (sempre por SHA, nunca por branch)."""
    url = f"/repos/{ref.owner}/{ref.repo}/contents/{quote(path, safe='/')}"
    async with httpx.AsyncClient(
        base_url=API_URL, headers=_headers(), timeout=20, transport=transport
    ) as client:
        data = await _get(
            client,
            url,
            ref,
            translate=_translate_contents_error(path, sha, version),
            params={"ref": sha},
        )

    try:
        if isinstance(data, list):
            return DirListing(
                path,
                tuple(DirEntry(i["name"], i["type"], int(i.get("size", 0))) for i in data),
            )
        kind = data["type"]
        if kind == "symlink":
            return SpecialEntry(path, "symlink", data.get("target"))
        if kind == "submodule":
            return SpecialEntry(path, "submodule")
        if kind != "file":
            raise _unexpected(path)
        size = int(data["size"])
        if size > MAX_FILE_BYTES:  # decide antes de decodificar: nunca baixa nem guarda
            raise GitHubError(
                f"O arquivo '{path}' tem {size // 1024} KB, acima do limite de "
                f"{MAX_FILE_BYTES // 1024} KB para leitura. Para ver só o que mudou, "
                f"use pr_diff com files=['{path}']."
            )
        if data.get("encoding") != "base64":
            raise _unexpected(path)
        return FileContent(path, size, _decode_b64(data["content"]))
    except (KeyError, TypeError, ValueError, binascii.Error) as e:
        raise _unexpected(path) from e


async def fetch_merge_base(
    ref: PullRequestRef,
    base_sha: str,
    head_sha: str,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> str | None:
    """O commit de onde o diff da PR parte (ancestral comum), que pode ser diferente de base.sha.

    Se a branch base andou depois de a PR abrir, `base.sha` já inclui mudanças que não
    fazem parte do diff. Em qualquer falha devolve None: quem chama decide o palpite
    e não deve guardar esse palpite como se fosse o valor certo.
    """
    try:
        async with httpx.AsyncClient(
            base_url=API_URL, headers=_headers(), timeout=20, transport=transport
        ) as client:
            data = await _get(
                client,
                f"/repos/{ref.owner}/{ref.repo}/compare/{base_sha}...{head_sha}",
                ref,
                params={"per_page": 1},
            )
        return data["merge_base_commit"]["sha"]
    except (GitHubError, KeyError, TypeError):
        logger.warning("merge base indisponível para %s/%s, usando base.sha", ref.owner, ref.repo)
        return None


# ---------------------------------------------------------------- checks e conversas

_FAILED = {"failure", "timed_out", "cancelled", "action_required", "startup_failure", "stale"}
_PASSED = {"success", "neutral"}


def _check_state(status: str | None, conclusion: str | None) -> str:
    if status != "completed":
        return "running"
    if conclusion in _FAILED:
        return "failed"
    if conclusion in _PASSED:
        return "passed"
    return "skipped"


MAX_CHECKS_WITH_DETAILS = 5
MAX_ANNOTATIONS = 10


async def _fetch_annotations(
    client: httpx.AsyncClient, ref: PullRequestRef, run_id: int
) -> tuple[Annotation, ...]:
    data = await _get(
        client,
        f"/repos/{ref.owner}/{ref.repo}/check-runs/{run_id}/annotations",
        ref,
        params={"per_page": MAX_ANNOTATIONS},
    )
    return tuple(
        Annotation(
            path=a.get("path") or "?",
            line=a.get("start_line"),
            title=a.get("title") or "",
            message=a.get("message") or "",
        )
        for a in data[:MAX_ANNOTATIONS]
    )


async def fetch_checks(
    ref: PullRequestRef, sha: str, *, transport: httpx.AsyncBaseTransport | None = None
) -> list[Check]:
    """Resultado do CI do commit: check runs (GitHub Actions e apps) e status antigos.

    Dos checks que falharam (os 5 primeiros) busca também as anotações, que dizem qual
    arquivo, linha e teste falhou. Se buscar as anotações falhar, o check vem sem detalhe."""
    base = f"/repos/{ref.owner}/{ref.repo}/commits/{sha}"
    checks: list[Check] = []
    async with httpx.AsyncClient(
        base_url=API_URL, headers=_headers(), timeout=20, transport=transport
    ) as client:
        runs = await _get(client, f"{base}/check-runs", ref, params={"per_page": CHECKS_PAGE_SIZE})
        statuses = await _get(client, f"{base}/status", ref, params={"per_page": CHECKS_PAGE_SIZE})
        try:
            detailed = 0
            for run in runs.get("check_runs", []):
                output = run.get("output") or {}
                state = _check_state(run.get("status"), run.get("conclusion"))
                annotations: tuple[Annotation, ...] = ()
                detail_failed = False
                if state == "failed" and detailed < MAX_CHECKS_WITH_DETAILS and run.get("id"):
                    detailed += 1
                    try:
                        annotations = await _fetch_annotations(client, ref, run["id"])
                    except (GitHubError, TypeError, AttributeError) as e:
                        detail_failed = True
                        logger.warning(
                            "anotações indisponíveis para o check %s: %s", run["name"], e
                        )
                checks.append(
                    Check(
                        name=run["name"],
                        state=state,
                        title=output.get("title") or "",
                        summary=output.get("summary") or "",
                        url=run.get("html_url") or "",
                        annotations=annotations,
                        annotations_failed=detail_failed,
                    )
                )
            for item in statuses.get("statuses", []):
                state = {"success": "passed", "failure": "failed", "error": "failed"}.get(
                    item.get("state"), "running"
                )
                checks.append(
                    Check(
                        name=item["context"],
                        state=state,
                        title=item.get("description") or "",
                        url=item.get("target_url") or "",
                        source="status",
                    )
                )
        except (KeyError, TypeError, AttributeError) as e:
            raise GitHubError(
                "O GitHub devolveu uma resposta que não consegui interpretar ao ler os checks. "
                "Tente de novo."
            ) from e
    return checks


async def fetch_comments(
    ref: PullRequestRef, *, transport: httpx.AsyncBaseTransport | None = None
) -> list[PrComment]:
    """Comentários em linha, reviews e conversa geral da PR (até 100 de cada tipo)."""
    base = f"/repos/{ref.owner}/{ref.repo}"
    params = {"per_page": 100}
    async with httpx.AsyncClient(
        base_url=API_URL, headers=_headers(), timeout=20, transport=transport
    ) as client:
        inline = await _get(client, f"{base}/pulls/{ref.number}/comments", ref, params=params)
        reviews = await _get(client, f"{base}/pulls/{ref.number}/reviews", ref, params=params)
        general = await _get(client, f"{base}/issues/{ref.number}/comments", ref, params=params)

    def author(raw: dict) -> str:
        return (raw.get("user") or {}).get("login", "?")

    try:
        comments = [
            PrComment(
                kind="inline",
                author=author(c),
                body=c.get("body") or "",
                path=c.get("path"),
                line=c.get("line") or c.get("original_line"),
                outdated=c.get("line") is None,
                is_reply=c.get("in_reply_to_id") is not None,
            )
            for c in inline
        ]
        comments += [
            PrComment(kind="review", author=author(r), body=r.get("body") or "", state=r.get("state"))
            for r in reviews
        ]
        comments += [
            PrComment(kind="general", author=author(c), body=c.get("body") or "") for c in general
        ]
    except (TypeError, AttributeError) as e:
        raise GitHubError(
            "O GitHub devolveu uma resposta que não consegui interpretar ao ler as conversas. "
            "Tente de novo."
        ) from e
    return comments
