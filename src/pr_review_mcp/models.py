"""Tipos do domínio: o que o MCP entende por Pull Request, independente do provedor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChangedFile:
    path: str
    status: str  # added, modified, removed, renamed...
    additions: int
    deletions: int
    patch: str | None = None  # diff do arquivo; o GitHub omite em binários e diffs enormes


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
