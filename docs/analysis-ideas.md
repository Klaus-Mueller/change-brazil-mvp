### Análises possíveis no dataset atual (indicadores objetivos, sem acusação)

Este documento lista análises “clássicas” para **sinalizar padrões** que podem merecer revisão humana.
São **indicadores explicáveis**, não conclusões de fraude.

#### Modelo disponível hoje

- `Deputy` (id, nome, uf, partido, foto)
- `Expense` (deputy_id, ano, mes, tipo, valor, documento, data_documento, key, descricao, url_documento)
- `Event` (id, data_inicio, data_fim, ano, mes, descricao, situacao, descricao_tipo, local_externo, url_registro)
- `Supplier` (id, nome)
- Relações:
  - `(Deputy)-[:MADE_EXPENSE]->(Expense)-[:PAID_TO]->(Supplier)`
  - `(Deputy)-[:PARTICIPATED_IN]->(Event)`

---

### 1) Tipos de gasto onde “mais capital foi utilizado”

**Top tipos (global):**

```cypher
MATCH (e:Expense)
RETURN
  e.tipo AS tipo,
  sum(e.valor) AS total,
  count(e) AS expense_records,
  count(DISTINCT e.deputy_id) AS deputies
ORDER BY total DESC
LIMIT 20;
```

**Top tipos por ano (ex.: 2025):**

```cypher
MATCH (e:Expense {ano: $ano})
RETURN
  e.tipo AS tipo,
  sum(e.valor) AS total,
  count(e) AS expense_records,
  count(DISTINCT e.deputy_id) AS deputies
ORDER BY total DESC
LIMIT 20;
```

**Pareto por tipo (para ver concentração de tipos):**

```cypher
MATCH (e:Expense)
WITH e.tipo AS tipo, sum(e.valor) AS total
ORDER BY total DESC
WITH collect({tipo: tipo, total: total}) AS rows, reduce(s=0.0, r IN collect(total) | s + r) AS grand_total
WITH rows, grand_total,
     reduce(acc = [], r IN rows |
       acc + [{tipo: r.tipo, total: r.total, cum_total: (coalesce(last(acc).cum_total, 0.0) + r.total)}]
     ) AS cum
UNWIND cum AS r
RETURN r.tipo, r.total, r.cum_total, (CASE WHEN grand_total = 0 THEN 0 ELSE r.cum_total / grand_total END) AS cum_pct
ORDER BY r.total DESC;
```

---

### 2) Concentração (fornecedores dominando o total)

**Top 10 fornecedores (global):**

```cypher
MATCH (e:Expense)-[:PAID_TO]->(s:Supplier)
RETURN
  s.id   AS supplier_id,
  s.nome AS supplier_nome,
  sum(e.valor) AS total,
  count(e) AS expense_records,
  count(DISTINCT e.deputy_id) AS deputies
ORDER BY total DESC
LIMIT 10;
```

**Deputados com maior concentração em Top 1 fornecedor (ano):**

```cypher
MATCH (d:Deputy)-[:MADE_EXPENSE]->(e:Expense)-[:PAID_TO]->(s:Supplier)
WHERE e.ano = $ano
WITH d, sum(e.valor) AS total
CALL {
  WITH d
  MATCH (d)-[:MADE_EXPENSE]->(e:Expense)-[:PAID_TO]->(s:Supplier)
  WHERE e.ano = $ano
  WITH s, sum(e.valor) AS supplier_total
  RETURN max(supplier_total) AS top1_total
}
RETURN
  d.id AS deputy_id,
  d.nome AS deputy_nome,
  total,
  top1_total,
  CASE WHEN total = 0 THEN 0 ELSE top1_total / total END AS pct_top1
ORDER BY pct_top1 DESC
LIMIT 20;
```

---

### Auditoria manual (abrir comprovantes via `url_documento`)

Objetivo: permitir revisão humana em cima de despesas reais (sem “adivinhar”), usando o link do documento quando disponível.

**Despesas de um fornecedor (opcionalmente filtrando por deputado e período):**

```cypher
MATCH (s:Supplier {id: $supplier_id})
MATCH (e:Expense)-[:PAID_TO]->(s)
WHERE ($deputy_id IS NULL OR e.deputy_id = $deputy_id)
  AND ($ano IS NULL OR e.ano = $ano)
  AND ($mes IS NULL OR e.mes = $mes)
RETURN
  e.deputy_id AS deputy_id,
  e.ano AS ano,
  e.mes AS mes,
  e.data_documento AS data_documento,
  e.tipo AS tipo,
  e.valor AS valor,
  e.descricao AS descricao,
  e.url_documento AS url_documento
ORDER BY valor DESC, data_documento DESC
LIMIT 200;
```

### 3) Recorrência (muitas despesas com o mesmo fornecedor)

