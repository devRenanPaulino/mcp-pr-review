# pr-review-mcp

Servidor MCP que ajuda qualquer LLM a revisar Pull Requests do GitHub. Você cola o link da PR no chat do seu editor, a LLM lê o diff, aponta problemas **na linha exata** com uma severidade, e o servidor publica o review (resumo com o veredito + comentários em linha).

O servidor **não chama nenhuma LLM**. Ele só busca os dados da PR e publica o resultado. Quem raciocina é o modelo do seu editor (Claude Code, Copilot, Gemini CLI, Cursor...).

## Como funciona

```
Você: /mcp__pr-review__review_pr https://github.com/dono/repo/pull/12
  1. inspecionar_pr_url   visão geral da PR
  2. pr_diff              diff com número de linha, em páginas
  3. pr_checks, pr_comments, pr_file   contexto: CI, conversas e arquivos inteiros
  4. (a LLM revisa)
  5. pr_submit_review     calcula o veredito (recomendação) e publica como comentário no GitHub (dry_run=true só mostra a prévia)
```

| Ferramenta | O que faz |
|---|---|
| `inspecionar_pr_url` | Título, descrição, autor, branches e arquivos alterados. Guarda a PR por 10 minutos (`refresh=true` para atualizar). |
| `pr_diff` | Diff numerado, em páginas. Lockfiles, binários e arquivos gerados ficam de fora (`include_generated=true` mostra). |
| `pr_file` | Lê um arquivo inteiro (ou lista uma pasta) no commit da PR (`version="pr"`) ou de antes dela (`"base"`), numerado e em páginas. Recusa binários, arquivos acima de 1 MiB e arquivos de segredo (`.env`, chaves). |
| `pr_checks` | Resultado do CI do último commit: o que falhou (com arquivo e linha do teste, até 5 checks e 10 anotações cada), está rodando ou passou. Sempre consulta o GitHub. |
| `pr_comments` | Conversas que já existem na PR (em linhas, reviews e geral), para não repetir apontamentos. |
| `pr_submit_review` | Valida as linhas, calcula o veredito e publica o review direto, sempre como comentário. Com `dry_run=true` só mostra a prévia. |

Também há o prompt `review_pr` e as instruções do servidor, que ensinam a LLM o fluxo acima.

### Severidades e veredito

| Severidade | Quando |
|---|---|
| 🔴 Crítico | Bug, segurança, perda de dados, quebra de build ou contrato |
| 🟡 Importante | Problema real a corrigir (inclui consumo relevante de recursos) |
| 🔵 Boas práticas | Funciona, mas foge do padrão da linguagem, do framework ou do projeto |
| 💡 Sugestão | Melhoria opcional |

O veredito é calculado pelo código (não pela LLM):
- qualquer crítico, ou 4 ou mais importantes: **mudanças solicitadas**
- de 1 a 3 importantes: **aprovado com ressalvas**
- só boas práticas e sugestões, ou nada: **aprovado**

O veredito é só uma **recomendação escrita no resumo**. O servidor publica sempre como *comentário* (`COMMENT`): nunca aprova nem pede mudanças no GitHub, então não interfere nas regras de aprovação do repositório.

## Instalação

