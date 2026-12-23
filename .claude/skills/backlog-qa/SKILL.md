---
name: backlog-qa
description: Gera uma especificação funcional e técnica rica, respondida no chat, a partir de uma descrição leiga de feature e do código do workspace. Inclui user story, critérios de aceite, regras, interface com exemplos, tratamento de erros por situação (HTTP, exceção, mensagem, log), cenários Gherkin, segurança, qualidade ISO 25010:2023 e maturidade.
---

# Skill: backlog-qa

Objetivo: transformar "quero que o usuário consiga X" em uma especificação que evita os retrabalhos clássicos
de homologação e produção, principalmente o erro que ninguém tratou.

A resposta vai **no chat ou no terminal** onde o pedido foi feito. Não crie arquivo a menos que o usuário peça.
Sem data, versão, status ou nome de autor no topo.

## Arquivos desta skill

| Pasta | Arquivo | Para que serve |
|---|---|---|
| `templates/` | `documento-backlog.md` | Modelo da resposta, seção por seção. |
| `templates/` | `matrizes.md` | Matrizes de apoio (campos, permissões, estados de tela, mobile, pipeline, integração). Use só as dos casos reais. |
| `references/` | `classificacao-features.md` | Tipo da feature e o que cada tipo pede. |
| `references/` | `catalogo-http.md` | Quando cada status HTTP faz sentido. Consulta, não para listar todos. |
| `references/` | `catalogo-excecoes.md` | Exceções por stack e camada, com o tratamento esperado. |
| `references/` | `iso25010-2023.md`, `seguranca.md`, `maturidade.md` | Listas de apoio para pensar. Entram na resposta só os itens que mudam algo. |
| `samples/` | `login.md` | Exemplo completo de resposta, no formato certo. |
| `schemas/` | `backlog-qa.schema.json` | JSON opcional, para exportar para outras ferramentas. |
| `scripts/` | `validar_documento.py` | Confere uma resposta salva em arquivo (seções, placeholders, IDs proibidos). |

## Passo a passo

### 1. Entender o pedido
Reescreva em 2 a 4 frases: quem usa, o que quer fazer, por quê, e o que fica de fora.
Pergunte antes de seguir só o que muda a solução inteira (ex.: "é web ou app?"). O resto vira decisão recomendada.

### 2. Ler o código
Procure e anote, citando caminhos de arquivo:
- Stack, framework, versões, biblioteca de validação, de log e de teste.
- Rotas, telas, jobs ou filas que a feature toca ou cria.
- Entidades e restrições de banco (unique, not null, chave estrangeira, tamanho).
- Padrão atual de erro: handler global? formato da resposta (ex.: RFC 9457 Problem Details)? exceções próprias? mensagens centralizadas?
- Autenticação e autorização: como identifica o usuário e onde checa papéis.
- Logs, métricas, feature flags e testes que servem de modelo.
- **Lacunas**: o que o projeto ainda não tem e a feature vai precisar (ex.: não existe rate limit).

### 3. Classificar a feature
Use `references/classificacao-features.md`. Uma feature pode ter mais de um tipo (ex.: tela + API + integração).
Diga o tipo na resposta e escolha só o que ele pede.

### 4. Escrever a resposta
Siga `templates/documento-backlog.md`. Resumo das seções, na ordem:

1. **Resumo**: em 3 linhas, para qualquer pessoa entender.
2. **O que encontrei no código**: stack, arquivos que serão criados ou alterados, lacunas.
3. **User story e critérios de aceite**: lista de verificação marcável.
4. **Regras de negócio**: frases verificáveis, uma por estado ou variante do objeto.
5. **Interface**: assinatura da rota/tool/função, ou desenho da tela, com **exemplo real de entrada e de saída**, de sucesso e de erro.
6. **Fluxo**: passo a passo do caminho feliz e dos alternativos.
7. **Validação de campos** (se houver entrada): campo, regra, exemplo inválido, mensagem.
8. **Tratamento de erros e exceções** (seção principal): tabela por situação, ver abaixo.
9. **Cenários de teste (Gherkin)**: um por situação, cenário pelo nome da situação.
10. **Segurança e abuso**: só o que se aplica, com a defesa concreta.
11. **Qualidade (ISO/IEC 25010:2023)**: só as características relevantes, uma linha cada.
12. **Maturidade**: só o que se aplica (observabilidade, limite de uso, LGPD, feature flag, reversão).
13. **Decisões e dúvidas**: o que foi assumido e quem confirma.
14. **Como verificar e quando está pronto**: comandos reais do projeto e critério objetivo.
15. **Ordem de implementação sugerida**: 4 a 8 passos pequenos.

### 5. Tratamento de erros: como preencher
Pense camada por camada, mas escreva só o que a feature de fato pode sofrer: entrada, regra de negócio,
banco, chamada externa, fila, arquivo, concorrência, autenticação, limites e cliente (rede, timeout, sessão).

Tabela por situação, com estas colunas:

| Situação | Protocolo | Exceção a capturar e onde | O que o sistema faz | Mensagem exata ao usuário | Log e alerta |
|---|---|---|---|---|---|
| E-mail já cadastrado | HTTP 409 | `IntegrityError` no repositório | Rollback, não tenta de novo | "Este e-mail já está cadastrado." | WARNING com traceId, sem o e-mail em texto |

- **Protocolo**: o real (HTTP 422, 409, 503...). Fora de HTTP, o equivalente (código de saída, exceção do host MCP, status da fila).
- **Exceção**: nome real da biblioteca da stack (`catalogo-excecoes.md`), nunca "Exception" genérica.
- **O que faz**: retry (quantas vezes, com espera crescente), rollback, compensação, falha segura (negar em dúvida) ou falha rápida.
- **Mensagem**: texto pronto, sem detalhe técnico, dizendo o que a pessoa pode fazer.
- **Log**: nível e campos úteis (traceId, id do recurso); nunca senha, token, documento ou cartão.
Não repita a mensagem em outro lugar da resposta.

### 6. Cenários Gherkin
- Em português (`Dado`, `E`, `Quando`, `Então`).
- O título do cenário usa o nome da situação, com o protocolo: `Cenário: HTTP 409 – e-mail já cadastrado`.
- O corpo diz o que a pessoa vê (a mensagem é a da tabela, sem copiar o texto), o que acontece com os dados digitados e o que vai para o log.
- Use `Esquema do Cenário` com `Exemplos` quando só os dados mudam.

### 7. Segurança, ISO e maturidade sem enchimento
Use as listas de `references/`, mas só escreva o que muda código, erro ou teste. Cada item sai com a ação concreta.
Exemplos bons: "senha nunca em log (teste que varre os logs)"; "mesmo tempo de resposta para conta existente e inexistente".
Exemplo ruim: "A feature deve ser segura".

### 8. Fechar
Confira a coerência: toda regra importante tem situação de erro ou cenário; toda situação de erro tem cenário;
toda mensagem aparece uma vez. Diga o que foi assumido.

## Regras de qualidade
- Concreto vence genérico: o texto da mensagem, o nome da exceção, o caminho do arquivo.
- Para quem não é dev: explique o termo difícil entre parênteses.
- Sem IDs internos tipo "ERR-04" ou "CT-12". Use o protocolo real e o nome da situação.
- Se o código contradiz a descrição, mostre a contradição e recomende uma decisão.
- Se a feature for grande, divida em partes e entregue por etapas.
