import asyncio

from pr_review_mcp import server
from pr_review_mcp.review_guide import REVIEW_GUIDE
from pr_review_mcp.verdict import Severity


def nomes_das_ferramentas() -> set[str]:
  tools = asyncio.run(server.mcp.list_tools())
  return {t.name for t in tools}


def test_o_guia_so_cita_ferramentas_que_existem():
  existentes = nomes_das_ferramentas()
  for nome in ("inspecionar_pr_url", "pr_diff", "pr_submit_review"):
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
  for nome in ("path", "line", "severity", "category", "message", "suggestion", "end_line"):
    assert campos[nome].get("description"), nome

