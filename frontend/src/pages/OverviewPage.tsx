import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError, fetchJson } from "../api/client";
import { Card } from "../components/Card";
import { Spinner } from "../components/Spinner";
import { formatBRL } from "../utils/format";

type OverviewPayload = {
  period: { ano?: number | null; mes?: number | null };
  totals: { total: number; expense_records: number; deputies: number };
  top_spenders: Array<{
    deputy_id: number;
    deputy_nome: string;
    partido?: string | null;
    uf?: string | null;
    foto?: string | null;
    total: number;
    expense_records: number;
  }>;
  low_spenders: Array<{
    deputy_id: number;
    deputy_nome: string;
    partido?: string | null;
    uf?: string | null;
    foto?: string | null;
    total: number;
    expense_records: number;
  }>;
  top_suppliers: Array<{
    supplier_id: string;
    supplier_nome: string;
    total: number;
    expense_records: number;
    deputies: number;
  }>;
};

function initials(nome: string) {
  const parts = nome
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  const first = parts[0]?.[0] ?? "?";
  const last = parts.length > 1 ? parts[parts.length - 1]?.[0] : "";
  return (first + last).toUpperCase();
}

function DeputyAvatar({ nome, foto }: { nome: string; foto?: string | null }) {
  const [broken, setBroken] = useState(false);
  const showImg = Boolean(foto) && !broken;
  return (
    <div className="h-9 w-9 shrink-0 overflow-hidden rounded-full border border-emerald-100 bg-emerald-50">
      {showImg ? (
        <img
          src={foto || undefined}
          alt={`Foto de ${nome}`}
          className="h-full w-full object-cover"
          loading="lazy"
          referrerPolicy="no-referrer"
          onError={() => setBroken(true)}
        />
      ) : (
        <div className="flex h-full w-full items-center justify-center text-xs font-semibold text-emerald-800">
          {initials(nome)}
        </div>
      )}
    </div>
  );
}

