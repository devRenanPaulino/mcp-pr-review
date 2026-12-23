# Segurança

## OWASP Top 10:2025
Para cada item, diga se a feature está exposta e a ação concreta.

| ID | Risco | Perguntas para a feature |
|---|---|---|
| A01 | Broken Access Control (inclui SSRF) | Usuário acessa recurso de outro trocando o ID (IDOR)? Checagem está no back? Recebe URL do usuário e faz requisição? |
| A02 | Security Misconfiguration | CORS, headers de segurança, debug ligado, mensagens de erro detalhadas em produção? |
| A03 | Software Supply Chain Failures | Nova dependência? Versão fixada, mantida, sem vulnerabilidade conhecida? |
| A04 | Cryptographic Failures | Dado sensível em trânsito e em repouso está cifrado? Senha com hash forte (Argon2id, bcrypt)? |
| A05 | Injection | SQL, NoSQL, comando, LDAP, template, XSS. Consultas parametrizadas? Saída escapada? |
| A06 | Insecure Design | Existe limite de negócio (quantidade, valor) e caso de abuso pensado? |
| A07 | Authentication Failures | Força bruta, credential stuffing, sessão longa demais, MFA, recuperação de senha segura? |
| A08 | Software or Data Integrity Failures | Desserialização insegura, webhook sem assinatura, atualização sem verificação? |
| A09 | Security Logging & Alerting Failures | Eventos de segurança (login falho, acesso negado) são logados e geram alerta? |
| A10 | Mishandling of Exceptional Conditions | Erro deixa o sistema em estado inseguro? Fail-open? Vaza detalhe? Recurso fica preso? |

Fonte: https://owasp.org/Top10/2025/

## OWASP ASVS 5.0
Use o ASVS para requisitos verificáveis. Nível 1 para todo sistema, nível 2 para quem tem dado pessoal
ou financeiro. Cite os capítulos relevantes no documento, por exemplo: validação e codificação,
autenticação, gestão de sessão, autorização, tratamento de erros e logs, proteção de dados, API e web service,
upload de arquivos. Fonte: https://owasp.org/www-project-application-security-verification-standard/

## Casos de abuso (pense como atacante)
- Repetir a requisição muitas vezes (força bruta, scraping, custo).
- Trocar IDs na URL ou no corpo para ver ou alterar dado de outro.
- Enviar campos extras no corpo (mass assignment: `"role": "admin"`).
- Mandar valores no limite: negativo, zero, enorme, lista com 1 milhão de itens, string de 10 MB.
- Reenviar uma operação já concluída (replay), em paralelo (race condition em saldo, cupom, estoque).
- Usar a feature para atacar terceiros (envio de e-mail/SMS em massa, SSRF).
- Explorar a mensagem de erro para descobrir se e-mail existe (enumeração).
- Fazer upload de arquivo malicioso (script, zip bomb, imagem com payload).

## Checklist de autorização
- [ ] Toda rota tem regra explícita, sem depender de esconder botão no front.
- [ ] Checagem por papel E por dono do recurso.
- [ ] Listagens filtram pelo tenant ou dono no banco, não depois.
- [ ] Erro na checagem nega o acesso (fail-closed).
- [ ] Ações sensíveis pedem reautenticação ou confirmação.
- [ ] Tentativas negadas são logadas.
