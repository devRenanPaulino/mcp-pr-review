# Benchmark do roteiro de revisão

Mede com nota se uma mudança no roteiro (`review_guide.py`) melhorou ou piorou a revisão.
Tudo roda offline: o pontuador não chama GitHub nem LLM.

## Como funciona
1. Você cria **PRs de teste** num repositório seu (ex.: `bench`), com bugs conhecidos. Nunca feche nem
   acrescente commits a elas: o `head_sha` precisa ficar fixo.
2. Descreve cada PR em `benchmark/cases.json` (copie `cases.example.json`): onde estão os bugs
   (`path`, `line`, `end_line`, `severity`), as armadilhas (`existing_comments`, `ci_catches`) e os
   achados aceitáveis (`acceptable`).
3. Para cada execução, inicie o servidor com `PR_REVIEW_CAPTURE_FILE` apontando para um **arquivo novo**
   e revise as PRs com `dry_run=true` (nada é publicado). Cada chamada de `pr_submit_review`
   (prévia, publicada ou recusada) acrescenta uma linha ao arquivo.
4. Junte as execuções de um roteiro numa pasta (`benchmark/runs/<rotulo>/run1.jsonl`, `run2.jsonl`...)
   e pontue.

Exemplo do `.mcp.json` para uma execução (PowerShell: uma variável por execução):
```json
{ "mcpServers": { "pr-review": {
  "command": "C:\\caminho\\.venv\\Scripts\\pr-review-mcp.exe",
  "env": { "GITHUB_TOKEN": "${GITHUB_TOKEN}",
           "PR_REVIEW_CAPTURE_FILE": "C:\\caminho\\benchmark\\runs\\roteiro-v2\\run1.jsonl" } } } }
```

## Pontuar
```
uv run python scripts/score_benchmark.py --cases benchmark/cases.json --runs benchmark/runs/roteiro-v2
uv run python scripts/score_benchmark.py --cases benchmark/cases.json --runs benchmark/runs/roteiro-v2 --compare benchmark/runs/roteiro-v1
```
Código de saída 2 = algum caso ficou de fora (`ERR-04` sha mudou, `ERR-05` sem execução) ou arquivo inválido (`ERR-06`).

## Regras da nota
- Um achado **casa** com um bug quando o `path` é igual e a linha está dentro de `[line-2, (end_line ou line)+2]`.
  Cada bug casa uma vez.
- Peso do bug: crítico 3, importante 2, boas práticas e sugestão 1.
- Nota do caso = `100 × max(0, peso dos bugs achados − penalidades) ÷ peso total`.
- **Penalidade** (1 ponto de peso) para cada achado que não casou e não está em `acceptable`: repete um
  comentário existente (`repetiu`), aponta o que o CI já reprova (`CI`) ou está fora de qualquer bug (`fora`).
- Caso sem bugs esperados começa em 100 e cada achado indevido tira 25 pontos.
- O veredito esperado é conferido (`ok` ou `diferente`), mas não entra na nota.
- Cada caso roda N vezes (3 é um bom começo) e vale a média. Diferença geral menor que 5 pontos entre
  dois roteiros é "dentro do ruído". Em cada arquivo, só a última linha de cada PR conta.

Os números (3 execuções, 5 pontos de ruído, tolerância de 2 linhas) são um chute inicial: rode o mesmo
roteiro duas vezes e confira se a diferença fica abaixo do ruído.

`benchmark/runs/` não vai para o git (está no `.gitignore`).
