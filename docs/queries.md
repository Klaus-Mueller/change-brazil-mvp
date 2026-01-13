### Queries disponíveis hoje (Neo4j) e usos

As queries “do produto” hoje estão implementadas em `src/change_brazil_mvp/queries.py` e são usadas pelo endpoint/CLI de `report`.

### 0) Visão geral (global)

- **`overview_totals(ano?, mes?, uf?)`**
  - **Retorna**: `{total, expense_records, deputies}`
  - **Usos**:
    - KPIs globais na página inicial (Visão geral)
  - **Nota**:
    - `uf` é opcional (2 letras). Quando informado, filtra por **UF do deputado**.

- **`top_deputies_by_total(ano?, mes?, uf?, limit, ascending, min_total)`**
  - **Retorna**: lista de `{deputy_id, deputy_nome, partido, uf, foto, total, expense_records}`
  - **Usos**:
    - “Top gastadores” e “Top menos gastadores” na Visão geral
    - Geração de posts (texto pronto) via endpoint `/posts/top-deputies`
  - **Nota**:
    - `uf` é opcional (2 letras). Quando informado, filtra por **UF do deputado**.

- **`top_suppliers_global(ano?, mes?, uf?, limit)`**
  - **Retorna**: lista de `{supplier_id, supplier_nome, total, expense_records, deputies}`
  - **Usos**:
    - “Top fornecedores” na Visão geral (global ou por UF)
    - Ranking de fornecedores via endpoint `/rankings/top-suppliers`
  - **Nota**:
    - `uf` é opcional (2 letras). Quando informado, filtra por **UF do deputado**.

### 1) Perfil do deputado

- **`fetch_deputy_profile(deputy_id)`**
  - **Retorna**: `{id, nome, uf, partido, foto}`
  - **Usos**:
    - Card/cabeçalho do dashboard do deputado
    - Validar se o deputado já existe no Neo4j (se não existir, precisa rodar ingest)

### 2) Totais do deputado no período

- **`totals_for_deputy(deputy_id, ano?, mes?)`**
  - **Retorna**: total gasto + quantidade de registros
  - **Usos**:
    - KPI “Total no período”
    - KPI “Nº de despesas”

### 3) Agregação por fornecedor (deputado)

- **`by_supplier_for_deputy(deputy_id, ano?, mes?, limit)`**
  - **Retorna**: fornecedores ordenados por total (e contagem)
  - **Usos**:
    - Top fornecedores (gráfico/tabela)
    - Drilldown para explicar concentração

### 4) Agregação por tipo (deputado)

- **`by_type_for_deputy(deputy_id, ano?, mes?)`**
  - **Retorna**: tipos de despesa ordenados por total (e contagem)
  - **Usos**:
    - Distribuição por tipo
    - Comparação entre meses/anos (com filtro no frontend)

### 5) Concentração (Top N fornecedores)

- **`concentration_top_n_for_deputy(deputy_id, ano?, mes?, top_n)`**
  - **Retorna**:
    - `total`
    - `top_total` (soma do Top N fornecedores)
    - `pct_total_in_top_n`
    - lista dos top fornecedores
  - **Usos**:
    - KPI de concentração com evidência (lista)
    - Storytelling: “X% do gasto no período está nos Top N”

### 6) Fornecedores recorrentes

- **`recurring_suppliers_for_deputy(deputy_id, ano?, mes?, min_count, limit)`**
  - **Retorna**: fornecedores com `count >= min_count`, ordenados por total
  - **Usos**:
    - “Recorrência” (lista)
    - Seleção de fornecedores para análise manual (sem julgamento)

### 7) Auditoria de fornecedor (despesas com `url_documento`)

Estas queries são usadas pelo endpoint `GET /suppliers/{supplier_id}/expenses` para permitir auditoria manual no frontend.

- **`fetch_supplier_profile(supplier_id)`**
  - **Retorna**: `{id, nome}`

- **`totals_for_supplier(supplier_id, deputy_id?, ano?, mes?, uf?)`**
  - **Retorna**: `{total, expense_records}`
  - **Nota**:
    - `uf` é opcional (2 letras). Quando informado (e `deputy_id` não estiver setado), filtra por **UF do deputado**.

- **`expenses_for_supplier(supplier_id, deputy_id?, ano?, mes?, uf?, limit, skip)`**
  - **Retorna**: lista de despesas com campos úteis para auditoria:
    - `data_documento`, `tipo`, `valor`, `descricao`, `documento`, `url_documento`
  - **Nota**:
    - `uf` é opcional (2 letras). Quando informado (e `deputy_id` não estiver setado), filtra por **UF do deputado**.

### Queries exploratórias (Cypher) — agenda (Event) e “despesa vs agenda”

Estas queries funcionam diretamente no Neo4j Browser.

### 8) Eventos por mês (agenda do deputado)

```cypher
MATCH (d:Deputy {id: $deputy_id})-[:PARTICIPATED_IN]->(ev:Event)
WHERE ev.ano = $ano AND ev.mes IS NOT NULL
RETURN ev.mes AS mes, count(ev) AS eventos
ORDER BY mes ASC;
```

### 9) Despesa vs eventos (por mês, no ano)

```cypher
MATCH (d:Deputy {id: $deputy_id})
OPTIONAL MATCH (d)-[:MADE_EXPENSE]->(e:Expense)
  WHERE e.ano = $ano
WITH d, e.mes AS mes, coalesce(sum(e.valor), 0) AS total_gasto, count(e) AS despesas
OPTIONAL MATCH (d)-[:PARTICIPATED_IN]->(ev:Event)
  WHERE ev.ano = $ano AND ev.mes = mes
RETURN mes, total_gasto, despesas, count(ev) AS eventos
ORDER BY mes ASC;
```

### 10) Meses com “alto gasto” e “baixa agenda” (ranking)

```cypher
MATCH (d:Deputy {id: $deputy_id})
OPTIONAL MATCH (d)-[:MADE_EXPENSE]->(e:Expense)
  WHERE e.ano = $ano
WITH d, e.mes AS mes, coalesce(sum(e.valor), 0) AS total_gasto
OPTIONAL MATCH (d)-[:PARTICIPATED_IN]->(ev:Event)
  WHERE ev.ano = $ano AND ev.mes = mes
WITH mes, total_gasto, count(ev) AS eventos
WHERE mes IS NOT NULL
RETURN mes, total_gasto, eventos,
       CASE WHEN eventos = 0 THEN total_gasto ELSE total_gasto / eventos END AS gasto_por_evento_proxy
ORDER BY gasto_por_evento_proxy DESC
LIMIT 12;
```


