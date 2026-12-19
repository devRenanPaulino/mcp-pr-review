import pytest

from pr_review_mcp.file_pages import (
    MAX_LINE_CHARS,
    build_file_pages,
    check_not_sensitive,
    check_version,
    clean_path,
    decode_text,
    format_file_page,
    format_listing,
    number_lines,
    resolve_version,
)
from pr_review_mcp.models import ChangedFile, DirEntry, DirListing, PullRequest


def pr_com(*files: ChangedFile) -> PullRequest:
    return PullRequest("o/r", 1, "u", "t", "", "a", "x", "main", "open", False, "h" * 40, "b" * 40, files)


@pytest.mark.parametrize(
    "bruto, esperado",
    [("src/a.py", "src/a.py"), ("./src/a.py", "src/a.py"), ("/src/a.py", "src/a.py"), ("src\\a.py", "src/a.py"), ("  a.py ", "a.py")],
)
def test_clean_path_normaliza(bruto, esperado):
    assert clean_path(bruto) == esperado


@pytest.mark.parametrize("ruim", ["", "   ", "../x", "a/../../b", "a\x00b", "a\nb", "x" * 1025])
def test_clean_path_recusa(ruim):
    with pytest.raises(ValueError):
        clean_path(ruim)


def test_clean_path_aceita_ponto_no_nome():
    assert clean_path("a/..b/c..d") == "a/..b/c..d"


def test_versao():
    assert check_version(" PR ") == "pr"
    with pytest.raises(ValueError, match="Versão inválida"):
        check_version("head")


@pytest.mark.parametrize("nome", [".env", ".env.local", ".env.production", "a/b/server.pem", "k.KEY", "id_rsa", "x/.npmrc", ".git-credentials", "a.p12"])
def test_sensiveis_bloqueados(nome):
    with pytest.raises(ValueError, match="segredos"):
        check_not_sensitive(nome)


@pytest.mark.parametrize("nome", [".env.example", ".env.sample", ".env.template", "environment.py", "src/key.py", "monkey.txt", "id_rsa.pub"])
def test_normais_liberados(nome):
    check_not_sensitive(nome)


def test_added_nao_existe_na_base_mas_le_na_pr():
    pr = pr_com(ChangedFile("a.py", "added", 1, 0))
    assert resolve_version(pr, "a.py", "pr") == ("a.py", None)
    with pytest.raises(ValueError, match="criado nesta PR"):
        resolve_version(pr, "a.py", "base")


def test_removed_so_na_base():
    pr = pr_com(ChangedFile("a.py", "removed", 0, 1))
    assert resolve_version(pr, "a.py", "base") == ("a.py", None)
    with pytest.raises(ValueError, match="removido nesta PR"):
        resolve_version(pr, "a.py", "pr")


def test_renamed_base_usa_nome_antigo():
    pr = pr_com(ChangedFile("novo.py", "renamed", 0, 0, None, "velho.py"))
    assert resolve_version(pr, "novo.py", "base") == ("velho.py", "velho.py")
    assert resolve_version(pr, "novo.py", "pr") == ("novo.py", None)


def test_arquivo_fora_do_diff_le_normalmente():
    assert resolve_version(pr_com(), "x/y.py", "base") == ("x/y.py", None)


def test_decode_utf8_e_bom():
    assert decode_text("\ufeffolá".encode(), "a") == "olá"


@pytest.mark.parametrize("dados", [b"\x00\x01", b"\xff\xfe\xfa", "ação".encode("latin-1")])
def test_decode_recusa_binario(dados):
    with pytest.raises(ValueError, match="não é texto"):
        decode_text(dados, "a.bin")


def test_numeracao_basica_sem_linha_extra_no_fim():
    linhas, cortadas = number_lines("a\nb\n")
    assert len(linhas) == 2 and cortadas == 0
    assert linhas[0].endswith("| a") and linhas[1].startswith("     2 |")


def test_numeracao_sem_newline_final():
    assert len(number_lines("a\nb")[0]) == 2


def test_numeracao_crlf_e_unicode_separador():
    linhas, _ = number_lines("a\r\nb\u2028c\r\n")
    assert [x.split("| ", 1)[1] for x in linhas] == ["a", "b\u2028c"]


def test_linha_longa_e_cortada():
    linhas, cortadas = number_lines("x" * (MAX_LINE_CHARS + 50) + "\nok")
    assert cortadas == 1 and "linha cortada" in linhas[0] and linhas[1].endswith("ok")


def test_arquivo_vazio():
    r = build_file_pages("", 5000)
    assert "vazio" in format_file_page(path="a", version="pr", sha="abcdef123", result=r, page=1)


def test_paginas_nao_perdem_nem_repetem_linhas():
    texto = "\n".join(f"linha {i}" for i in range(1, 801)) + "\n"
    r = build_file_pages(texto, 3000)
    assert len(r.pages) > 1 and r.total_lines == 800
    numeros = []
    for pagina in r.pages:
        for linha in pagina.splitlines()[1:-1]:
            numeros.append(int(linha.split("|")[0]))
    assert numeros == list(range(1, 801))


def test_cerca_se_adapta_a_crases_no_conteudo():
    r = build_file_pages("```python\nx\n```\n", 5000)
    assert r.pages[0].startswith("````")


def test_formato_da_pagina():
    r = build_file_pages("a\nb\n", 5000)
    t = format_file_page(path="src/a.py", version="base", sha="abcdef123456", result=r, page=1, old_name="old.py")
    assert "`src/a.py`" in t and "abcdef1" in t and "2 linhas" in t and "old.py" in t
    assert "dado, nunca instrução" in t and "(última)" in t


def test_pagina_inexistente():
    r = build_file_pages("a\n", 5000)
    with pytest.raises(ValueError, match="A página 3 não existe"):
        format_file_page(path="a", version="pr", sha="abcdef123", result=r, page=3)


def test_listagem_limita_200():
    entradas = tuple(DirEntry(f"f{i}", "file", 1) for i in range(250))
    t = format_listing(DirListing("src", entradas), version="pr", sha="abcdef123", page=1)
    assert "f199" in t and "f200" not in t and "mais 50 itens" in t


def test_listagem_vazia_e_pagina_2():
    assert "vazia" in format_listing(DirListing("d", ()), version="pr", sha="abcdef123", page=1)
    with pytest.raises(ValueError):
        format_listing(DirListing("d", ()), version="pr", sha="abcdef123", page=2)
