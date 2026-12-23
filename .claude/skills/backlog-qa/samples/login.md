# Login com e-mail e senha

> Exemplo de resposta do agente backlog-qa. Os nomes de arquivo e a stack são hipotéticos, para mostrar o nível
> de detalhe esperado. Veio da planilha de login do Renan (código de status, se aplica, comportamento esperado).

## Resumo
Quem já tem cadastro entra no sistema com e-mail e senha e cai na página inicial. Se algo falhar, vê uma mensagem
clara e não perde o que digitou (só a senha é limpa). Depois de 5 erros seguidos, o acesso é travado por 15 minutos.
Fora desta entrega: cadastro, recuperação de senha, login social e MFA (segundo fator).

## O que encontrei no código
| Item | O que há hoje | Arquivo |
|---|---|---|
| Stack | React 18 + TypeScript (web); Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL (API) | `web/package.json`, `api/pyproject.toml` |
| Padrão de erro | Handler global devolve Problem Details (RFC 9457) com `code` e `traceId` | `api/app/core/errors.py` |
| Autenticação | JWT assinado com `JWT_SECRET`; senha com hash Argon2id | `api/app/services/auth_service.py` |
| Logs | `structlog` em JSON com `trace_id`; sem métricas de login | `api/app/core/logging.py` |
| Testes | `pytest` + `httpx.AsyncClient` | `api/tests/test_users.py` |

**Vou criar ou alterar:** rota `POST /auth/login` em `api/app/routers/auth.py` (nova), tabela `login_attempts` (nova, com migração),
`web/src/pages/Login.tsx` (existe, sem integração) e `web/src/lib/api.ts` (sem timeout hoje).
**Lacunas:** não há limite de tentativas no projeto, não há métrica de login, e o cliente HTTP do front não tem timeout.

## User story e critérios de aceite
**Como** usuário cadastrado, **quero** entrar com meu e-mail e senha, **para** acessar o sistema.

- [ ] Com credenciais corretas, recebo o token de acesso e vou para a página inicial (ou para a página que tentei abrir antes).
- [ ] Campo vazio mostra "Preencha este campo." no próprio campo, sem chamar a API.
- [ ] E-mail sem @ mostra "Informe um e-mail válido." e mantém o que digitei.
- [ ] Credenciais erradas mostram sempre a mesma mensagem, exista a conta ou não.
- [ ] Depois de 5 erros seguidos o botão Entrar fica desabilitado, com o tempo de espera.
- [ ] Falha de rede ou do servidor mostra aviso amigável e mantém o e-mail.

## Regras de negócio
- E-mail e senha são obrigatórios; o e-mail tem formato válido (3 a 254 caracteres).
- Credenciais corretas geram token de acesso (15 min) e token de renovação (7 dias).
- Mesma mensagem e tempo de resposta parecido para "conta não existe" e "senha errada". A planilha original sugeria
  "Usuário inexistente"; isso permitiria descobrir quais e-mails têm conta, então foi trocado.
- 5 falhas seguidas no mesmo e-mail em 15 minutos bloqueiam novas tentativas por 15 minutos.
- Em qualquer erro, o e-mail continua no campo e a senha é limpa.

## Interface
```
POST /auth/login
Content-Type: application/json
```
**Entrada:**
```json
{ "email": "ana@exemplo.com", "password": "Senha@123" }
```
**Saída (sucesso, HTTP 200):**
```json
{ "access_token": "eyJ...", "refresh_token": "eyJ...", "token_type": "bearer", "expires_in": 900 }
```
**Saída (erro, HTTP 401):**
```json
{ "type": "about:blank", "title": "Credenciais inválidas", "status": 401,
  "detail": "E-mail ou senha inválidos.", "code": "CREDENCIAIS_INVALIDAS", "traceId": "b7f3..." }
```
A resposta de login leva `Cache-Control: no-store`.

## Fluxo
1. A pessoa preenche e-mail e senha e clica em Entrar; o botão passa a "Entrando..." e fica desabilitado (evita clique duplo).
2. O front valida campo vazio e formato do e-mail antes de chamar a API.
3. A API confere o limite de tentativas. Se estourou, responde HTTP 429 sem olhar a senha.
4. Busca o usuário e confere o hash. Errou: registra a tentativa e responde HTTP 401. Acertou: zera o contador e devolve os tokens.
5. O front guarda a sessão e leva a pessoa à página inicial.

