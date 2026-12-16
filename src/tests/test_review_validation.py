from pr_review_mcp.models import ChangedFile, PullRequest
from pr_review_mcp.review_format import ReviewComment
from pr_review_mcp.review_validation import commentable_lines, validate_comments
from pr_review_mcp.verdict import Severity

# Novo arquivo: duas "janelas" (hunks). Linhas novas aceitas: 10,11,12,13 e 30,31.
PATCH = (
  "@@ -10,3 +10,4 @@\n"
  " contexto\n"
  "-velha\n"
  "+nova1\n"
  "+nova2\n"
  " contexto2\n"
  "@@ -30,1 +30,2 @@\n"
  " ctx\n"
  "+add\n"
)


def pr(*files: ChangedFile) -> PullRequest:
  return PullRequest(
    repo="o/r", number=1, url="u", title="t", description="", author="a",
    source_branch="b", target_branch="main", state="open", is_draft=False,
    head_sha="h", base_sha="b", files=tuple(files),
  )


def file(path="a.py", patch: str | None = PATCH) -> ChangedFile:
  return ChangedFile(path=path, status="modified", additions=1, deletions=1, patch=patch)


def comment(line=11, path="a.py", end_line=None) -> ReviewComment:
  return ReviewComment(path=path, line=line, severity=Severity.IMPORTANT,
                       category="x", message="m", end_line=end_line)


def test_commentable_lines_inclui_adicionadas_e_contexto_e_ignora_removidas():
  assert commentable_lines(PATCH) == {10, 11, 12, 13, 30, 31}


def test_linha_dentro_do_diff_e_valida():
  r = validate_comments([comment(11), comment(31)], pr(file()))
  assert [c.line for c in r.valid] == [11, 31]
  assert r.rejected == ()


def test_linha_fora_do_diff_e_recusada_com_motivo():
  r = validate_comments([comment(20)], pr(file()))
  assert r.valid == ()
  assert "linha 20" in r.rejected[0].reason
  assert r.rejected[0].comment.line == 20


def test_arquivo_que_nao_esta_no_pr_e_recusado():
  r = validate_comments([comment(path="outro.py")], pr(file()))
  assert "não faz parte" in r.rejected[0].reason


def test_arquivo_sem_diff_e_recusado():
  r = validate_comments([comment()], pr(file(patch=None)))
  assert "sem diff" in r.rejected[0].reason or "não tem diff" in r.rejected[0].reason


def test_intervalo_dentro_do_mesmo_trecho_e_valido():
  assert validate_comments([comment(10, end_line=13)], pr(file())).rejected == ()
  assert validate_comments([comment(11, end_line=11)], pr(file())).rejected == ()


def test_intervalo_que_atravessa_dois_trechos_e_recusado():
  r = validate_comments([comment(12, end_line=30)], pr(file()))
  assert len(r.rejected) == 1


def test_intervalo_invertido_e_recusado():
  r = validate_comments([comment(13, end_line=11)], pr(file()))
  assert "menor" in r.rejected[0].reason


def test_mistura_separa_validos_e_recusados_mantendo_a_ordem():
  r = validate_comments([comment(11), comment(99), comment(30)], pr(file()))
  assert [c.line for c in r.valid] == [11, 30]
  assert [x.comment.line for x in r.rejected] == [99]


def test_aceita_gerador_e_lista_vazia():
  assert validate_comments((c for c in []), pr(file())).valid == ()
  assert len(validate_comments((comment(11) for _ in range(2)), pr(file())).valid) == 2
