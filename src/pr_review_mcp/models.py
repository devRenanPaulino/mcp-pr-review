"""Tipos do domínio: o que o MCP entende por Pull Request, independente do provedor."""

from dataclasses import dataclass

CHECKS_PAGE_SIZE = 100  # quantos checks o cliente lê de cada tipo; ao chegar nisso a lista pode estar cortada


@dataclass(frozen=True)
class ChangedFile:
    path: str
    status: str  # added, modified, removed, renamed...
    additions: int
    deletions: int
    patch: str | None = None  # diff do arquivo; o GitHub omite em binários e diffs enormes
    previous_filename: str | None = None  # nome antigo, quando o arquivo foi renomeado


@dataclass(frozen=True)
class PullRequest:
    repo: str  # "dono/repositório"
    number: int
    url: str
    title: str
    description: str
    author: str
    source_branch: str
    target_branch: str
    state: str  # open, closed ou merged
    is_draft: bool
    head_sha: str
    base_sha: str
    files: tuple[ChangedFile, ...]


@dataclass(frozen=True)
class FileContent:
    """Um arquivo lido do repositório, em bytes (quem lê decide se é texto)."""

    path: str
    size: int
    data: bytes


@dataclass(frozen=True)
class DirEntry:
    name: str
    type: str  # file, dir, symlink, submodule
    size: int


@dataclass(frozen=True)
class DirListing:
    path: str
    entries: tuple[DirEntry, ...]


@dataclass(frozen=True)
class SpecialEntry:
    """Link simbólico ou submódulo: não são seguidos."""

    path: str
    kind: str  # symlink ou submodule
    target: str | None = None


@dataclass(frozen=True)
class Annotation:
    """Uma linha apontada por um check (ex.: o teste que falhou)."""

    path: str
    line: int | None
    title: str = ""
    message: str = ""


@dataclass(frozen=True)
class Check:
    name: str
    state: str  # passed, failed, running ou skipped
    title: str = ""
    summary: str = ""
    url: str = ""
    source: str = "run"  # run (check-run) ou status (status antigo de commit)
    annotations: tuple[Annotation, ...] = ()
    annotations_failed: bool = False  # buscar o detalhe falhou: o check aparece sem ele


@dataclass(frozen=True)
class PrComment:
    kind: str  # inline (em linha de código), review (resumo de um review) ou general (conversa da PR)
    author: str
    body: str
    path: str | None = None
    line: int | None = None
    outdated: bool = False  # a linha comentada mudou em commit posterior
    is_reply: bool = False
    state: str | None = None  # só em review: APPROVED, CHANGES_REQUESTED, COMMENTED...
