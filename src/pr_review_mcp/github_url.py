from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class PullRequestRef:
    owner: str
    repo: str
    number: int


def parse_pr_url(url: str) -> PullRequestRef:
    """Extrai owner, repo e número de uma URL de Pull Request do GitHub."""
    cleaned_url = url.strip()
    if not cleaned_url:
        raise ValueError("A URL fornecida está vazia.")

    parsed = urlparse(cleaned_url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            f"Esquema de URL inválido: '{parsed.scheme}'. Esperado 'http' ou 'https'."
        )

    if parsed.netloc.lower() != "github.com":
        raise ValueError(
            f"Domínio inválido: '{parsed.netloc}'. A URL deve pertencer ao github.com."
        )

    # Exemplo de path esperado: /owner/repo/pull/123 ou /owner/repo/pull/123/files
    parts = [part for part in parsed.path.split("/") if part]

    if len(parts) < 4 or parts[2] != "pull":
        raise ValueError(
            f"Formato de URL de Pull Request inválido: '{url}'. "
            "Esperado: https://github.com/<owner>/<repo>/pull/<number>"
        )

    owner, repo, _, raw_number = parts[:4]

    if not (raw_number.isascii() and raw_number.isdigit()):
        raise ValueError(
            f"Número de Pull Request inválido: '{raw_number}'. Deve ser um número inteiro."
        )

    return PullRequestRef(owner=owner, repo=repo, number=int(raw_number))
