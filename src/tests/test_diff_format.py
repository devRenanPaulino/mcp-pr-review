from pr_review_mcp.diff_format import CONTINUATION, NO_DIFF, annotate_patch, format_file_blocks
from pr_review_mcp.models import ChangedFile

# Trecho real da PR #8 do nexa-springboot.
PATCH_PR_8 = """@@ -17,7 +17,7 @@ import org.springframework.web.method.annotation.MethodArgumentTypeMismatchExcep
 import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
 import org.springframework.web.server.ResponseStatusException;
 
-import javax.naming.AuthenticationException;
+import org.springframework.security.core.AuthenticationException;
 import java.time.LocalDateTime;
 import java.util.List;
 import java.util.stream.Collectors;
"""


def arquivo(patch, path="src/App.java", status="modified") -> ChangedFile:
    return ChangedFile(path, status, additions=1, deletions=1, patch=patch)


def test_desenha_o_trecho_da_pr_8_com_os_numeros_certos():
    esperado = "\n".join(
        [
            "@@ -17,7 +17,7 @@ import org.springframework.web.method.annotation.MethodArgumentTypeMismatchExcep",
            "    17 |   import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;",
            "    18 |   import org.springframework.web.server.ResponseStatusException;",
            "    19 |   ",
            "L   20 | - import javax.naming.AuthenticationException;",
            "    20 | + import org.springframework.security.core.AuthenticationException;",
            "    21 |   import java.time.LocalDateTime;",
            "    22 |   import java.util.List;",
            "    23 |   import java.util.stream.Collectors;",
        ]
    )
    assert annotate_patch(PATCH_PR_8) == esperado


def test_numeros_grandes_nao_desalinham_a_coluna():
    texto = annotate_patch("@@ -1998,1 +1998,2 @@\n a\n+b\n")
    assert "  1998 |   a" in texto
    assert "  1999 | + b" in texto


def test_arquivo_pequeno_vira_um_bloco_com_titulo_e_cerca():
    (bloco,) = format_file_blocks(arquivo(PATCH_PR_8), budget=10_000)
    assert bloco.startswith("### src/App.java (modified, +1 −1)\n```diff\n@@ -17,7")
    assert bloco.endswith("\n```")


def test_arquivo_sem_patch_explica_que_nao_ha_diff():
    for patch in (None, ""):
        (bloco,) = format_file_blocks(arquivo(patch, "logo.png"), budget=10_000)
        assert NO_DIFF in bloco
        assert bloco.startswith("### logo.png")


def test_diff_grande_e_dividido_em_partes_sem_perder_nenhuma_linha():
    patch = "@@ -1,60 +1,60 @@\n" + "".join(f"-velha {n}\n+nova {n}\n" for n in range(1, 61))
    blocos = format_file_blocks(arquivo(patch), budget=600)
    assert len(blocos) > 1
    assert "parte 1/" in blocos[0] and f"parte {len(blocos)}/{len(blocos)}" in blocos[-1]
    texto = "\n".join(blocos)
    for n in range(1, 61):
        assert f"- velha {n}\n" in texto + "\n"
        assert f"+ nova {n}\n" in texto + "\n"
    assert all(CONTINUATION in b for b in blocos[1:])  # cortou no meio de um trecho único


def test_prefere_cortar_entre_trechos_e_nao_no_meio_deles():
    hunk = "@@ -{a},3 +{a},3 @@\n x\n-y\n+Y\n z\n"
    patch = "".join(hunk.format(a=a) for a in (1, 100, 200, 300))
    blocos = format_file_blocks(arquivo(patch), budget=130)
    assert len(blocos) > 1
    assert all(CONTINUATION not in b for b in blocos)
    assert all(b.count("@@") % 2 == 0 for b in blocos)  # cada trecho tem 2 "@@" e vem inteiro


def test_codigo_com_crases_nao_quebra_a_cerca():
    patch = "@@ -1 +1 @@\n-x\n+print('```')\n"
    (bloco,) = format_file_blocks(arquivo(patch), budget=10_000)
    assert "````diff" in bloco
    assert bloco.endswith("\n````")
