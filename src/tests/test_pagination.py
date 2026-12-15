from pr_review_mcp.pagination import paginate


def test_sem_blocos_nao_ha_paginas():
    assert paginate([], 100) == []


def test_tudo_cabe_numa_pagina():
    assert paginate(["aaa", "bbb"], 100) == ["aaa\n\nbbb"]


def test_abre_nova_pagina_quando_estoura_o_limite_e_mantem_a_ordem():
    paginas = paginate(["a" * 40, "b" * 40, "c" * 40], 100)
    assert paginas == ["a" * 40 + "\n\n" + "b" * 40, "c" * 40]


def test_o_separador_conta_no_tamanho():
    # 40 + 2 + 40 = 82 cabe em 82, mas 83 já não deixa o terceiro bloco de 1 entrar
    assert len(paginate(["a" * 40, "b" * 40], 82)) == 1
    assert len(paginate(["a" * 40, "b" * 40], 81)) == 2


def test_bloco_maior_que_o_limite_ocupa_uma_pagina_so_sem_ser_cortado():
    paginas = paginate(["pequeno", "x" * 500, "fim"], 100)
    assert paginas == ["pequeno", "x" * 500, "fim"]


def test_nenhum_conteudo_se_perde():
    blocos = [f"bloco {n}" for n in range(50)]
    paginas = paginate(blocos, 60)
    assert "\n\n".join(paginas).split("\n\n") == blocos
