export class ApiError extends Error {
  status: number;
  body?: unknown;
  constructor(message: string, status: number, body?: unknown) {
    super(message);
    this.status = status;
    this.body = body;
  }
}

const DEFAULT_BASE = "/api";
export const API_BASE_URL = (import.meta as any).env?.VITE_API_BASE_URL || DEFAULT_BASE;

export async function fetchJson<T>(
  path: string,
  opts?: RequestInit,
): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  const res = await fetch(url, {
    ...opts,
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(opts?.headers || {}),
    },
  });
  const text = await res.text();
  const body = text ? safeJson(text) : undefined;
  if (!res.ok) {
    const detail =
      typeof body === "object" && body && "detail" in (body as any)
        ? String((body as any).detail)
        : `HTTP ${res.status}`;
    throw new ApiError(detail, res.status, body);
  }
  return body as T;
}

function safeJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

// Types (MVP)
export type DeputySearchResult = {
  id: number;
  nome: string;
  partido?: string | null;
  uf?: string | null;
  foto?: string | null;
};

export type DeputyProfile = {
  id: number;
  nome: string;
  uf?: string | null;
  partido?: string | null;
  foto?: string | null;
  // Backward-compat if API returns old keys (pre-mapping).
  url_foto?: string | null;
  sigla_uf?: string | null;
  sigla_partido?: string | null;
};

export type Report = {
  deputy: DeputyProfile;
  period: { ano?: number | null; mes?: number | null };
  totals: { total: number; expense_records: number };
  aggregations: {
    by_supplier: Array<{
      supplier_id: string;
      supplier_nome: string;
      total: number;
      count: number;
    }>;
    by_type: Array<{ tipo: string; total: number; count: number }>;
  };
  indicators: {
    concentration_top_n: {
      top_n: number;
      total: number;
      top_total: number;
      pct_total_in_top_n: number;
      top_suppliers?: Array<{
        supplier_id: string;
        supplier_nome: string;
        total: number;
      }>;
    };
    recurring_suppliers: Array<{
      supplier_id: string;
      supplier_nome: string;
      expense_records: number;
      total: number;
    }>  };
  disclaimer?: string;
};

export type SupplierProfile = {
  id: string;
  nome: string;
};

export type SupplierExpenseRow = {
  key: string;
  deputy_id?: number | null;
  deputy_nome?: string | null;
  ano?: number | null;
  mes?: number | null;
  tipo?: string | null;
  valor: number;
  documento?: string | null;
  data_documento?: string | null;
  descricao?: string | null;
  url_documento?: string | null;
};

export type SupplierExpensesResponse = {
  supplier: SupplierProfile;
  deputy?: DeputyProfile | null;
  period: { ano?: number | null; mes?: number | null };
  totals: { total: number; expense_records: number };
  paging: { limit: number; skip: number; returned: number };
  expenses: SupplierExpenseRow[];
};

export type TypeExpenseRow = {
  key: string;
  ano?: number | null;
  mes?: number | null;
  tipo?: string | null;
  valor: number;
  documento?: string | null;
  data_documento?: string | null;
  descricao?: string | null;
  url_documento?: string | null;
  supplier_id?: string | null;
  supplier_nome?: string | null;
};

export type DeputyExpensesByTypeResponse = {
  deputy: DeputyProfile;
  tipo: string;
  period: { ano?: number | null; mes?: number | null };
  totals: { total: number; expense_records: number };
  paging: { limit: number; skip: number; returned: number };
  order?: { by?: string; dir?: string };
  expenses: TypeExpenseRow[];
};

export type PostTopDeputiesResponse = {
  title: string;
  text: string;
  period: { ano?: number | null; mes?: number | null };
  data: {
    totals: { total: number; expense_records: number; deputies: number };
    ranking: Array<{
      deputy_id: number;
      deputy_nome: string;
      partido?: string | null;
      uf?: string | null;
      foto?: string | null;
      total: number;
      expense_records: number;
    }>;
  };
  sources?: any;
  disclaimer?: string;
};

export async function searchDeputies(nome: string, limit = 15) {
  return fetchJson<{ results: DeputySearchResult[]; limit: number }>(
    `/deputados/search?nome=${encodeURIComponent(nome)}&limit=${limit}`,
  );
}

export async function getDeputy(id: number) {
  return fetchJson<DeputyProfile>(`/deputados/${id}`);
}

export async function getReport(id: number, ano?: number, mes?: number) {
  const qp = new URLSearchParams();
  if (ano) qp.set("ano", String(ano));
  if (mes) qp.set("mes", String(mes));
  const suffix = qp.toString() ? `?${qp.toString()}` : "";
  return fetchJson<Report>(`/deputados/${id}/report${suffix}`);
}

export async function getSupplierExpenses(
  supplierId: string,
  opts?: {
    deputy_id?: number;
    ano?: number;
    mes?: number;
    limit?: number;
    skip?: number;
    order_by?: "data" | "valor";
    order_dir?: "asc" | "desc";
  },
) {
  const qp = new URLSearchParams();
  if (opts?.deputy_id) qp.set("deputy_id", String(opts.deputy_id));
  if (opts?.ano) qp.set("ano", String(opts.ano));
  if (opts?.mes) qp.set("mes", String(opts.mes));
  if (opts?.limit) qp.set("limit", String(opts.limit));
  if (opts?.skip) qp.set("skip", String(opts.skip));
  if (opts?.order_by) qp.set("order_by", opts.order_by);
  if (opts?.order_dir) qp.set("order_dir", opts.order_dir);
  const suffix = qp.toString() ? `?${qp.toString()}` : "";
  return fetchJson<SupplierExpensesResponse>(
    `/suppliers/${encodeURIComponent(supplierId)}/expenses${suffix}`,
  );
}

export async function getDeputyExpensesByType(
  deputyId: number,
  tipo: string,
  opts?: {
    ano?: number;
    mes?: number;
    limit?: number;
    skip?: number;
    order_by?: "data" | "valor";
    order_dir?: "asc" | "desc";
  },
) {
  const qp = new URLSearchParams();
  qp.set("tipo", tipo);
  if (opts?.ano) qp.set("ano", String(opts.ano));
  if (opts?.mes) qp.set("mes", String(opts.mes));
  if (opts?.limit) qp.set("limit", String(opts.limit));
  if (opts?.skip) qp.set("skip", String(opts.skip));
  if (opts?.order_by) qp.set("order_by", opts.order_by);
  if (opts?.order_dir) qp.set("order_dir", opts.order_dir);
  return fetchJson<DeputyExpensesByTypeResponse>(
    `/deputados/${deputyId}/expenses-by-type?${qp.toString()}`,
  );
}

export async function getPostTopDeputies(opts?: {
  ano?: number;
  mes?: number;
  limit?: number;
}) {
  const qp = new URLSearchParams();
  if (opts?.ano) qp.set("ano", String(opts.ano));
  if (opts?.mes) qp.set("mes", String(opts.mes));
  if (opts?.limit) qp.set("limit", String(opts.limit));
  const suffix = qp.toString() ? `?${qp.toString()}` : "";
  return fetchJson<PostTopDeputiesResponse>(`/posts/top-deputies${suffix}`);
}