export function OverviewPage() {
  const nav = useNavigate();
  const [sp, setSp] = useSearchParams();

  const currentYear = useMemo(() => new Date().getFullYear(), []);
  const initialAno = useMemo(() => Number(sp.get("ano") || currentYear), [sp, currentYear]);
  const initialMes = useMemo(() => {
    const v = sp.get("mes");
    return v ? Number(v) : "";
  }, [sp]);

  const [ano, setAno] = useState<number>(initialAno);
  const [mes, setMes] = useState<number | "">(initialMes);

  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [data, setData] = useState<OverviewPayload | null>(null);

  useEffect(() => {
    const qp = new URLSearchParams(sp);
    qp.set("ano", String(ano));
    if (mes) qp.set("mes", String(mes));
    else qp.delete("mes");
    setSp(qp, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ano, mes]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setErr(null);
      setLoading(true);
      try {
        const qp = new URLSearchParams();
        qp.set("ano", String(ano));
        if (mes) qp.set("mes", String(mes));
        const payload = await fetchJson<OverviewPayload>(`/overview?${qp.toString()}`);
        if (!cancelled) setData(payload);
      } catch (e) {
        const msg = e instanceof ApiError ? e.message : String(e);
        if (!cancelled) setErr(msg);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [ano, mes]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <div className="text-sm text-slate-500">Início</div>
          <div className="mt-1 text-2xl font-semibold">Visão geral</div>
          <div className="mt-1 text-sm text-emerald-900/70">
            Transparência com dados públicos oficiais — período selecionado.
          </div>
        </div>
        <div className="rounded-xl border border-emerald-100 bg-white p-3 shadow-sm">
          <div className="grid gap-2 md:grid-cols-2">
            <label className="text-xs font-medium text-slate-600">
              Ano
              <input
                type="number"
                min={1900}
                max={2100}
                value={ano}
                onChange={(e) => setAno(Number(e.target.value || ano))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
              />
            </label>
            <label className="text-xs font-medium text-slate-600">
              Mês
              <input
                type="number"
                min={1}
                max={12}
                value={mes}
                onChange={(e) => {
                  const v = e.target.value;
                  setMes(v ? Number(v) : "");
                }}
                placeholder="(opcional)"
                className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
              />
            </label>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
          <Spinner label="Carregando visão geral..." />
        </div>
      ) : err ? (
        <div className="rounded-xl border border-red-200 bg-white p-4 text-sm text-red-700 shadow-sm">
          {err}
        </div>
      ) : data ? (
        <>
          <div className="grid gap-4 md:grid-cols-4">
            <Card
              title="Total gasto (global)"
              value={formatBRL(data.totals.total)}
              help="Soma de todas as despesas ingeridas no Neo4j para o período selecionado (todos os deputados)."
            />
            <Card
              title="Registros de despesa"
              value={data.totals.expense_records}
              help="Quantidade de lançamentos (linhas) de despesa no período (todos os deputados)."
            />
            <Card
              title="Deputados com despesas"
              value={data.totals.deputies}
              help="Quantidade de deputados distintos com pelo menos uma despesa no período."
            />
            <Card
              title="Abrir busca"
              value={
                <button
                  onClick={() => nav("/buscar")}
                  className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
                >
                  Buscar deputado →
                </button>
              }
              help="Ir para a página de busca por deputado."
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
              <div className="mb-2 text-sm font-semibold">Top 10 gastadores</div>
              <div className="overflow-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-2 pr-3">Deputado</th>
                      <th className="py-2 pr-3">Total</th>
                      <th className="py-2">Abrir</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {data.top_spenders.map((r) => (
                      <tr key={r.deputy_id}>
                        <td className="py-2 pr-3">
                          <div className="flex items-center gap-3">
                            <DeputyAvatar nome={r.deputy_nome} foto={r.foto} />
                            <div>
                              <div className="font-medium">{r.deputy_nome}</div>
                              <div className="text-xs text-slate-500">
                                {(r.partido || "—") + " • " + (r.uf || "—")} • id {r.deputy_id}
                              </div>
                            </div>
                          </div>
                        </td>
                        <td className="py-2 pr-3">{formatBRL(r.total)}</td>
                        <td className="py-2">
                          <Link
                            className="text-emerald-700 hover:underline"
                            to={`/deputados/${r.deputy_id}?ano=${ano}${mes ? `&mes=${mes}` : ""}`}
                          >
                            detalhes
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
              <div className="mb-2 text-sm font-semibold">Top 10 menos gastadores</div>
              <div className="mt-2 overflow-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-2 pr-3">Deputado</th>
                      <th className="py-2 pr-3">Total</th>
                      <th className="py-2">Abrir</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {data.low_spenders.map((r) => (
                      <tr key={r.deputy_id}>
                        <td className="py-2 pr-3">
                          <div className="flex items-center gap-3">
                            <DeputyAvatar nome={r.deputy_nome} foto={r.foto} />
                            <div>
                              <div className="font-medium">{r.deputy_nome}</div>
                              <div className="text-xs text-slate-500">
                                {(r.partido || "—") + " • " + (r.uf || "—")} • id {r.deputy_id}
                              </div>
                            </div>
                          </div>
                        </td>
                        <td className="py-2 pr-3">{formatBRL(r.total)}</td>
                        <td className="py-2">
                          <Link
                            className="text-emerald-700 hover:underline"
                            to={`/deputados/${r.deputy_id}?ano=${ano}${mes ? `&mes=${mes}` : ""}`}
                          >
                            detalhes
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
              <div className="mb-2 text-sm font-semibold">Top 10 fornecedores (global)</div>
              <div className="overflow-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-2 pr-3">Fornecedor</th>
                      <th className="py-2 pr-3">Total</th>
                      <th className="py-2">Registros</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {data.top_suppliers.map((s) => (
                      <tr key={s.supplier_id}>
                        <td className="py-2 pr-3">
                          <div className="font-medium">{s.supplier_nome}</div>
                          <div className="text-xs text-slate-500">{s.supplier_id}</div>
                        </td>
                        <td className="py-2 pr-3">{formatBRL(s.total)}</td>
                        <td className="py-2">{s.expense_records}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}


