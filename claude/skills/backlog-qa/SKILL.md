---
name: backlog-qa
description: Gera um documento funcional e técnico de backlog a partir de uma descrição leiga de feature e do código do workspace, com user story, critérios de aceite, matrizes de teste, Gherkin, ISO 25010:2023, segurança, tratamento de erros por cenário e itens de maturidade.
---

# Skill: backlog-qa

Objetivo: transformar "quero que o usuário consiga X" em um documento que evita os retrabalhos clássicos
de homologação e produção, principalmente o erro que ninguém tratou.

## Formato da entrega
Um briefing curto com 8 seções (veja `templates/documento-backlog.md`) e anexos opcionais:
objetivo, interface (assinatura, docstring, exemplo real de saída), regras, contexto do código,
tabela de erros (fonte única), testes (citam só IDs), decisões e verificação.
Os catálogos em `references/` servem para você PENSAR e para escolher o que entra; não são para copiar inteiros.

## Arquivos desta skill

| Pasta | Arquivo | Para que serve |
|---|---|---|
| `templates/` | `documento-backlog.md` | Esqueleto do briefing. |
| `templates/` | `matrizes.md` | Matrizes de apoio para os anexos, só as dos casos de uso reais. |
| `references/` | `classificacao-features.md` | Tipos de feature e matrizes de cada um. |
| `references/` | `catalogo-http.md` | Quando cada status HTTP faz sentido (consulta; não é para listar todos). |
| `references/` | `catalogo-excecoes.md` | Exceções por stack e camada, com o tratamento esperado. |
| `references/` | `iso25010-2023.md`, `seguranca.md`, `maturidade.md` | Listas de apoio: use só o que vira regra, erro ou teste. |
| `samples/` | `login.md` | Exemplo no formato antigo e completo (referência de profundidade, não de tamanho). |
| `schemas/` | `backlog-qa.schema.json` | JSON opcional do resumo. |
| `scripts/` | `validar_documento.py` | Valida a versão completa (anexos). |

## Passo a passo

1. **Entender o pedido.** Reescreva em 2 a 4 frases. Pergunte só o que muda a solução inteira; o resto vira decisão recomendada.
2. **Varrer o código.** Stack, padrão de erro, autenticação, logs, testes de referência, o que a feature toca, e as lacunas
   (o que o código atual não faz e a feature precisa). Cite arquivos. Procure divergências entre a descrição e o código.
3. **Interface primeiro.** Escreva a assinatura, a docstring e UM exemplo real de saída (cabeçalho, corpo, rodapé) antes
   das regras. É o que mais ajuda a LLM que vai implementar.
4. **Regras.** Numeradas, verificáveis. Uma por estado/variante do mesmo objeto (ex.: arquivo criado, alterado, removido,
   renomeado): diga o que existe e o que não existe em cada um. Nunca diga que um estado "não é tratado" sem dizer só o que falta.
5. **Erros.** Camada por camada (entrada, regra, banco, chamada externa, fila, arquivo, concorrência, autenticação, limites,
   cliente), mas só o que a feature de fato pode sofrer. Exceção específica da stack, onde capturar, tratamento,
   HTTP/código interno, mensagem exata, log, regra de origem. Mensagens só aqui.
6. **Testes.** Uma linha por teste, citando regra e erro. Sem teste de tempo ou memória instável.
7. **Decisões.** Cada pergunta bloqueante vira uma decisão recomendada com quem confirma.
8. **Verificação.** Comandos reais do projeto e critério de pronto objetivo.
9. **Ordem de implementação** em passos pequenos.
10. **Anexos** só quando agregam (Gherkin completo, matrizes de apoio).
11. Confira consistência cruzada (regra → erro → teste) antes de entregar.

## Regras de qualidade
- Concreto vence genérico: dê o texto da mensagem e o nome da exceção.
- Uma mensagem tem um único lugar. Os testes citam o ID.
- Nada de linhas "não se aplica" para preencher tabela.
- Não revele em mensagem ao usuário se uma conta existe (autenticação).
- Se o código contradiz a descrição, mostre a contradição e decida ou pergunte.
