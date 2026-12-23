#!/usr/bin/env python3
"""Confere uma resposta do agente backlog-qa que foi salva em arquivo.

Uso: python validar_documento.py caminho/da/resposta.md

Confere:
  - se as seções obrigatórias existem;
  - se sobrou algum placeholder do modelo (<...>);
  - se há cabeçalho de data, versão, status ou autor (não deve ter);
  - se há IDs internos como ERR-04, CT-12 ou RN-03 (não deve ter);
  - se a tabela de tratamento de erros tem protocolo (HTTP nnn) e mensagem em todas as linhas;
  - se há ao menos um cenário Gherkin.

Só usa a biblioteca padrão. Sai com código 1 se houver problema.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SECOES = [
    "Resumo",
    "O que encontrei no código",
    "User story e critérios de aceite",
    "Regras de negócio",
    "Interface",
    "Tratamento de erros e exceções",
    "Cenários de teste",
    "Decisões e dúvidas",
    "Como verificar e quando está pronto",
]
ID_PROIBIDO = re.compile(r"\b(?:ERR|CT|RN|CA|US|AB|Q|M)-\d+\b")
CABECALHO_PROIBIDO = re.compile(r"^\|?\s*(Data|Versão|Autor|Status)\s*\|", re.IGNORECASE)
PLACEHOLDER = re.compile(r"<(?!!--)[^<>\n]{2,80}>")
HTML_OK = {"br", "br/", "details", "/details", "summary", "/summary"}


def celulas(linha: str) -> list[str]:
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def validar(texto: str) -> list[str]:
    erros: list[str] = []
    linhas = texto.splitlines()

    for nome in SECOES:
        if not any(re.match(rf"^##\s+{re.escape(nome)}", l, re.IGNORECASE) for l in linhas):
            erros.append(f"Seção obrigatória ausente: '## {nome}'")

    em_codigo = False
    em_comentario = False
    for n, l in enumerate(linhas, 1):
        if l.strip().startswith("```"):
            em_codigo = not em_codigo
            continue
        if "<!--" in l:
            em_comentario = "-->" not in l
            continue
        if em_comentario:
            em_comentario = "-->" not in l
            continue
        if CABECALHO_PROIBIDO.match(l):
            erros.append(f"Linha {n}: cabeçalho de data/versão/autor/status não deve existir")
        if not em_codigo:
            for m in PLACEHOLDER.finditer(l):
                if m.group(0)[1:-1].strip().lower() not in HTML_OK:
                    erros.append(f"Linha {n}: placeholder não preenchido {m.group(0)}")
        for m in ID_PROIBIDO.finditer(l):
            erros.append(f"Linha {n}: ID interno proibido '{m.group(0)}'; use o protocolo real e o nome da situação")

    # tabela de erros
    ini = next((i for i, l in enumerate(linhas) if re.match(r"^##\s+Tratamento de erros", l, re.IGNORECASE)), None)
    if ini is not None:
        fim = next((i for i in range(ini + 1, len(linhas)) if re.match(r"^##\s", linhas[i])), len(linhas))
        bloco = linhas[ini:fim]
        cab_idx = next((i for i, l in enumerate(bloco) if l.lstrip().startswith("|") and "Protocolo" in l), None)
        if cab_idx is None:
            erros.append("Tabela de erros sem coluna 'Protocolo'")
        else:
            cab = celulas(bloco[cab_idx])
            col_proto = cab.index("Protocolo")
            col_msg = next((k for k, c in enumerate(cab) if c.lower().startswith("mensagem")), None)
            linhas_tab = [l for l in bloco[cab_idx + 2:] if l.lstrip().startswith("|")]
            if not linhas_tab:
                erros.append("Tabela de erros sem nenhuma linha")
            for l in linhas_tab:
                cel = celulas(l)
                if len(cel) < len(cab):
                    erros.append(f"Tabela de erros: linha incompleta: {cel[0]}")
                    continue
                if not cel[col_proto]:
                    erros.append(f"Tabela de erros: '{cel[0]}' sem protocolo")
                elif cel[col_proto].lower().startswith("http") and not re.search(r"HTTP\s+[1-5]\d\d", cel[col_proto]):
                    erros.append(f"Tabela de erros: '{cel[0]}' com protocolo sem código (use 'HTTP 422')")
                if col_msg is not None and not cel[col_msg]:
                    erros.append(f"Tabela de erros: '{cel[0]}' sem mensagem")
                if re.fullmatch(r"`?(Exception|Throwable|BaseException)`?", cel[2] if len(cel) > 2 else ""):
                    erros.append(f"Tabela de erros: '{cel[0]}' usa exceção genérica; indique a exceção específica")

    if not re.search(r"^\s*(Cenário|Esquema do Cenário|Scenario):", texto, re.MULTILINE):
        erros.append("Nenhum cenário Gherkin encontrado")

    return erros


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    caminho = Path(sys.argv[1])
    erros = validar(caminho.read_text(encoding="utf-8"))
    if erros:
        print(f"{len(erros)} problema(s) em {caminho}:")
        for e in erros:
            print(f"  - {e}")
        return 1
    print(f"OK: {caminho} passou em todas as verificações.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
