# Classificação de features

Marque todos os tipos que a feature tem. As matrizes exigidas somam.
Tratamento de erros e cenários Gherkin valem para todos. ISO, segurança e maturidade entram só com o que muda código, erro ou teste.

| Tipo | Sinais na descrição ou no código | Matrizes de apoio principais | Matrizes de apoio recomendadas |
|---|---|---|---|
| Tela web / formulário | "tela", "página", "formulário", componentes React/Angular/Vue | Status HTTP, Validação de campos, Estados de tela | Permissões, Dados e concorrência |
| API REST / GraphQL | "endpoint", "rota", controllers, routers | Status HTTP, Validação de campos, Permissões | Dados e concorrência |
| App mobile | Android, iOS, Flutter, React Native, Kotlin, Swift | Status HTTP, Validação de campos, Estados de tela, Mobile | Permissões, Dados e concorrência |
| Motor / pipeline / job / fila | "processar", "importar", "agendado", workers, consumers, cron | Motor, pipeline, job ou fila | Integração externa, Dados e concorrência |
| Integração externa | "consultar o parceiro", "gateway", "webhook", SDK de terceiro | Integração externa, Status HTTP | Motor, pipeline, job ou fila |
| Autenticação / conta | login, cadastro, senha, token, MFA, sessão | Status HTTP, Validação de campos, Estados de tela | Permissões |
| Relatório / consulta / exportação | "relatório", "exportar", "filtro", "listagem" | Status HTTP, Permissões | Motor, pipeline, job ou fila (se gerado em lote) |
| Pagamento / financeiro | valor, cobrança, saldo, estorno | Status HTTP, Validação de campos, Permissões, Integração externa, Dados e concorrência | Motor, pipeline, job ou fila |
| Upload / arquivo | "anexar", "importar planilha", "foto" | Status HTTP, Validação de campos, Motor, pipeline, job ou fila | Estados de tela, Mobile |
| Ferramenta de IA / MCP / agente | tools MCP, prompts, LLM | Status HTTP (se houver HTTP), Validação de campos (parâmetros), Integração externa | Motor, pipeline, job ou fila |

## Dicas por tipo

- **Autenticação**: mensagem igual para usuário inexistente e senha errada, bloqueio progressivo,
  não logar senha, expiração e renovação de token, logout em todos os dispositivos.
- **Pagamento**: chave de idempotência obrigatória, valores em centavos (inteiro), conciliação,
  estorno parcial, webhook duplicado.
- **Upload**: tipo real do arquivo (não só extensão), tamanho máximo, antivírus, nome com caracteres
  estranhos, arquivo vazio, upload interrompido.
- **Relatório**: limite de linhas, paginação, fuso horário dos filtros, exportação assíncrona se pesada,
  vazamento de dados de outro cliente.
- **IA / MCP**: parâmetros inválidos vindos do modelo, prompt injection pelos dados lidos,
  limites de tamanho de resposta, token de API expirado, custo por chamada.