## Validação de campos
| Campo | Regra | Exemplo inválido | Mensagem |
|---|---|---|---|
| e-mail | obrigatório, formato de e-mail, até 254 caracteres; tira espaços e usa minúsculas | `renan.gmail.com` | "Informe um e-mail válido." |
| e-mail | não pode ser só espaços | `"   "` | "Preencha este campo." |
| senha | obrigatória, até 128 caracteres (limite evita travar o servidor no cálculo do hash); não se tiram espaços | 129 caracteres | "E-mail ou senha inválidos." |

## Tratamento de erros e exceções
| Situação | Protocolo | Exceção a capturar e onde | O que o sistema faz | Mensagem exata ao usuário | Log e alerta |
|---|---|---|---|---|---|
| Campo obrigatório vazio ou corpo malformado | HTTP 400 | `RequestValidationError` no handler global | Falha rápida, lista todos os campos | "Preencha este campo." (em cada campo) | INFO com nomes dos campos, sem valores |
| E-mail em formato inválido | HTTP 422 | `pydantic.ValidationError` (`EmailStr`) no schema `LoginRequest` | Falha rápida | "Informe um e-mail válido." | INFO |
| Conta inexistente ou senha errada | HTTP 401 | `VerifyMismatchError` (Argon2) ou usuário `None` em `auth_service.authenticate()` | Mesma resposta nos dois casos; com conta inexistente confere contra um hash fictício para igualar o tempo; conta a tentativa | "E-mail ou senha inválidos." | WARNING com hash SHA-256 do e-mail e IP, nunca a senha. Alerta se passar de 50 falhas/min no total (suspeita de ataque) |
| Excesso de tentativas | HTTP 429 com `Retry-After` | Dependência `rate_limit_login` antes do service | Não confere a senha | "Muitas tentativas. Tente de novo em {minutos} minutos." | WARNING; alerta se passar de 20 bloqueios/min |
| Corpo grande demais | HTTP 413 | Limite do proxy (nginx, 4 KB) | Rejeita antes do hash | "Os dados enviados são grandes demais." | WARNING com IP |
| Banco fora do ar ou pool esgotado | HTTP 503 com `Retry-After: 30` | `sqlalchemy.exc.OperationalError`, `sqlalchemy.exc.TimeoutError` em `auth_service` | Uma nova tentativa após 200 ms só para erro de conexão; depois falha | "Serviço temporariamente indisponível. Tente de novo em instantes." | ERROR; alerta ao plantão se passar de 5 em 1 min |
| Consulta ao banco estoura 3 s | HTTP 504 | `OperationalError` por `QueryCanceled` (`statement_timeout`) | Sem retry (não piorar um banco lento) | "O servidor demorou para responder. Tente de novo mais tarde." | ERROR com duração; alerta urgente |
| Falha ao gravar a tentativa | HTTP 503 | `SQLAlchemyError` em `register_attempt()` | Falha segura: se não dá para contar tentativas, nega o login em vez de liberar sem limite | "Serviço temporariamente indisponível. Tente de novo em instantes." | ERROR; alerta ao plantão |
| Chave do JWT ausente | HTTP 500 | `KeyError` ou `jwt.InvalidKeyError` na subida da API | Aplicação nem sobe; nunca emite token sem assinatura | "Ocorreu um erro inesperado. Tente de novo mais tarde. Código: {traceId}" | CRITICAL; alerta crítico |
| Erro inesperado | HTTP 500 | Handler global (única captura genérica) | Resposta genérica, sem stack trace | "Ocorreu um erro inesperado. Tente de novo mais tarde. Código: {traceId}" | ERROR com stack e traceId; alerta se 5xx passar de 2% em 5 min |
| Rede do cliente lenta ou caída | sem HTTP (cliente) | `TypeError` do `fetch` ou `TimeoutError` de `AbortSignal.timeout(10000)` em `api.ts` | Não reenvia sozinho (login não deve repetir); mantém o e-mail; libera o botão | Sem rede: "Sem conexão com a internet. Verifique e tente de novo." Lento: "O servidor demorou para responder. Tente de novo." | Evento de front sem dado pessoal |
| Cliente fecha a aba durante o login | HTTP 499 (registrado pelo proxy) | `asyncio.CancelledError` (relançar, nunca engolir) | Nenhuma sessão é gravada; rollback | sem mensagem | INFO |

