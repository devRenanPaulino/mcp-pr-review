"""Desenha o diff de um arquivo como texto numerado, pronto para a LLM ler.

Formato de cada linha:
    "    20 | + código novo"     adicionada: número no arquivo NOVO (side RIGHT)
    "    21 |   código igual"    contexto:   número no arquivo NOVO (side RIGHT)
    "L   20 | - código velho"    removida:   número no arquivo ANTIGO (side LEFT)
"""

from pr_review_mcp.diff import DiffLine, parse_hunks
from pr_review_mcp.models import ChangedFile

CONTINUATION = "@@ … continuação do trecho anterior @@"
NO_DIFF = "(sem diff de texto: binário, renomeado sem alterações ou grande demais para o GitHub)"


def render_line(line: DiffLine) -> str:
    if line.kind == "add":
        return f"{line.new_line:>6} | + {line.text}"
    if line.kind == "del":
        return f"L{line.old_line:>5} | - {line.text}"
    return f"{line.new_line:>6} |   {line.text}"


def render_hunks(patch: str) -> list[list[str]]:
    """Cada trecho vira uma lista de linhas: o cabeçalho `@@` e depois as linhas numeradas."""
    return [[hunk.header, *map(render_line, hunk.lines)] for hunk in parse_hunks(patch)]


def annotate_patch(patch: str) -> str:
    return "\n".join(line for hunk in render_hunks(patch) for line in hunk)


def _chunk(hunks: list[list[str]], budget: int) -> list[str]:
    """Divide os trechos em pedaços de até `budget` caracteres.

    Prefere cortar entre trechos. Só corta no meio de um trecho se ele sozinho
    passar do limite, e nesse caso o pedaço seguinte começa com um aviso.
    """
    chunks: list[str] = []
    current: list[str] = []
    size = 0

    def flush() -> None:
        nonlocal current, size
        if current:
            chunks.append("\n".join(current))
        current, size = [], 0

    for hunk in hunks:
        hunk_size = sum(len(line) + 1 for line in hunk)
        if current and size + hunk_size > budget:
            flush()
        for position, line in enumerate(hunk):
            if current and size + len(line) + 1 > budget:
                flush()
                if position > 0:  # cortou no meio de um trecho
                    current, size = [CONTINUATION], len(CONTINUATION) + 1
            current.append(line)
            size += len(line) + 1
    flush()
    return chunks


def _fenced(body: str) -> str:
    """Envolve o texto numa cerca de código que não conflite com crases do próprio código."""
    fence = "```"
    while fence in body:
        fence += "`"
    return f"{fence}diff\n{body}\n{fence}"


def file_title(file: ChangedFile, part: str | None = None) -> str:
    suffix = f" · {part}" if part else ""
    return f"### {file.path} ({file.status}, +{file.additions} −{file.deletions}){suffix}"


def format_file_blocks(file: ChangedFile, budget: int) -> list[str]:
    """Os blocos de texto de um arquivo: um só, ou vários se o diff for grande."""
    chunks = _chunk(render_hunks(file.patch), budget) if file.patch else []
    if not chunks:
        return [f"{file_title(file)}\n{NO_DIFF}"]
    if len(chunks) == 1:
        return [f"{file_title(file)}\n{_fenced(chunks[0])}"]
    return [
        f"{file_title(file, f'parte {number}/{len(chunks)}')}\n{_fenced(chunk)}"
        for number, chunk in enumerate(chunks, start=1)
    ]
