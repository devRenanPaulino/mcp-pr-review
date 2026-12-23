# Itens de maturidade

Escolha os que valem para a feature e diga o mínimo aceitável. O que não vale recebe justificativa curta.

## Observabilidade
- Logs estruturados (JSON) com `traceId`/correlation id, id do usuário (não o e-mail), id do recurso, resultado.
- Níveis: INFO para fluxo normal relevante, WARN para falha esperada (validação, acesso negado em excesso),
  ERROR só para falha que precisa de ação.
- Métricas: contagem de sucesso e erro por código, latência p50/p95/p99, tamanho de fila.
- Tracing distribuído (OpenTelemetry) quando passa por mais de um serviço.
- Alerta com dono e limiar: ex.: taxa de 5xx > 2% em 5 minutos.

## Rate limit e proteção contra abuso
- Limite por IP, por usuário e por recurso caro. Resposta 429 com `Retry-After`.
- Bloqueio progressivo em autenticação. CAPTCHA após N falhas, se fizer sentido.

## LGPD e dados pessoais
- Liste os dados pessoais e sensíveis que a feature coleta, a base legal e a finalidade.
- Coletar o mínimo. Mascarar em log e em tela quando possível (CPF `***.456.789-**`).
- Prazo de retenção e como o titular pede exclusão ou cópia.
- Dados de terceiros (parceiros) com contrato e cifragem.

## Feature flag e liberação
- Feature nova grande nasce desligada, liberada por percentual ou por grupo.
- Definir quem liga, como desliga em emergência e quando a flag é removida.

## Rollback e migração
- Migração de banco reversível ou em duas fases (expand / contract).
- Deploy pode voltar à versão anterior sem perder dado.
- Contrato de API compatível com o app antigo enquanto houver usuário nele.

## Idempotência
- Operações de escrita críticas aceitam `Idempotency-Key`.
- Consumidores de fila ignoram mensagem já processada.

## Auditoria
- Quem fez, o quê, quando, de onde, valor antes e depois, para dado sensível ou financeiro.

## Acessibilidade
- WCAG 2.2 nível AA: contraste, foco visível, navegação por teclado, rótulos, mensagens de erro lidas pelo leitor de tela.

## Desempenho
- SLO declarado (ex.: p95 < 500 ms) e teste de carga se a feature tem volume.
- Paginação e limites em toda listagem.

## Definição de preparado (DoR): antes de entrar na sprint
- [ ] User story e critérios de aceite aprovados.
- [ ] Matrizes e seção de erros revisadas por dev e QA.
- [ ] Perguntas em aberto respondidas ou assumidas como premissa.
- [ ] Dependências externas (credenciais, contratos de API) disponíveis.

## Definição de pronto (DoD)
- [ ] Código revisado, testes de unidade e integração passando.
- [ ] Cada CT automatizado ou executado com evidência.
- [ ] Cada ERR implementado e coberto por teste.
- [ ] Logs, métricas e alertas configurados.
- [ ] Documentação de API atualizada (OpenAPI).
- [ ] Feature flag e plano de rollback definidos, se aplicável.
- [ ] Sem vulnerabilidade alta ou crítica nova nas dependências.
