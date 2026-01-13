### API HTTP (FastAPI)

### Como rodar

O app ASGI está em `change_brazil_mvp.api:app`.

Comando:

```bash
uvicorn change_brazil_mvp.api:app --reload --host 0.0.0.0 --port 8000
```

### Documentação automática

- **Swagger UI**: `GET /docs`
- **OpenAPI JSON**: `GET /openapi.json`
- **Redoc**: `GET /redoc`

### Endpoints principais (MVP)

- **Saúde**
  - `GET /health`

- **Visão geral (global)**
  - `GET /overview?ano=2025&mes=...&uf=SP`
    - retorna KPIs globais + top gastadores/menos gastadores + top fornecedores
    - `uf` é opcional (2 letras). Quando informado, filtra por **UF do deputado**.

- **Posts (texto pronto, sem IA)**
  - `GET /posts/top-deputies?ano=2025&mes=...&uf=SP&limit=10`
    - gera um texto pronto para publicar (Top N deputados por total gasto) + links de auditoria
    - `uf` é opcional (2 letras). Quando informado, filtra por **UF do deputado**.

- **Rankings**
  - `GET /rankings/top-suppliers?ano=2025&mes=...&uf=SP&limit=10`
    - Top N fornecedores por total recebido no período
    - `uf` é opcional (2 letras). Quando informado, filtra por **UF do deputado**.

- **Deputados**
  - `GET /deputados/search?nome=...&limit=15`
  - `GET /deputados/{id}`

- **Fornecedores (auditoria)**
  - `GET /suppliers/{supplier_id}/expenses?deputy_id=...&ano=...&mes=...&uf=SP&limit=200&skip=0`
    - lista despesas pagas ao fornecedor, incluindo `url_documento` (quando disponível) para auditoria
    - `deputy_id` é opcional (quando passado, filtra por deputado)
    - `uf` é opcional (2 letras). Quando informado (e `deputy_id` não estiver setado), filtra por **UF do deputado**.

- **Ingestão**
  - **(protegido por chave)** `POST /deputados/{id}/ingest?ano=2025&mes=...&chunk_size=500&profile=false&ingest_expenses=true&ingest_events=false`
    - **somente eventos (agenda)**: `...&ingest_expenses=false&ingest_events=true`
  - **(protegido por chave)** `POST /deputados/ingest-all?ano=2025&mes=...&chunk_size=500&limit=...&skip=0&continue_on_error=true&include_details=false&ingest_expenses=true&ingest_events=false`
    - **somente eventos (agenda)**: `...&ingest_expenses=false&ingest_events=true`

Autenticação (ingestão):
- Configure `INGEST_API_KEY` no servidor.
- Envie a chave via header:
  - `X-Ingest-Key: <sua-chave>` (recomendado)
  - ou `Authorization: Bearer <sua-chave>`

- **Relatório**
  - `GET /deputados/{id}/report?ano=...&mes=...`

### Notas operacionais

- `POST /deputados/ingest-all` é **síncrono** e pode levar bastante tempo (ideal virar job/background futuramente).
- O log do backend imprime progresso a cada 25 deputados processados na ingestão em massa.

