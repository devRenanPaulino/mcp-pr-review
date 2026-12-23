# <Nome da feature>

<!-- Modelo da resposta do agente. Responda no chat. Sem data, versão, status ou autor. Sem IDs tipo ERR-04.
     Apague as dicas entre comentários e as seções que a feature realmente não precisa. -->

## Resumo
<3 linhas em linguagem simples: quem usa, o que consegue fazer, por que importa. Uma linha com o que fica de fora.>

## O que encontrei no código
| Item | O que há hoje | Arquivo |
|---|---|---|
| Stack | <ex.: Python 3.13, FastAPI, SQLAlchemy> | <pyproject.toml> |
| Padrão de erro | <handler global? formato da resposta?> | <arquivo> |
| Autenticação | <como o usuário é identificado> | <arquivo> |
| Logs e testes | <o que existe e serve de modelo> | <arquivo> |

**Vou criar ou alterar:** <lista de arquivos e o que muda em cada um>
**Lacunas que a feature precisa resolver:** <o que o projeto ainda não tem>

## User story e critérios de aceite
**Como** <papel>, **quero** <ação>, **para** <benefício>.

- [ ] <critério que dá para observar e testar>
- [ ] <critério>

## Regras de negócio
<Frases verificáveis. Se o objeto tem estados (criado, alterado, removido...), uma regra por estado.>
- <regra>

## Interface
<Assinatura da rota, tool ou função (com a descrição que quem chama vê), ou o desenho da tela.>

```
<assinatura>
```

**Exemplo de entrada:**
```
<exemplo real>
```
**Exemplo de saída (sucesso):**
```
<cabeçalho, corpo e rodapé como o usuário recebe>
```
**Exemplo de saída (erro):**
```
<corpo real do erro, com o mesmo formato do projeto>
```

## Fluxo
1. <caminho feliz, passo a passo>
2. <alternativos: o que muda se...>

## Validação de campos
| Campo | Regra | Exemplo inválido | Mensagem |
|---|---|---|---|

## Tratamento de erros e exceções
<Seção principal. Uma linha por situação real. A mensagem aparece só aqui.>

| Situação | Protocolo | Exceção a capturar e onde | O que o sistema faz | Mensagem exata ao usuário | Log e alerta |
|---|---|---|---|---|---|
| <ex.: e-mail já cadastrado> | HTTP 409 | `IntegrityError` no repositório | rollback, sem retry | "Este e-mail já está cadastrado." | WARNING com traceId |

**Checklist de quem implementa:**
- [ ] Cada situação acima tem captura específica no lugar indicado, sem `except Exception` engolindo erro.
- [ ] Nenhum erro mostra stack trace, SQL, caminho de arquivo ou nome de classe ao usuário.
- [ ] Toda chamada externa tem timeout; retry só em erro passageiro e em operação que pode repetir sem efeito duplicado.
- [ ] Ação de gravação que falha no meio desfaz o que já fez.
- [ ] Logs têm identificador da requisição e nunca dado sensível.
- [ ] Existe teste para cada situação.

## Cenários de teste (Gherkin)
```gherkin
# language: pt
Funcionalidade: <nome>

  Cenário: <caminho feliz>
    Dado <estado>
    Quando <ação>
    Então <resultado observável>

  Cenário: HTTP 409 – <nome da situação>
    Dado <estado>
    Quando <ação>
    Então a pessoa vê a mensagem de "<nome da situação>" da tabela de erros
    E <efeito nos dados, na tela e no log>
```

## Segurança e abuso
<Só o que se aplica, com a defesa concreta.>
- **<como alguém abusaria>:** <defesa e como testar>

## Qualidade (ISO/IEC 25010:2023)
<Só as características relevantes, uma linha cada, com o que verificar.>
- **Confiabilidade:** <o que acontece se o banco ou o parceiro cair>

## Maturidade
<Só o que se aplica: observabilidade, limite de uso, LGPD, feature flag, reversão (rollback).>
- <item e o mínimo aceitável>

## Decisões e dúvidas
| Decisão tomada (ou premissa) | Por quê | Quem confirma |
|---|---|---|

## Como verificar e quando está pronto
- Comandos: `<comando de teste>`, `<comando de lint ou build>`
- Pronto quando: <lista curta e objetiva; inclui "os testes antigos continuam passando">

## Ordem de implementação sugerida
1. <passo pequeno, com seus testes>

<Fechamento: oferecer salvar em arquivo, gerar os testes ou começar a implementar.>
