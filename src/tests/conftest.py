"""Calcula a nota da prova: soma os pontos dos testes marcados com @pytest.mark.pontos(n)."""

from collections import Counter

import pytest

PONTOS: dict[str, float] = {}


def pytest_configure(config):
    config.addinivalue_line("markers", "pontos(n): quantos pontos o teste vale na prova")


def pytest_collection_modifyitems(items):
    marcados = [i for i in items if i.get_closest_marker("pontos")]
    por_funcao = Counter((i.module.__name__, i.originalname) for i in marcados)
    for item in marcados:
        valor = item.get_closest_marker("pontos").args[0]
        PONTOS[item.nodeid] = valor / por_funcao[(item.module.__name__, item.originalname)]


def pytest_terminal_summary(terminalreporter):
    if not PONTOS:
        return
    passaram = {r.nodeid for r in terminalreporter.stats.get("passed", []) if r.when == "call"}
    nota = sum(pontos for nodeid, pontos in PONTOS.items() if nodeid in passaram)
    terminalreporter.section("Nota da prova")
    terminalreporter.write_line(f"{nota:.1f} de {sum(PONTOS.values()):.1f} pontos")