Requisito: [uv](https://docs.astral.sh/uv/getting-started/installation/) instalado e visível no PATH (`uv --version`). O uv baixa o Python 3.13 sozinho, se precisar.

### Para usar (sem clonar o repositório)

Cada pessoa da equipe precisa só de **dois arquivos de configuração** e do próprio token. O `uvx` baixa e roda o servidor direto do GitHub, e atualiza quando o repositório muda:

```json
{
  "mcpServers": {
    "pr-review": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/devRenanPaulino/mcp-pr-review", "pr-review-mcp"],
      "env": { "GITHUB_TOKEN": "${GITHUB_TOKEN}" }
    }
  }
}
```

Para travar numa versão estável, acrescente uma tag: `git+https://github.com/devRenanPaulino/mcp-pr-review@v0.1.0`.

### Para desenvolver (clonando)

```
git clone https://github.com/devRenanPaulino/mcp-pr-review
cd mcp-pr-review
uv sync
uv run pytest
```

## Token do GitHub

Para **ler** PRs públicas não precisa de token (mas o limite de requisições é baixo). Para PRs privadas e para **publicar**, crie um token em *Settings > Developer settings > Personal access tokens*:

- clássico: escopo `repo`
- fine-grained: *Pull requests: Read and write*, *Contents: Read* (para `pr_file`) e *Checks: Read* (para `pr_checks`), nos repositórios desejados

Defina a variável de ambiente `GITHUB_TOKEN` (nunca coloque o token em arquivo versionado). Cada pessoa usa o **seu** token, e o review aparece com o nome dela.

PowerShell: `setx GITHUB_TOKEN "ghp_..."` e reabra o editor (ele só enxerga a variável depois de reiniciar).

## Configurar no editor

### Claude Code (VS Code ou terminal)

Crie `.mcp.json` na raiz do projeto onde você quer revisar PRs, com a configuração da seção "Para usar" acima. Quem está desenvolvendo o servidor pode apontar para a pasta local no lugar do `uvx`:

```json
{
  "mcpServers": {
    "pr-review": {
      "command": "uv",
      "args": ["run", "--directory", "C:\\caminho\\para\\mcp-pr-review", "pr-review-mcp"],
      "env": { "GITHUB_TOKEN": "${GITHUB_TOKEN}" }
    }
  }
}
```

Reinicie o Claude Code e aprove o servidor `pr-review` quando ele perguntar. O servidor entrega um prompt, que aparece como comando. No chat:

```
/mcp__pr-review__review_pr https://github.com/dono/repo/pull/12
```

O prompt carrega o roteiro completo da revisão (as mesmas instruções que o servidor entrega a qualquer host).

A pasta `agents/` tem o mesmo roteiro como arquivo de agente: `pr-reviewer.claude.md` (copie para `.claude/agents/pr-reviewer.md`) e `pr-reviewer.agent.md` (copie para `.github/agents/`, usado pelo Copilot Chat).

### Outros editores

Qualquer host MCP com transporte stdio funciona: o comando é `uv run --directory <pasta> pr-review-mcp` e a variável `GITHUB_TOKEN`.

## Benchmark do roteiro

Para medir com nota se uma mudança no roteiro melhorou a revisão (PRs de teste com bugs conhecidos), veja `benchmark/README.md`. A variável opcional `PR_REVIEW_CAPTURE_FILE` grava cada chamada de `pr_submit_review` num arquivo; sem ela o servidor se comporta como sempre.

## Desenvolvimento

```
uv run pytest                          # todos os testes
uv run mcp dev src/pr_review_mcp/server.py   # Inspector para testar as ferramentas na mão
```

Estrutura (`src/pr_review_mcp/`):

| Arquivo | Papel |
|---|---|
| `server.py` | Ferramentas, prompt e instruções do MCP |
| `github_client.py` | Único arquivo que conhece a API do GitHub |
| `github_url.py`, `models.py` | Link da PR e tipos do domínio |
| `file_pages.py`, `checks_format.py`, `comments_format.py` | Contexto além do diff: arquivos, CI e conversas |
| `capture.py`, `benchmark_score.py` | Captura opcional dos reviews e pontuação do benchmark (offline) |
| `diff.py`, `diff_format.py`, `diff_pages.py`, `pagination.py`, `file_filter.py` | Ler, numerar, filtrar e paginar o diff |
| `verdict.py` | Severidades e regra do veredito |
| `review_format.py`, `review_validation.py`, `review_payload.py`, `review_flow.py` | Formatar, validar linhas, montar o review e a prévia |
| `review_guide.py` | O roteiro que a LLM segue |

Depois de mudar o roteiro, rode `uv run python scripts/generate_agents.py` para atualizar `agents/` (um teste avisa se esquecer).

## Próximos passos

- especialistas dentro do servidor (segurança, desempenho, testes...) e verificações sem LLM
- regras do time em um arquivo `.pr-review.md`
- Azure DevOps e GitLab
