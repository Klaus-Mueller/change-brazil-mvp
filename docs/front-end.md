### Frontend (React MVP)

Este projeto inclui um frontend **React** (Vite + Tailwind) em `frontend/` para expor dashboards do **Dinheiro do povo**.

### Pré-requisitos

- Node.js 18+ (recomendado)
- Backend FastAPI rodando (por padrão em `http://localhost:8000`)

### Como rodar (dev)

Em um terminal, rode o backend:

```bash
uvicorn change_brazil_mvp.api:app --reload --host 0.0.0.0 --port 8000
```

Em outro terminal, rode o frontend:

```bash
cd frontend
npm install
npm run dev
```

Por padrão, o Vite usa um proxy `"/api" -> http://localhost:8000` (configurado em `frontend/vite.config.ts`) para evitar problemas de CORS.

### Configuração do backend (API base URL)

- **Padrão (dev)**: o frontend chama a API via `"/api"` (proxy do Vite).
- **Custom**: configure `VITE_API_BASE_URL` (ver `frontend/env.example`).

Exemplo (rodando a API em outro host/porta):

```bash
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```

### Build / Preview

```bash
cd frontend
npm run build
npm run preview
```

### Páginas (MVP)

- **`/`**: **Visão geral** (home):
  - KPIs globais do período (total, nº de registros, nº de deputados com despesas)
  - Top 10 gastadores / top 10 menos gastadores
  - Top 10 fornecedores
  - Filtros: **ano** (default: último ano completo), **mês** (opcional) e **UF** (opcional)
- **`/apoie`**: página de apoio (Pix):
  - exibe chave Pix `dinheirodopovobrasil@gmail.com`
  - botão “Copiar”
- **`/buscar`**: busca por deputado (`GET /deputados/search`) + filtros de período (**ano/mês**) + `limit`.
  - Clicar em um resultado navega para o dashboard com `?ano=YYYY&mes=MM` (quando preenchido).
- **`/deputados/:id`**: dashboard do deputado:
  - carrega perfil via `GET /deputados/{id}`
  - carrega indicadores via `GET /deputados/{id}/report?ano=...&mes=...`
  - exibe cards + tabelas + gráficos (Recharts)
- **`/fornecedores/:id`**: auditoria de fornecedor (drilldown):
  - lista despesas para o fornecedor (filtrado por deputado e período quando vindo do dashboard)
  - exibe **link “Abrir documento”** baseado em `url_documento` quando disponível

### Endpoints consumidos

- `GET /deputados/search?nome=...&limit=...`
- `GET /deputados/{id}`
- `GET /deputados/{id}/report?ano=...&mes=...`
- `GET /overview?ano=...&mes=...&uf=SP`
- `GET /suppliers/{supplier_id}/expenses?deputy_id=...&ano=...&mes=...&uf=SP&limit=...&skip=...`

### Estrutura relevante

- **Rotas**: `frontend/src/App.tsx`
- **Cliente HTTP**: `frontend/src/api/client.ts`
- **Páginas**:
  - `frontend/src/pages/OverviewPage.tsx`
  - `frontend/src/pages/SearchPage.tsx`
  - `frontend/src/pages/DeputyPage.tsx`
  - `frontend/src/pages/SupplierPage.tsx`
  - `frontend/src/pages/SupportPage.tsx`
- **Layout/UI**:
  - `frontend/src/components/Layout.tsx`
  - `frontend/src/components/Card.tsx`
  - `frontend/src/components/Spinner.tsx`

### Troubleshooting (rápido)

- **Dashboard sem dados (0)**: normalmente é falta de ingestão no Neo4j para aquele ano/mês.
  - Teste com `ano=2025` (ou outro ano já ingerido), ou rode ingest antes.
- **Erro de rede/CORS**: use o proxy `/api` (padrão) ou ajuste `VITE_API_BASE_URL`.


