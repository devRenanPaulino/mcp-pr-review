# Catálogo de status HTTP

Consulta para escolher os códigos. Na resposta, liste só os que a feature de fato produz ou consome,
sem linhas "não se aplica". A coluna "Não se aplica quando" ajuda a decidir o que deixar de fora.

| Código | Nome | Aplica quando | Não se aplica quando (justificativa típica) | Pilar ISO típico |
|---|---|---|---|---|
| 200 | OK | Leitura ou ação com corpo de resposta. | A rota só cria (201) ou não devolve corpo (204). | Adequação funcional |
| 201 | Created | Cria recurso; devolver `Location`. | A operação só lê ou valida, não cria registro. | Adequação funcional |
| 202 | Accepted | Processamento assíncrono (fila, job). | Tudo termina dentro da requisição. | Eficiência de desempenho |
| 204 | No Content | Exclusão ou atualização sem corpo. | O cliente precisa de dados na resposta (ex.: token). | Adequação funcional |
| 301/302/303/307/308 | Redirecionamentos | Fluxo web com redirect (pós-login, OAuth). | API JSON pura, o front decide a navegação. | Capacidade de interação |
| 304 | Not Modified | Cache com ETag / If-None-Match. | Recurso não é cacheável (dados sensíveis, sempre mudam). | Eficiência de desempenho |
| 400 | Bad Request | Corpo malformado, campo obrigatório ausente. | — (quase sempre se aplica se há entrada) | Capacidade de interação |
| 401 | Unauthorized | Sem credencial ou credencial inválida/expirada. | Rota pública sem identificação. | Segurança |
| 403 | Forbidden | Usuário identificado sem permissão para a ação. | O sistema ainda não sabe quem é o usuário (ex.: login). | Segurança |
| 404 | Not Found | Recurso por ID não existe, ou existe mas é de outro usuário (não revelar). | A rota não recebe identificador de recurso. | Segurança |
| 405 | Method Not Allowed | Método errado na rota. | Normalmente tratado pelo framework; citar se há teste. | Segurança |
| 408 | Request Timeout | Cliente lento, rede instável no envio. | Raro em API atrás de proxy; ver 504 e timeout do cliente. | Confiabilidade |
| 409 | Conflict | Duplicidade, versão desatualizada, estado não permite. | Operação só de leitura. | Adequação funcional |
| 410 | Gone | Recurso removido de forma permanente (link expirado). | Recursos não expiram. | Adequação funcional |
| 412 | Precondition Failed | If-Match com versão (controle otimista). | Sem controle de versão. | Confiabilidade |
| 413 | Content Too Large | Upload ou corpo acima do limite. | Entrada pequena e de tamanho fixo. | Segurança |
| 415 | Unsupported Media Type | Content-Type errado, upload de tipo não permitido. | Só JSON e framework já rejeita. | Segurança |
| 422 | Unprocessable Content | Formato válido mas regra violada (e-mail sem @, data no passado). | Validação única em 400 por convenção do projeto (dizer qual). | Capacidade de interação |
| 423 | Locked | Recurso bloqueado (conta bloqueada, edição em andamento). | Sem bloqueio no domínio. | Segurança |
| 429 | Too Many Requests | Rate limit ou tentativas excessivas; devolver `Retry-After`. | — (avaliar sempre em rota pública ou cara) | Segurança |
| 499 | Client Closed Request (nginx) | Cliente desiste no meio; servidor deve abortar sem efeito colateral. | Operação rápida e sem efeito parcial. | Eficiência de desempenho |
| 500 | Internal Server Error | Falha inesperada; mensagem genérica, log com traceId, alerta. | — (sempre se aplica) | Confiabilidade |
| 502 | Bad Gateway | Dependência externa respondeu inválido. | Não há dependência externa no fluxo. | Confiabilidade |
| 503 | Service Unavailable | Manutenção, sobrecarga, circuit breaker aberto; `Retry-After`. | — (avaliar sempre) | Confiabilidade |
| 504 | Gateway Timeout | Dependência ou banco não respondeu a tempo. | Sem dependência lenta no caminho. | Confiabilidade |

## Regras
- 401 x 403: 401 = não sei quem você é; 403 = sei quem é, mas não pode.
- Recurso de outro usuário: prefira 404 a 403 para não confirmar que existe.
- 400 x 422: siga a convenção do projeto; se não houver, 400 para formato e 422 para regra.
- Toda resposta de erro segue o contrato do projeto (de preferência RFC 9457 Problem Details) e traz um `traceId`.
