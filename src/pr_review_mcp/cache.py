"""Cache em memória com validade, para não buscar a mesma PR no GitHub a cada página."""

import time
from collections.abc import Callable, Hashable

class TTLCache[V]:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl = ttl_seconds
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
        self._items[key] = (self._clock(), value)
