"""Cache em memória com validade, para não buscar a mesma PR no GitHub a cada página."""

import time
from collections.abc import Callable, Hashable


class TTLCache[V]:
    def __init__(
        self,
        ttl_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        max_items: int | None = None,
    ) -> None:
        self._ttl = ttl_seconds
        self._max_items = max_items  # sem teto quando None
        self._clock = clock  # injetável para testar sem esperar o tempo passar
        self._items: dict[Hashable, tuple[float, V]] = {}

    def get(self, key: Hashable) -> V | None:
        entry = self._items.get(key)
        if entry is None:
            return None
        stored_at, value = entry
        if self._clock() - stored_at > self._ttl:
            del self._items[key]
            return None
        return value

    def set(self, key: Hashable, value: V) -> None:
        self._items.pop(key, None)  # regravar uma chave a coloca como a mais nova
        self._items[key] = (self._clock(), value)
        if self._max_items is not None and len(self._items) > self._max_items:
            self._evict()

    def _evict(self) -> None:
        """Passou do teto: primeiro some quem já venceu, depois quem está há mais tempo."""
        now = self._clock()
        for key in [k for k, (at, _) in self._items.items() if now - at > self._ttl]:
            del self._items[key]
        while len(self._items) > self._max_items:  # type: ignore[operator]
            del self._items[next(iter(self._items))]  # o dict guarda a ordem de inserção
