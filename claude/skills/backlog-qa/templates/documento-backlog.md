# <Nome da feature>

| Campo | Valor |
|---|---|
| Data | <AAAA-MM-DD> |
| Versão | 1 |
| Tipo(s) | <ex.: Ferramenta MCP + integração externa> |
| Código analisado | <arquivos principais> |

## 1. Objetivo
<2 a 4 frases: quem usa, o que quer, por quê. Em uma linha: o que fica fora do escopo.>

## 2. Interface
**Assinatura e docstring (o que a LLM ou o chamador vê):**
```
<assinatura exata>
<docstring>
```
**Exemplo real de saída (sucesso):**
```
<cabeçalho, corpo e rodapé como o usuário recebe>
```
**Exemplo de saída de erro:** <uma linha, citando o ERR-xx>

## 3. Regras
| ID | Regra (verificável) | Origem |
|---|---|---|
| RN-01 | | descrição, código ou decisão |

## 4. Contexto do código existente
| Item | Encontrado | Arquivo |
|---|---|---|
| Stack e padrão de erro | | |

**O que será criado ou alterado:** <lista de arquivos>
**Lacunas do código que a feature precisa resolver:** <lista curta>

## 5. Erros e exceções (fonte única de mensagens)
| ID | Falha | Onde capturar | Exceção ou condição | Tratamento (retry, rollback, fail-closed) | HTTP / código interno | Mensagem exata | Log (nível e campos) | Regra |
|---|---|---|---|---|---|---|---|---|
| ERR-01 | | | | | | | | RN-01 |

## 6. Testes
Cada linha cita regra e erro pelo ID. Não repita mensagens aqui.
| ID | Cenário (uma linha) | Regra | Erro |
|---|---|---|---|
| CT-01 | | RN-01 | — |

## 7. Decisões
| ID | Decisão tomada (ou premissa a confirmar) | Quem confirma |
|---|---|---|
| D-01 | | |

## 8. Verificação e definição de pronto
- Comandos: `<comando de teste>`, `<comando de lint ou build>`
- Pronto quando: <lista curta e objetiva; inclui "testes antigos continuam passando">

## Ordem de implementação sugerida
<4 a 8 passos pequenos, cada um com seus testes>

## Anexos (opcionais, só se agregarem)
- A. Cenários Gherkin completos (citam CT e ERR, sem repetir mensagem)
- B. Matrizes de apoio (campos, permissões, estados de UI, mobile, pipeline) só dos casos de uso reais