**Fornecedores mais recorrentes (global):**

```cypher
MATCH (e:Expense)-[:PAID_TO]->(s:Supplier)
WITH s, count(e) AS expense_records, sum(e.valor) AS total
RETURN s.id AS supplier_id, s.nome AS supplier_nome, expense_records, total
ORDER BY expense_records DESC
LIMIT 20;
```

**Recorrência por deputado (ano):**

```cypher
MATCH (d:Deputy)-[:MADE_EXPENSE]->(e:Expense)-[:PAID_TO]->(s:Supplier)
WHERE e.ano = $ano
WITH d, s, count(e) AS expense_records, sum(e.valor) AS total
WHERE expense_records >= 10
RETURN d.id AS deputy_id, d.nome AS deputy_nome, s.id AS supplier_id, s.nome AS supplier_nome, expense_records, total
ORDER BY expense_records DESC, total DESC
LIMIT 50;
```

---

### 4) Fragmentação (“splitting”) — muitos lançamentos pequenos repetidos

**Por deputado + fornecedor + tipo + mês (ano):**

```cypher
MATCH (d:Deputy)-[:MADE_EXPENSE]->(e:Expense)-[:PAID_TO]->(s:Supplier)
WHERE e.ano = $ano
WITH d, s, e.tipo AS tipo, e.mes AS mes,
     count(e) AS n, sum(e.valor) AS total, avg(e.valor) AS avg_valor
WHERE n >= 8 AND avg_valor <= 200
RETURN d.id AS deputy_id, d.nome AS deputy_nome, s.id AS supplier_id, s.nome AS supplier_nome,
       tipo, mes, n, total, avg_valor
ORDER BY n DESC, total DESC
LIMIT 50;
```

---

### 5) Valores “redondos” (heaping) e padrões incomuns de valor

**Percentual de despesas com valores múltiplos de 10 (por deputado, ano):**

```cypher
MATCH (d:Deputy)-[:MADE_EXPENSE]->(e:Expense)
WHERE e.ano = $ano
WITH d,
     count(e) AS n,
     sum(CASE WHEN toInteger(round(e.valor)) % 10 = 0 THEN 1 ELSE 0 END) AS n_round10
RETURN d.id AS deputy_id, d.nome AS deputy_nome,
       n, n_round10,
       CASE WHEN n = 0 THEN 0 ELSE toFloat(n_round10) / n END AS pct_round10
ORDER BY pct_round10 DESC
LIMIT 30;
```

---

### 6) “Fornecedores compartilhados” (mesmo fornecedor com muitos deputados)

**Fornecedores com maior alcance (ano):**

```cypher
MATCH (e:Expense)-[:PAID_TO]->(s:Supplier)
WHERE e.ano = $ano
RETURN s.id AS supplier_id, s.nome AS supplier_nome,
       count(DISTINCT e.deputy_id) AS deputies,
       count(e) AS expense_records,
       sum(e.valor) AS total
ORDER BY deputies DESC, total DESC
LIMIT 30;
```

Uso típico: identificar fornecedores “super comuns” e separar do que é realmente atípico (ex.: companhias aéreas).

---

### 7) Despesa vs agenda (eventos) — indicadores de contexto, não causalidade

Ideia: cruzar gastos por mês com densidade de eventos (agenda) do deputado no mesmo mês/ano.

**Despesa vs eventos por mês (deputado, ano):**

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

**Meses com “alto gasto” e “pouca agenda” (ranking):**

```cypher
MATCH (d:Deputy {id: $deputy_id})
OPTIONAL MATCH (d)-[:MADE_EXPENSE]->(e:Expense)
  WHERE e.ano = $ano
WITH d, e.mes AS mes, coalesce(sum(e.valor), 0) AS total_gasto
OPTIONAL MATCH (d)-[:PARTICIPATED_IN]->(ev:Event)
  WHERE ev.ano = $ano AND ev.mes = mes AND coalesce(ev.situacao, "") <> "Cancelada"
WITH mes, total_gasto, count(ev) AS eventos
WHERE mes IS NOT NULL
RETURN mes, total_gasto, eventos,
       CASE WHEN eventos = 0 THEN total_gasto ELSE total_gasto / eventos END AS gasto_por_evento_proxy
ORDER BY gasto_por_evento_proxy DESC
LIMIT 12;
```

**Eventos “cancelados” vs mês (para não confundir volume real de agenda):**

```cypher
MATCH (:Deputy {id: $deputy_id})-[:PARTICIPATED_IN]->(ev:Event)
WHERE ev.ano = $ano AND ev.mes IS NOT NULL
RETURN ev.mes AS mes,
       sum(CASE WHEN ev.situacao = "Cancelada" THEN 1 ELSE 0 END) AS cancelados,
       count(ev) AS total_eventos
ORDER BY mes ASC;
```


