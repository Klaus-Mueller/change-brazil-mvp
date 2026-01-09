### Modelo de dados (Neo4j)

### Nós

- **`(d:Deputy)`**
  - `id` (int, unique)
  - `nome`
  - `uf`
  - `partido`
  - `foto`

- **`(e:Expense)`** (despesa)
  - `key` (string, unique) — chave sintética para idempotência
  - `deputy_id`
  - `ano`
  - `mes`
  - `tipo`
  - `valor`
  - `documento`
  - `data_documento`
  - `descricao` (string, nullable) — quando disponível na API
  - `url_documento` (string, nullable) — link para o comprovante quando disponível

- **`(ev:Event)`** (agenda)
  - `id` (int, unique)
  - `data_inicio` (string) — mapeado de `dataHoraInicio`
  - `data_fim` (string) — mapeado de `dataHoraFim`
  - `ano` (int, nullable) — derivado de `data_inicio` (para joins por período)
  - `mes` (int, nullable) — derivado de `data_inicio` (para joins por período)
  - `descricao` (string, nullable)
  - `situacao` (string, nullable)
  - `descricao_tipo` (string, nullable) — mapeado de `descricaoTipo`
  - `local_externo` (string, nullable)
  - `url_registro` (string, nullable)

- **`(s:Supplier)`**
  - `id` (string, unique) — CNPJ/CPF quando disponível (`doc:...`); senão `name:...`
  - `nome`

### Relações

- `(d)-[:MADE_EXPENSE]->(e)`
- `(e)-[:PAID_TO]->(s)`
- `(d)-[:PARTICIPATED_IN]->(ev)`

### Constraints/Índices criados (MVP)

Criados por `Neo4jStore.init_schema()`:

- `Deputy.id` unique
- `Supplier.id` unique
- `Expense.key` unique
- `Event.id` unique
- índices em `Expense.deputy_id`, `Expense.tipo`, `Expense.(ano, mes)`
- índice em `Event.(ano, mes)`

### Observação importante (idempotência)

`Expense.key` é calculada como uma concatenação de campos relevantes (deputy_id, ano, mes, tipo, supplier_id, valor, documento, data_documento).
Isso permite re-executar a ingestão sem duplicar registros, assumindo que a chave represente o “mesmo evento”.


