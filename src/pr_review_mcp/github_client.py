"""Conversa com a API REST do GitHub. É o único arquivo que conhece o JSON do GitHub."""

import os
from datetime import datetime, timezone

import httpx

from pr_review_mcp.github_url import PullRequestRef
from pr_review_mcp.models import ChangedFile, PullRequest

API_URL = "https://api.github.com"
PER_PAGE = 100  # máximo permitido pelo GitHub
MAX_PAGES = 30  # o GitHub entrega no máximo 3000 arquivos por PR


class GitHubError(Exception):
    """Falha esperada ao falar com o GitHub. A mensagem já diz ao usuário o que fazer."""


class OwnPullRequestError(GitHubError):
    """O GitHub não deixa aprovar nem pedir mudanças na própria PR."""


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


async def _get(client: httpx.AsyncClient, path: str, ref: PullRequestRef, **params):
    try:
        response = await client.get(path, params=params or None)
    except httpx.TimeoutException as e:
        raise GitHubError("Tempo esgotado ao falar com o GitHub. Tente de novo.") from e
    except httpx.RequestError as e:
        raise GitHubError(
            f"Não consegui conectar ao GitHub ({type(e).__name__}). Verifique a internet."
        ) from e
    if response.is_error:
        raise _translate_http_error(response, ref)
    return response.json()


def _to_changed_file(raw: dict) -> ChangedFile:
    return ChangedFile(
        path=raw["filename"],
        status=raw["status"],
        additions=raw.get("additions", 0),
        deletions=raw.get("deletions", 0),
        patch=raw.get("patch"),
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
            batch = await _get(client, f"{base}/files", ref, per_page=PER_PAGE, page=page)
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
        if "own pull request" in detail.lower():
            return OwnPullRequestError(detail)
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