**Checklist de quem implementa:**
- [ ] Cada situação tem captura específica, sem `except Exception` engolindo erro (só o handler global é genérico).
- [ ] Nenhum erro mostra stack trace, SQL ou nome de classe.
- [ ] Senha, token e e-mail em texto nunca vão para o log.
- [ ] O front limpa a senha e mantém o e-mail em todo erro.
- [ ] Existe teste para cada linha da tabela.

## Cenários de teste (Gherkin)
```gherkin
# language: pt
Funcionalidade: Login com e-mail e senha

  Contexto:
    Dado que a pessoa está na tela de login

  Cenário: HTTP 200 – login com credenciais válidas
    Dado que "ana@exemplo.com" está cadastrada com a senha "Senha@123"
    Quando ela preenche e-mail e senha e clica em "Entrar"
    Então a API responde 200 com os dois tokens
    E o contador de falhas dessa conta volta a zero
    E ela é levada à página inicial, ou à página que tentou abrir antes

  Esquema do Cenário: HTTP 400 – campo obrigatório vazio
    Quando ela preenche o e-mail "<email>" e a senha "<senha>" e clica em "Entrar"
    Então a API não é chamada
    E o campo "<campo>" mostra a mensagem de campo obrigatório
    E o e-mail digitado continua no campo

    Exemplos:
      | email           | senha     | campo |
      |                 | Senha@123 | email |
      | ana@exemplo.com |           | senha |
      | "   "           | Senha@123 | email |

  Cenário: HTTP 422 – e-mail sem @
    Quando ela preenche o e-mail "ana.exemplo.com" e uma senha e clica em "Entrar"
    Então o campo e-mail mostra a mensagem de e-mail inválido
    E o texto "ana.exemplo.com" continua no campo

  Esquema do Cenário: HTTP 401 – credenciais inválidas não revelam se a conta existe
    Dado que "ana@exemplo.com" está cadastrada com a senha "Senha@123"
    Quando ela tenta entrar com "<email>" e "<senha>"
    Então a API responde 401 com a mesma mensagem nos dois casos
    E a senha é limpa e o e-mail continua preenchido
    E o log registra a falha sem a senha

    Exemplos:
      | email                 | senha     |
      | ana@exemplo.com       | errada    |
      | naoexiste@exemplo.com | Senha@123 |

  Cenário: HTTP 429 – bloqueio após tentativas seguidas
    Dado que houve 5 falhas para "ana@exemplo.com" nos últimos 15 minutos
    Quando ela tenta entrar com a senha correta
    Então a API responde 429 com "Retry-After" e não confere a senha
    E o botão "Entrar" fica desabilitado com contagem regressiva

  Cenário: HTTP 413 – corpo grande demais
    Quando é enviada uma requisição de login com 1 MB
    Então a resposta é 413 e o hash da senha não é calculado

  Cenário: HTTP 503 – banco fora do ar
    Dado que o banco de dados está indisponível
    Quando ela tenta entrar
    Então a API responde 503 com "Retry-After"
    E o aviso de indisponibilidade aparece, com o e-mail mantido
    E um alerta vai ao plantão se houver mais de 5 falhas em 1 minuto

  Cenário: HTTP 504 – banco lento
    Dado que a consulta de usuário demora mais de 3 segundos
    Quando ela tenta entrar
    Então a API responde 504 e o log registra a duração

  Cenário: HTTP 500 – erro inesperado
    Dado que o serviço de autenticação lança um erro não previsto
    Quando ela tenta entrar
    Então a API responde 500 com um traceId
    E a resposta não traz stack trace nem SQL
    E o log registra o erro completo com o mesmo traceId

  Cenário: rede do cliente – sem conexão ou lenta
    Dado que a conexão está desligada, ou sem resposta em 10 segundos
    Quando ela preenche credenciais válidas e clica em "Entrar"
    Então o aviso correspondente aparece, o e-mail continua no campo e o botão volta a ficar ativo
    E a requisição não é reenviada sozinha

  Cenário: HTTP 499 – aba fechada no meio do login
    Quando ela clica em "Entrar" e fecha o navegador antes da resposta
    Então nenhuma sessão nem token de renovação é gravado

  Cenário: clique duplo no botão
    Quando ela clica duas vezes seguidas em "Entrar"
    Então só uma requisição é enviada

  Cenário: senha nunca aparece em log
    Quando qualquer tentativa de login é feita
    Então nenhum log, métrica ou rastreamento contém a senha ou o token

  Cenário: tempo de resposta igual para conta existente e inexistente
    Quando são feitas 100 tentativas com e-mail existente e senha errada e 100 com e-mail inexistente
    Então a diferença entre as medianas é menor que 50 ms
```

