### Ingestão (ETL)

### Fonte oficial (Câmara API)

O MVP usa a API de Dados Abertos da Câmara:

- Listagem de deputados: `GET /deputados`
  - Exemplo: `https://dadosabertos.camara.leg.br/api/v2/deputados?pagina=1`
- Detalhe do deputado: `GET /deputados/{id}`
- Despesas: `GET /deputados/{id}/despesas`
  - Para ingestão, **`ano` é obrigatório**.
  - Recomendado: `ordem=ASC&ordenarPor=ano`
- Agenda (eventos): `GET /deputados/{id}/eventos`
  - Para ingestão, **`ano` é obrigatório** (ingestão ano-a-ano).
  - O client tenta filtrar por janela de datas: `dataInicio=YYYY-01-01&dataFim=YYYY-12-31`
    - se a API retornar `HTTP 400` (parâmetros inválidos), faz fallback sem filtros e filtra localmente.

### Ingestão de 1 deputado

Fluxo (alto nível):

- busca perfil do deputado
- percorre despesas do ano (e opcionalmente mês)
- transforma em `Expense` + `Supplier`
- faz upsert em batches (`chunk_size`) no Neo4j

Opcional (agenda):

- se `ingest_events=true`, também percorre eventos do deputado no ano
- transforma em `Event`
- faz upsert em batches (`chunk_size`) no Neo4j

### Ingestão em massa (todos os deputados)

Endpoint: `POST /deputados/ingest-all?ano=YYYY`

Fluxo:

- lista deputados (começando em `pagina=1`)
- para cada deputado:
  - busca perfil
  - itera despesas do ano
  - opcionalmente, itera eventos do ano (se `ingest_events=true`)
  - upsert no Neo4j
- retorna resumo (processados/sucesso/falha/rows_upserted_total/event_rows_upserted_total/duração)

### Paginação e robustez

Para `/despesas`, a paginação segue `links` retornados pela API (`next/last`).

Caso a API aponte um `next` “quebrado” (página que retorna `HTTP 400`) antes de chegar no `last`,
o iterador **pula para `pagina+1`** até alcançar o `last`.

Para `/eventos`, a paginação segue `links` retornados pela API (`next`).


