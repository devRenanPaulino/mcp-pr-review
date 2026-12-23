# Matrizes de apoio

Use só as matrizes que os casos de uso reais da feature pedem (veja `references/classificacao-features.md`).
Elas servem para pensar e viram tabelas na resposta quando mudam código, erro ou teste.

Regras:
- **Não liste o que não se aplica.** Se uma linha seria "Não", deixe de fora.
- Sem IDs tipo CT-01 ou ERR-04. Para ligar uma linha a um cenário, use o nome da situação e o protocolo
  (ex.: "HTTP 409 – e-mail já cadastrado").
- Cada linha que fica traz o comportamento esperado concreto, com a mensagem exata quando houver.

---

## Status HTTP (por endpoint ou tela)
Só os códigos que a feature produz ou consome (veja `references/catalogo-http.md`).

| Código | Situação | Resultado ou mensagem | Pilar ISO 25010 |
|---|---|---|---|
| 200 | Credenciais válidas | token e tempo de expiração | Adequação funcional |
| 401 | Senha errada ou conta inexistente | "E-mail ou senha inválidos." | Segurança |

---

## Validação de campos (por formulário ou payload)

| Campo | Tipo | Obrigatório | Regras (tamanho, formato, faixa) | Normalização | Exemplo inválido | Mensagem | Validado em |
|---|---|---|---|---|---|---|---|
| email | texto | Sim | formato de e-mail, até 254 caracteres | trim, minúsculas | `renan.gmail.com` | "Informe um e-mail válido." | front e back |

Para cada campo pense em: vazio, só espaços, tamanho mínimo e máximo, caracteres especiais, emoji,
HTML ou script, SQL, número negativo, zero, data no passado e no futuro, fuso horário, decimais e separador,
duplicado, valor fora da lista permitida.

---

## Permissões (quem pode o quê)

| Ação | Quem pode | Quem não pode | Resposta quando negado |
|---|---|---|---|
| Editar pedido | dono do pedido e administrador | outro usuário, anônimo | HTTP 404 (não revela que existe) para outro usuário; HTTP 401 para anônimo |

---

## Estados de tela (por tela ou componente)
Pense em cada estado e descreva só os que existem na feature: carregando, vazio, sucesso, erro de validação,
erro do servidor, sem conexão, resultado parcial, sem permissão, enviando (botão desabilitado para evitar clique
duplo) e sessão expirada no meio da ação. Para cada um: o que a pessoa vê e o que pode fazer.

---

## Mobile
Pense em: rede (sem internet ao abrir, cai durante o envio, lenta, troca de Wi-Fi para dados), uso offline e
sincronização com conflito, interrupções (ligação, app em segundo plano, sistema mata o app, bateria fraca),
dispositivo (rotação, telas pequenas e grandes, versão mínima do Android e do iOS), permissões do sistema negadas
ou revogadas (câmera, localização, notificação), acessibilidade (TalkBack, VoiceOver, fonte grande, contraste, modo
escuro), pouco espaço livre, versão antiga do app contra API nova e abertura por notificação ou link sem estar logado.
Escreva só as situações que a feature de fato enfrenta, com o comportamento esperado.

---

## Motor, pipeline, job ou fila
Pense em: processar a mesma mensagem duas vezes (idempotência: repetir não duplica efeito), ordem das mensagens,
falha no meio (metade processou), retry com espera crescente, fila de mensagens com falha (dead letter),
reprocessamento manual, timeout por etapa, limite de volume (lote, tamanho de arquivo, memória), duas execuções ao mesmo
tempo, agendamento (fuso, horário de verão, execução perdida), entrada malformada, dependência fora do ar e
monitoramento (fila parada ou atrasada). Para cada uma que vale: comportamento esperado e como testar.

---

## Integração externa
Pense em: resposta correta, timeout, erro 4xx do parceiro, erro 5xx do parceiro, 429 (respeitar `Retry-After`),
resposta em formato inesperado, credencial expirada, parceiro fora do ar por horas (circuit breaker ou fila) e
webhook duplicado ou fora de ordem. Para cada uma que vale: timeout, retry e a mensagem ao usuário.

---

## Dados e concorrência
Pense em: dois usuários editando o mesmo registro, clique duplo ou reenvio do formulário, registro apagado enquanto
outro edita, violação de unique, migração com dados já existentes e paginação com dados mudando.
Para cada uma que vale: o mecanismo (lock, versão do registro, unique) e o resultado para a pessoa.
