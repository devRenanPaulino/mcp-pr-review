from pr_review_mcp.cache import TTLCache


class Relogio:
    def __init__(self):
        self.agora = 0.0

    def __call__(self) -> float:
        return self.agora


def test_devolve_o_valor_guardado():
    cache = TTLCache(ttl_seconds=10, clock=Relogio())
    cache.set("a", 1)
    assert cache.get("a") == 1


def test_chave_desconhecida_devolve_none():
    assert TTLCache(ttl_seconds=10, clock=Relogio()).get("x") is None


def test_expira_depois_do_tempo():
    relogio = Relogio()
    cache = TTLCache(ttl_seconds=10, clock=relogio)
    cache.set("a", 1)
    relogio.agora = 10
    assert cache.get("a") == 1  # no limite ainda vale
    relogio.agora = 10.1
    assert cache.get("a") is None


def test_set_de_novo_renova_o_valor_e_o_prazo():
    relogio = Relogio()
    cache = TTLCache(ttl_seconds=10, clock=relogio)
    cache.set("a", 1)
    relogio.agora = 9
    cache.set("a", 2)
    relogio.agora = 15
    assert cache.get("a") == 2


def test_max_items_descarta_o_mais_antigo():
    from pr_review_mcp.cache import TTLCache

    agora = [0.0]
    c = TTLCache(ttl_seconds=100, clock=lambda: agora[0], max_items=2)
    c.set("a", 1)
    agora[0] = 1
    c.set("b", 2)
    agora[0] = 2
    c.set("c", 3)
    assert c.get("a") is None and c.get("b") == 2 and c.get("c") == 3


def test_max_items_prefere_descartar_expirados():
    from pr_review_mcp.cache import TTLCache

    agora = [0.0]
    c = TTLCache(ttl_seconds=10, clock=lambda: agora[0], max_items=2)
    c.set("velho", 1)
    agora[0] = 5
    c.set("novo", 2)
    agora[0] = 12
    c.set("outro", 3)
    assert c.get("novo") == 2 and c.get("outro") == 3
