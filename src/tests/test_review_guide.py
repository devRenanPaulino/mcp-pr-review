import asyncio

import pytest

from pr_review_mcp import server
from pr_review_mcp.review_guide import REVIEW_GUIDE
from pr_review_mcp.verdict import Severity


def nomes_das_ferramentas() -> set[str]:
  tools = asyncio.run(server.mcp.list_tools())
  return {t.name for t in tools}


def test_o_guia_so_cita_ferramentas_que_existem():
  existentes = nomes_das_ferramentas()
  for nome in ("inspecionar_pr_url", "pr_diff", "pr_file", "pr_checks", "pr_comments", "pr_submit_review"):
    assert nome in REVIEW_GUIDE
    assert nome in existentes


def test_o_guia_lista_todas_as_severidades_do_enum():
  for severity in Severity:
    assert f"`{severity.value}`" in REVIEW_GUIDE


def test_servidor_entrega_o_guia_como_instrucoes():
  assert server.mcp.instructions == REVIEW_GUIDE


def test_prompt_review_pr_inclui_o_guia_e_o_link():
  texto = server.review_pr("https://github.com/o/r/pull/3")
  assert REVIEW_GUIDE in texto
  assert texto.rstrip().endswith("https://github.com/o/r/pull/3")


def test_campos_do_achado_tem_descricao_para_a_llm():
  tool = next(t for t in asyncio.run(server.mcp.list_tools()) if t.name == "pr_submit_review")
  campos = tool.input_schema["$defs"]["CommentInput"]["properties"]
  for nome in ("path", "line", "severity", "category", "message", "suggestion", "prevention", "end_line"):
    assert campos[nome].get("description"), nome



def test_agentes_em_agents_estao_em_dia_com_o_guia():
  """Se falhar: rode `uv run python scripts/generate_agents.py`."""
  from pathlib import Path

  pasta = Path(__file__).resolve().parents[2] / "agents"
  if not pasta.exists():
    pytest.skip("pasta agents/ não existe neste checkout")
  for arquivo in pasta.glob("pr-reviewer.*.md"):
    assert REVIEW_GUIDE in arquivo.read_text(encoding="utf-8").replace("\r\n", "\n"), arquivo.name


REGRAS_DE_CONTEXTO = (
  "Não aponte o que o CI já reprova",
  "entra no `summary` como contexto, não como achado novo",
  "Não repita um apontamento já feito",
  "de um review anterior seu",
  "citando o anterior",
  "procure a classe inteira",
  "Aponte a causa raiz",
  "alternativa durável",
  "ela não pode criar um problema novo",
  "confira cada apontamento anterior",
)


def test_guia_traz_as_regras_de_ci_e_de_conversas_ja_feitas():
  texto = " ".join(REVIEW_GUIDE.split())
  for regra in REGRAS_DE_CONTEXTO:
    assert regra in texto, regra


def test_arquivos_de_agente_traem_as_mesmas_regras():
  from pathlib import Path

  pasta = Path(__file__).resolve().parents[2] / "agents"
  if not pasta.exists():
    pytest.skip("pasta agents/ não existe neste checkout")
  for arquivo in pasta.glob("pr-reviewer.*.md"):
    texto = " ".join(arquivo.read_text(encoding="utf-8").split())
    for regra in REGRAS_DE_CONTEXTO:
      assert regra in texto, (arquivo.name, regra)


def test_prompt_funciona_mesmo_com_chaves_no_roteiro_e_na_url():
  texto = server.review_pr("https://github.com/o/r/pull/3?x={a}")
  assert "`}`" in texto and texto.rstrip().endswith("pull/3?x={a}")
