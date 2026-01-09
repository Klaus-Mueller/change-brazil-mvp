# change-brazil-mvp

MVP — ETL/Backend + UI (React)

Este repositório contém:

- **ETL/Backend em Python** (FastAPI + Neo4j) e uma **CLI** que imprime JSON
- **Frontend React** (Vite + Tailwind) em `frontend/` para dashboards (MVP)

## Objetivo

Construir um MVP que permita **buscar Deputados Federais** e **analisar padrões objetivos** de gastos parlamentares (concentração, recorrência e outliers), usando dados públicos oficiais e Neo4j para análise.

O MVP **não faz acusações**, apenas apresenta indicadores explicáveis.

## Fontes de dados (somente estas)

API de Dados Abertos da Câmara dos Deputados

Endpoints incluídos:

- `GET /deputados`
- `GET /deputados/{id}`
- `GET /deputados/{id}/despesas`

Nada além disso no MVP.

## Como rodar (MVP CLI/JSON)

### 1) Subir Neo4j

### 2) Configurar ambiente

Crie um `.env` local (não versionado) copiando `config/example.env` e ajustando, se necessário:

```bash
cp config/example.env .env
```

### 3) Instalar dependências

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### 4) Inicializar schema do Neo4j

```bash
python3 -m change_brazil_mvp init-db
```

Se você preferir sem instalar o pacote, também funciona assim:

```bash
PYTHONPATH=src python3 -m change_brazil_mvp init-db
```

### 5) Buscar deputado por nome (via API oficial)

```bash
python3 -m change_brazil_mvp search --nome "Maria" --limit 10
```

### 6) Ingerir despesas de um deputado no Neo4j (via API oficial)

O ano é obrigatório (execução anual):

```bash
python3 -m change_brazil_mvp ingest --deputy-id 204554 --ano 2025
```

Com filtro por ano/mês (opcional):

```bash
python3 -m change_brazil_mvp ingest --deputy-id 204554 --ano 2025 --mes 5
```

### 7) Gerar relatório (JSON) com indicadores do MVP (a partir do Neo4j)

```bash
python3 -m change_brazil_mvp report --deputy-id 204554 --ano 2024
```

### 8) Rodar como backend HTTP (FastAPI + Uvicorn)

Além da CLI, o projeto também expõe uma API HTTP (ASGI) para ser consumida por uma UI.

Inicie o servidor:

```bash
uvicorn change_brazil_mvp.api:app --reload --host 0.0.0.0 --port 8000
```

Rotas principais:

- `GET /health`
- `GET /deputados/search?nome=...&limit=15`
- `GET /deputados/{id}`
- `POST /deputados/{id}/ingest?ano=2025&mes=...&chunk_size=500&profile=false`
- `GET /deputados/{id}/report?ano=...&mes=...`

### 8b) Rodar o frontend (React)

Veja `docs/front-end.md`.

### 9) Ingestão em massa (todos os deputados)

Para popular o Neo4j com despesas de **todos os deputados** (para um ano), use:

- `POST /deputados/ingest-all?ano=2025`

Parâmetros úteis:

- `limit`: limita a quantidade de deputados (útil para testes)
- `continue_on_error=true`: continua mesmo se um deputado falhar
- `include_details=true`: inclui resultados por deputado (resposta pode ficar grande)

Obs.: este endpoint é **síncrono** e pode demorar bastante. Para produção, o ideal é rodar isso como **job** (fila/background worker) e expor um endpoint de status.

## Indicadores entregues pelo MVP

Todos os indicadores devem:

- ser quantitativos
- ter fonte citável (endpoint oficial + parâmetros)
- ser explicáveis ao usuário

O relatório (`report`) entrega:

- **Total gasto no período**: soma de `Expense.valor` + número de registros.
- **Agregações**:
  - por fornecedor (top N)
  - por tipo de despesa
- **Concentração**:
  - `% do total concentrado nos Top N fornecedores`
- **Fornecedores recorrentes**:
  - fornecedores com **2+ registros** no período (contagem + valor acumulado)
- **Outliers por tipo**:
  - compara o gasto do deputado vs **média da Câmara** (média do “total por deputado” no tipo) no mesmo período
  - destaca tipos onde o gasto é “muito acima do padrão” (regra configurável na CLI)

## Modelo de dados (conceitual)

Nós:

- `Deputy`: `id`, `nome`, `uf`, `partido`, `foto`
- `Expense`: `ano`, `mes`, `tipo`, `valor`
- `Supplier`: `id` (CNPJ/CPF quando disponível), `nome`

Relações:

- `(Deputy)-[:MADE_EXPENSE]->(Expense)`
- `(Expense)-[:PAID_TO]->(Supplier)`

## O que está fora do MVP

- Ranking moral (“melhor/pior deputado”)
- Qualquer acusação de fraude ou corrupção
- TSE (doações)
- PNCP / contratos públicos
- Sanções (CEIS/CNEP)
- Proposições, votações, eventos
- UI complexa ou dashboards avançados

## Critério de MVP pronto

O MVP está concluído quando:

- é possível buscar um deputado
- visualizar seus gastos consolidados
- identificar pelo menos dois padrões objetivos
- explicar cada dado com fonte oficial

## Stack sugerida (base)

- Backend / ETL: Python
- Banco: Neo4j
- Frontend: fora do escopo inicial (pode ser CLI ou JSON)

Este escopo é fixo para a primeira versão.