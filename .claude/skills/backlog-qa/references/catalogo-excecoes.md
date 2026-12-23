# Catálogo de exceções e tratamento esperado

Use na seção 7. Primeiro descubra a stack no código, depois percorra as camadas abaixo e escreva uma linha
ERR para cada falha que a feature pode sofrer. O nome da exceção deve ser o da biblioteca que o projeto usa.

## Princípios (valem para qualquer stack)

1. **Capture o específico, no lugar certo.** Erro de banco se traduz na camada de dados ou de serviço;
   erro de regra vira exceção de domínio; o handler global só converte para HTTP e loga.
2. **Não engula erro.** `catch` vazio, `except: pass` ou só `print` são proibidos.
3. **Não vaze detalhe.** Usuário recebe mensagem amigável e um `traceId`; o log recebe o detalhe.
4. **Toda chamada externa tem timeout explícito.** Padrão de biblioteca costuma ser infinito ou longo demais.
5. **Retry só para erro transitório** (timeout, 502, 503, 504, 429, conexão recusada) **e operação idempotente**,
   com backoff exponencial e jitter, número máximo de tentativas e respeito ao `Retry-After`.
6. **Escrita com várias etapas** usa transação; se envolve serviço externo, usa compensação ou outbox.
7. **Cancelamento não é erro.** Repasse `CancellationException`, `asyncio.CancelledError`, `OperationCanceledException`.
8. **Falha em fechar recurso** (arquivo, conexão, stream) é tratada com `finally`, `with`, `using` ou `use`.
9. **Erro fail-closed:** em dúvida na autorização, negue. Uma falha ao checar permissão nunca libera acesso
   (OWASP A10:2025, Mishandling of Exceptional Conditions).

## Camadas e falhas típicas

| Camada | Falhas a considerar | Tratamento usual | HTTP típico |
|---|---|---|---|
| Entrada | JSON malformado, campo ausente, tipo errado, valor fora da faixa | Validar na borda, listar todos os campos inválidos de uma vez | 400 / 422 |
| Autenticação | Token ausente, expirado, assinatura inválida, revogado | Não logar o token; pedir novo login ou renovar | 401 |
| Autorização | Papel insuficiente, recurso de outro dono | Negar, logar tentativa (nível WARN) | 403 / 404 |
| Regra de negócio | Estado não permite (pedido já pago), limite excedido | Exceção de domínio com código interno | 409 / 422 |
| Banco | Unique violado, FK, deadlock, timeout, conexão esgotada, versão desatualizada | Unique → 409; deadlock → retry curto; pool esgotado → 503 e alerta | 409 / 503 / 500 |
| Chamada externa | Timeout, conexão recusada, DNS, TLS, 4xx, 5xx, 429, corpo inesperado | Timeout + retry limitado + circuit breaker; corpo inválido → 502 | 502 / 503 / 504 |
| Fila / job | Mensagem duplicada, malformada, fora de ordem, falha no meio | Idempotência por chave, DLQ, reprocesso | — |
| Arquivo | Não existe, sem permissão, disco cheio, tamanho, tipo errado | Validar antes; limpar arquivo parcial | 413 / 415 / 500 |
| Concorrência | Duplo clique, duas abas, edição simultânea | Chave de idempotência, lock otimista | 409 / 412 |
| Cliente (front / app) | Sem rede, timeout, resposta 5xx, sessão expirada, app em segundo plano | Mensagem clara, manter dados digitados, permitir tentar de novo | — |

## Por stack

### Python (FastAPI, Django, Flask)
| Situação | Exceção | Observação |
|---|---|---|
| Validação | `pydantic.ValidationError`, `fastapi.exceptions.RequestValidationError`, `django.core.exceptions.ValidationError` | FastAPI responde 422 por padrão; ajuste ao contrato do projeto. |
| Unique / FK | `sqlalchemy.exc.IntegrityError`, `django.db.IntegrityError` | Fazer `rollback()` da sessão antes de seguir. |
| Banco fora / timeout | `sqlalchemy.exc.OperationalError`, `sqlalchemy.exc.TimeoutError` (pool) | 503 + alerta. |
| Não encontrado | `sqlalchemy.exc.NoResultFound`, `Model.DoesNotExist` | 404. |
| Lock otimista | `sqlalchemy.orm.exc.StaleDataError` | 409 / 412. |
| HTTP externo | `httpx.TimeoutException`, `httpx.ConnectError`, `httpx.HTTPStatusError`; `requests.Timeout`, `requests.ConnectionError`, `requests.HTTPError` | `requests` não tem timeout padrão: sempre passar `timeout=`. |
| JSON | `json.JSONDecodeError` | Corpo externo inválido → 502. |
| Async | `TimeoutError` (asyncio), `asyncio.CancelledError` | Nunca engolir `CancelledError`. |
| Arquivo | `FileNotFoundError`, `PermissionError`, `OSError` (disco cheio) | |

