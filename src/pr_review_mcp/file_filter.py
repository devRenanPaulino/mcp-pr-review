"""Decide quais arquivos da PR não valem a leitura da LLM: lockfiles, gerados e binários."""

from pathlib import PurePosixPath

LOCKFILES = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "bun.lockb",
        "uv.lock",
        "poetry.lock",
        "pipfile.lock",
        "cargo.lock",
        "composer.lock",
        "gemfile.lock",
        "go.sum",
        "pubspec.lock",
        "mix.lock",
        "gradle.lockfile",
        "packages.lock.json",
    }
)

# Pastas de dependências ou de saída de build. Só vale para nomes de pasta inteiros:
# "dist/app.js" é ignorado, mas "src/distribution/app.js" não.
GENERATED_DIRS = frozenset({"node_modules", "dist", ".next", "coverage", "__pycache__", "vendor"})

GENERATED_SUFFIXES = (
    ".min.js",
    ".min.css",
    ".map",
    ".snap",  # snapshots do Jest
    ".g.dart",  # código gerado do Dart/Flutter
    ".freezed.dart",
    ".designer.cs",
    "_pb2.py",
    ".pb.go",
)

BINARY_EXTENSIONS = frozenset(
    {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
        ".pdf", ".zip", ".gz", ".tar", ".7z", ".jar", ".war",
        ".woff", ".woff2", ".ttf", ".otf", ".eot",
        ".mp3", ".mp4", ".mov", ".wav",
        ".exe", ".dll", ".so", ".dylib", ".class", ".pyc", ".bin", ".keystore",
    }
)  # fmt: skip


def skip_reason(path: str) -> str | None:
    """Devolve o motivo de ignorar o arquivo, ou None se ele deve ser lido."""
    p = PurePosixPath(path.lower())
    if p.name in LOCKFILES:
        return "lockfile"
    if p.suffix in BINARY_EXTENSIONS:
        return "binário ou mídia"
    if p.name.endswith(GENERATED_SUFFIXES):
        return "gerado ou minificado"
    if GENERATED_DIRS.intersection(p.parts[:-1]):
        return "dependências ou saída de build"
    return None
