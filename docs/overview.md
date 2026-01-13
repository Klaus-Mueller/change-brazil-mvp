### Visão geral do projeto

O `change-brazil-mvp` é um MVP de **ETL/Backend em Python** com **Neo4j** para armazenamento/análise e duas interfaces:

- **CLI (Typer)**: comandos que imprimem JSON.
- **API HTTP (FastAPI)**: endpoints para buscar, ingerir e gerar relatórios.

### Escopo de dados (fonte oficial)

Somente a API de Dados Abertos da Câmara dos Deputados (Câmara API v2).

Endpoints usados no MVP:

- `GET /deputados`
- `GET /deputados/{id}`
- `GET /deputados/{id}/despesas` (com `ano` obrigatório na ingestão)
- `GET /deputados/{id}/eventos` (com `ano` obrigatório na ingestão de agenda)
- `GET /eventos/{id}` (disponível no client; opcional no MVP)

### O que já funciona hoje

- **Busca de deputados** por nome (via API oficial).
- **Visão geral (global ou por UF)**:
  - KPIs globais do período (total, nº de registros, nº de deputados com despesas)
  - Top gastadores/menos gastadores
  - Top fornecedores (global ou por UF)
- **Ingestão**:
  - Por deputado (`deputy_id`) e ano (`ano` obrigatório), com filtro opcional de `mes`.
  - Em massa (todos os deputados), para popular a base no Neo4j.
  - Opcionalmente, também pode ingerir **agenda (eventos)** do deputado no mesmo ano (`ingest_events=true`).
  - Também suporta modo **events-only**: `ingest_expenses=false&ingest_events=true`.
- **Paginação robusta** para `/despesas`:
  - segue `links` (`next/last`)
  - se a API retornar uma página “quebrada” com `HTTP 400` antes de chegar no `last`, pula para `pagina+1` até o fim.
- **Paginação** para `/eventos`:
  - segue `links` (`next`) retornados pela API
  - tenta filtrar por ano via janela de datas (`dataInicio`/`dataFim`) e faz fallback se a API rejeitar parâmetros.
- **Relatório (JSON)** com indicadores quantitativos e explicáveis:
  - total no período
  - agregações por fornecedor e por tipo
  - concentração (Top N fornecedores)
  - fornecedores recorrentes
- **Auditoria (drilldown) por fornecedor**:
  - a UI permite clicar em um fornecedor no dashboard do deputado
  - abre uma página que lista despesas e mostra o link `url_documento` (quando disponível) para auditoria manual