### Java / Kotlin (Spring)
| Situação | Exceção | Observação |
|---|---|---|
| Validação | `MethodArgumentNotValidException`, `ConstraintViolationException`, `HttpMessageNotReadableException` | Tratar em `@RestControllerAdvice`. |
| Unique / FK | `DataIntegrityViolationException` | 409. |
| Lock otimista | `OptimisticLockingFailureException` | 409. |
| Não encontrado | `EmptyResultDataAccessException`, `EntityNotFoundException`, `NoSuchElementException` (Optional.get) | Prefira `orElseThrow` com exceção de domínio. |
| Banco fora / timeout | `CannotGetJdbcConnectionException`, `QueryTimeoutException`, `TransientDataAccessException` | 503 / 504. |
| HTTP externo | `ResourceAccessException` (RestTemplate / RestClient, inclui timeout), `HttpClientErrorException`, `HttpServerErrorException`, `WebClientRequestException`, `WebClientResponseException`, `SocketTimeoutException` | Configurar connect e read timeout. |
| Segurança | `AuthenticationException`, `AccessDeniedException` | 401 / 403. |
| Upload | `MaxUploadSizeExceededException` | 413. |
| JSON | `JsonProcessingException` | |

### .NET (ASP.NET Core, EF Core)
| Situação | Exceção | Observação |
|---|---|---|
| Validação | `ValidationException` (FluentValidation), ModelState inválido | 400 com `ValidationProblemDetails`. |
| Banco | `DbUpdateException` (inner `SqlException` 2627/2601 = unique), `DbUpdateConcurrencyException` | 409. |
| HTTP externo | `HttpRequestException`, `TaskCanceledException` (timeout do HttpClient) | Diferenciar timeout de cancelamento do usuário pelo `CancellationToken`. |
| Cancelamento | `OperationCanceledException` | Não logar como erro. |
| JSON | `JsonException` | |
| Acesso | `UnauthorizedAccessException` | |

### Node.js / TypeScript
| Situação | Exceção / código | Observação |
|---|---|---|
| Validação | `ZodError`, erros do class-validator | |
| JSON | `SyntaxError` em `JSON.parse` | |
| HTTP externo (fetch) | `TypeError` (falha de rede), `DOMException` `TimeoutError` / `AbortError` com `AbortSignal.timeout()` | fetch não tem timeout padrão. fetch não lança em 4xx/5xx: checar `res.ok`. |
| HTTP externo (axios) | `AxiosError` com `code` `ECONNABORTED`, `ETIMEDOUT`, `ECONNREFUSED`, `ENOTFOUND`, ou `error.response.status` | |
| Prisma | `P2002` (unique), `P2025` (não encontrado), `P2034` (conflito de transação) | |
| Postgres (pg) | `code` `23505` (unique), `23503` (FK), `40001` (serialização), `57014` (timeout) | |
| Processo | `unhandledRejection`, `uncaughtException` | Logar e encerrar de forma controlada. |

### Android (Kotlin)
| Situação | Exceção | Observação |
|---|---|---|
| Sem rede / DNS | `UnknownHostException`, `ConnectException` | Mensagem "Sem conexão". |
| Timeout | `SocketTimeoutException` | |
| TLS | `SSLHandshakeException` | Pode ser data/hora do aparelho errada. |
| HTTP (Retrofit) | `retrofit2.HttpException` (código em `code()`) | |
| JSON | `kotlinx.serialization.SerializationException`, `com.squareup.moshi.JsonDataException` | |
| Banco local (Room) | `SQLiteConstraintException` | |
| Coroutines | `CancellationException` | Sempre relançar. |
| Permissão | `SecurityException` | Permissão revogada em tempo de uso. |

### iOS (Swift)
| Situação | Exceção | Observação |
|---|---|---|
| Rede | `URLError` `.notConnectedToInternet`, `.timedOut`, `.networkConnectionLost`, `.cannotFindHost` | |
| Cancelamento | `URLError.cancelled`, `CancellationError` | Não mostrar erro. |
| HTTP | Nenhuma exceção: checar `HTTPURLResponse.statusCode` | Erro clássico: tratar 4xx/5xx como sucesso. |
| JSON | `DecodingError` (`keyNotFound`, `typeMismatch`, `dataCorrupted`) | |

### Flutter (Dart)
| Situação | Exceção | Observação |
|---|---|---|
| Rede | `SocketException`, `ClientException` (package:http) | |
| Timeout | `TimeoutException` | Usar `.timeout()` no Future. |
| Dio | `DioException` com `type` `connectionTimeout`, `receiveTimeout`, `badResponse`, `connectionError`, `cancel` | |
| JSON | `FormatException`, `TypeError` no cast | |
| Plugin nativo | `PlatformException` | |

## Mensagens ao usuário: boas práticas
- Diga o que aconteceu e o que fazer: "Não conseguimos salvar agora. Verifique sua conexão e tente de novo."
- Não culpe o usuário, não mostre código técnico, mostre o `traceId` só em erro 5xx ("Código: abc123").
- Mantenha o que ele digitou. Destaque o campo com problema.
- Para login e recuperação de senha, não revele se a conta existe.