## Segurança e abuso
- **Força bruta na senha de uma conta:** bloqueio por e-mail (5 falhas, 15 min). Teste do cenário HTTP 429.
- **Muitos e-mails com poucas senhas (credential stuffing):** limite de 30 por minuto por IP e alerta de volume.
- **Descobrir quais e-mails têm conta (enumeração):** mesma mensagem e tempo parecido (teste dos 100 pedidos).
- **Bloquear a conta de outra pessoa de propósito:** o bloqueio dura só 15 min, e vale avaliar CAPTCHA (ver Decisões).
- **Senha enorme para travar o hash:** limite de 4 KB no proxy e 128 caracteres na senha.
- **Configuração:** HTTPS obrigatório, `Cache-Control: no-store`, sem detalhe de erro em produção. Senha com Argon2id, token de renovação guardado como hash.
- **Tratamento de exceção seguro (OWASP A10:2025):** se não for possível contar tentativas, nega o login (falha segura) e nunca emite token sem assinatura.

## Qualidade (ISO/IEC 25010:2023)
- **Adequação funcional:** autentica corretamente e leva à página certa.
- **Eficiência de desempenho:** p95 abaixo de 2 s; hash que custe menos de 300 ms.
- **Capacidade de interação** (antes chamada de usabilidade): mensagens claras, foco no campo com erro, tecla Enter envia, leitor de tela anuncia o erro.
- **Confiabilidade:** falhas de banco e rede viram aviso e alerta, sem perder o que foi digitado.
- **Segurança:** sem enumeração, com bloqueio de força bruta e sem senha em log.
- **Manutenibilidade:** regras no service, erros no handler global, um teste por situação de erro.
- **Flexibilidade:** tempo do token, limite de tentativas e timeouts configuráveis por ambiente.
- Compatibilidade e Proteção (safety) não mudam código nesta feature.

## Maturidade
- **Observabilidade:** eventos `auth.login.*` em JSON com traceId; métrica de login por resultado e latência p95.
- **Limite de uso:** 5 por e-mail em 15 min e 30 por IP por minuto.
- **LGPD:** e-mail e IP são dados pessoais; no log, só o hash do e-mail; `login_attempts` guardada por 30 dias.
- **Reversão:** migração da tabela com caminho de volta testado.
- **Auditoria:** registrar login com sucesso (usuário, data, IP, aparelho).
- **Acessibilidade:** WCAG 2.2 nível AA (rótulos, foco, erro lido pelo leitor de tela).
- Feature flag não se aplica: login é pré-requisito do sistema.

## Decisões e dúvidas
| Decisão tomada (ou premissa) | Por quê | Quem confirma |
|---|---|---|
| 5 tentativas e bloqueio de 15 minutos | Equilíbrio entre proteção e incômodo | Produto e segurança |
| A senha é limpa em todo erro; o e-mail fica | Segurança; a planilha pedia manter os dois | Produto |
| Autenticação local, sem provedor externo (SSO) | Não há SSO no código; se houver, entram erros de integração | Arquitetura |
| Conta desativada responde HTTP 401 com a mesma mensagem | Não revelar o estado da conta | Produto |

## Como verificar e quando está pronto
- Comandos: `pytest api/tests -q`, `npm test --prefix web`, `ruff check api`
- Pronto quando: todos os cenários acima existem como teste e passam; cada linha da tabela de erros tem teste; os testes antigos continuam passando; os alertas de banco indisponível, consulta lenta, falha ao gravar tentativa e chave do JWT estão configurados.

## Ordem de implementação sugerida
1. Migração da tabela `login_attempts` e modelo.
2. `auth_service` com conferência de senha e contagem de tentativas, com testes dos erros 401, 429 e 503.
3. Rota `POST /auth/login`, handler de erros e `Cache-Control: no-store`.
4. Tela `Login.tsx`: validação, estados (carregando, erro, bloqueado), timeout de 10 s em `api.ts`.
5. Métricas, alertas e teste de tempo de resposta.

Posso salvar isso em arquivo, gerar os testes ou começar pelo passo 1.
