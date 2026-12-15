from pr_review_mcp.diff import DiffLine, Hunk, parse_hunks

# Trecho real da PR #8 do nexa-springboot: uma linha trocada, com contexto em volta.
PATCH_PR_8 = """@@ -17,7 +17,7 @@ import org.springframework.web.method.annotation.MethodArgumentTypeMismatchExcep
 import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
 import org.springframework.web.server.ResponseStatusException;
 
-import javax.naming.AuthenticationException;
+import org.springframework.security.core.AuthenticationException;
 import java.time.LocalDateTime;
 import java.util.List;
 import java.util.stream.Collectors;
"""


def test_numera_linhas_removidas_adicionadas_e_de_contexto():
    (hunk,) = parse_hunks(PATCH_PR_8)
    assert hunk.header.startswith("@@ -17,7 +17,7 @@")
    assert len(hunk.lines) == 8
    assert hunk.lines[0] == DiffLine(
        "ctx", 17, 17, "import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;"
    )
    assert hunk.lines[2] == DiffLine("ctx", 19, 19, "")
    # a mesma "linha 20" existe nas duas versões: a antiga some e a nova aparece
    assert hunk.lines[3] == DiffLine("del", 20, None, "import javax.naming.AuthenticationException;")
    assert hunk.lines[4] == DiffLine(
        "add", None, 20, "import org.springframework.security.core.AuthenticationException;"
    )
    assert hunk.lines[5] == DiffLine("ctx", 21, 21, "import java.time.LocalDateTime;")


def test_contadores_se_separam_quando_ha_mais_adicoes_que_remocoes():
    patch = "@@ -1,2 +1,4 @@\n a\n+b\n+c\n d\n"
    (hunk,) = parse_hunks(patch)
    assert [(l.kind, l.old_line, l.new_line) for l in hunk.lines] == [
        ("ctx", 1, 1),
        ("add", None, 2),
        ("add", None, 3),
        ("ctx", 2, 4),
    ]


def test_cada_trecho_reinicia_os_contadores():
    patch = "@@ -1,2 +1,2 @@\n a\n-b\n+B\n@@ -50,2 +50,2 @@\n x\n-y\n+Y\n"
    primeiro, segundo = parse_hunks(patch)
    assert primeiro.lines[1] == DiffLine("del", 2, None, "b")
    assert segundo.lines[0] == DiffLine("ctx", 50, 50, "x")
    assert segundo.lines[2] == DiffLine("add", None, 51, "Y")


def test_arquivo_novo_so_tem_linhas_adicionadas():
    (hunk,) = parse_hunks("@@ -0,0 +1,3 @@\n+um\n+dois\n+tres\n")
    assert [(l.kind, l.old_line, l.new_line) for l in hunk.lines] == [
        ("add", None, 1),
        ("add", None, 2),
        ("add", None, 3),
    ]


def test_arquivo_removido_so_tem_linhas_removidas():
    (hunk,) = parse_hunks("@@ -1,2 +0,0 @@\n-um\n-dois\n")
    assert [(l.kind, l.old_line, l.new_line) for l in hunk.lines] == [
        ("del", 1, None),
        ("del", 2, None),
    ]


def test_cabecalho_sem_contagem_quando_o_trecho_tem_uma_linha():
    (hunk,) = parse_hunks("@@ -5 +5 @@\n-velho\n+novo\n")
    assert hunk.lines == (DiffLine("del", 5, None, "velho"), DiffLine("add", None, 5, "novo"))


def test_cabecalho_com_texto_depois_e_preservado_inteiro():
    (hunk,) = parse_hunks("@@ -10,3 +10,4 @@ def calcular(x):\n a\n+b\n c\n d\n")
    assert hunk.header == "@@ -10,3 +10,4 @@ def calcular(x):"
    assert hunk.lines[0].new_line == 10


def test_aviso_de_fim_de_arquivo_e_ignorado_e_nao_desloca_a_contagem():
    patch = "@@ -1,2 +1,2 @@\n a\n-b\n\\ No newline at end of file\n+B\n\\ No newline at end of file\n"
    (hunk,) = parse_hunks(patch)
    assert hunk.lines == (
        DiffLine("ctx", 1, 1, "a"),
        DiffLine("del", 2, None, "b"),
        DiffLine("add", None, 2, "B"),
    )


def test_indentacao_do_codigo_e_preservada_no_texto():
    (hunk,) = parse_hunks("@@ -1 +1 @@\n-    x = 1\n+        x = 2\n")
    assert hunk.lines[0].text == "    x = 1"
    assert hunk.lines[1].text == "        x = 2"


def test_linha_removida_que_comeca_com_dois_hifens_nao_e_cabecalho():
    # um comentário SQL "-- nota" removido aparece no patch como "--- nota"
    (hunk,) = parse_hunks("@@ -1,2 +1,1 @@\n--- nota\n a\n")
    assert hunk.lines[0] == DiffLine("del", 1, None, "-- nota")
    assert hunk.lines[1] == DiffLine("ctx", 2, 1, "a")


def test_linha_de_contexto_vazia_sem_o_espaco_inicial_ainda_conta():
    (hunk,) = parse_hunks("@@ -1,3 +1,3 @@\n a\n\n-b\n+B\n")
    assert hunk.lines[1] == DiffLine("ctx", 2, 2, "")
    assert hunk.lines[2] == DiffLine("del", 3, None, "b")


def test_separadores_de_linha_unicode_dentro_do_codigo_nao_quebram_a_linha():
    (hunk,) = parse_hunks("@@ -1 +1 @@\n-a b\x0cc\n+x\n")
    assert len(hunk.lines) == 2
    assert hunk.lines[0].text == "a b\x0cc"


def test_patch_vazio_nao_tem_trechos():
    assert parse_hunks("") == []


def test_nao_cria_linha_extra_por_causa_do_ultimo_quebra_de_linha():
    com_quebra = parse_hunks("@@ -1 +1 @@\n-a\n+b\n")
    sem_quebra = parse_hunks("@@ -1 +1 @@\n-a\n+b")
    assert com_quebra == sem_quebra
    assert len(com_quebra[0].lines) == 2


def test_devolve_hunks_imutaveis_e_comparaveis():
    (hunk,) = parse_hunks("@@ -1 +1 @@\n-a\n+b\n")
    assert isinstance(hunk, Hunk)
    assert isinstance(hunk.lines, tuple)
