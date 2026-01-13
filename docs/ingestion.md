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

### Segurança (restrição de ingestão)

Os endpoints de ingestão podem ser **restritos por chave** (para que só você consiga executar):

- Configure a variável de ambiente no servidor: `INGEST_API_KEY`
- Envie a chave no header:
  - `X-Ingest-Key: <sua-chave>` (recomendado)
  - ou `Authorization: Bearer <sua-chave>`

Exemplo (cURL):

```bash
curl -X POST "http://localhost:8000/deputados/ingest-all?ano=2025" \
  -H "X-Ingest-Key: $INGEST_API_KEY"
```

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

### Como acompanhar o progresso (tracking)

Este endpoint é **síncrono**: a chamada fica “presa” até terminar. Para acompanhar durante a execução, você tem 3 opções:

#### 1) Logs do servidor (stdout)

Rode o backend com log-level `info`:

```bash
uvicorn change_brazil_mvp.api:app --reload --host 0.0.0.0 --port 8000 --log-level info
```

Durante a ingestão em massa, o backend imprime logs do tipo:
- `bulk ingest start: ...`
- `bulk ingest progress: processed=... succeeded=... failed=...`
- `bulk ingest done: ...`

Por padrão, o progresso é logado a cada **25** deputados (configurável via `progress_every`).

#### 2) Persistir snapshots de progresso em arquivo (recomendado se você não quer depender de stdout)

Você pode pedir para o endpoint atualizar um arquivo JSON com o status atual:

`POST /deputados/ingest-all?ano=2025&progress_path=./ingestion-progress.json&progress_every=25`

E acompanhar com:

```bash
watch -n 2 'cat ingestion-progress.json'
```

ou:

```bash
tail -f ingestion-progress.json
```

O arquivo é sobrescrito a cada atualização (sempre contém o “último status”).

#### 3) Ver o resumo final (resposta HTTP)

Ao final, a resposta já inclui:
- `processed`, `succeeded`, `failed`
- `rows_upserted_total` (despesas)
- `event_rows_upserted_total` (eventos, se habilitado)
- `duration_s`

Se você quiser detalhes por deputado (pode ficar grande), use `include_details=true`.

### Paginação e robustez

Para `/despesas`, a paginação segue `links` retornados pela API (`next/last`).

Caso a API aponte um `next` “quebrado” (página que retorna `HTTP 400`) antes de chegar no `last`,
o iterador **pula para `pagina+1`** até alcançar o `last`.

Para `/eventos`, a paginação segue `links` retornados pela API (`next`).


