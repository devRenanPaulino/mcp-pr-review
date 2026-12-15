"""Agrupa blocos de texto em páginas de tamanho limitado."""

from collections.abc import Sequence


def paginate(blocks: Sequence[str], max_chars: int, separator: str = "\n\n") -> list[str]:
    """Junta os blocos, em ordem, em páginas de até `max_chars` caracteres.

    Um bloco nunca é cortado: se um bloco sozinho passar do limite, ele ocupa uma
    página só. Quem monta os blocos é responsável por não gerá-los gigantes.
    """
    pages: list[str] = []
    current: list[str] = []
    size = 0
    for block in blocks:
        added = len(block) + (len(separator) if current else 0)
        if current and size + added > max_chars:
            pages.append(separator.join(current))
            current, size, added = [], 0, len(block)
        current.append(block)
        size += added
    if current:
        pages.append(separator.join(current))
    return pages
