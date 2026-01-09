import { useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  ApiError,
  DeputyProfile,
  Report,
  getDeputy,
  getReport,
} from "../api/client";
import { Card } from "../components/Card";
import { Spinner } from "../components/Spinner";
import { InfoTooltip } from "../components/InfoTooltip";
import { formatBRL, formatPct } from "../utils/format";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

function truncateLabel(s: unknown, max = 16): string {
  const str = String(s ?? "");
  if (str.length <= max) return str;
  return str.slice(0, Math.max(0, max - 1)) + "…";
}

export function DeputyPage() {
  const params = useParams();
  const deputyId = Number(params.id);
  const [sp, setSp] = useSearchParams();

  const initialAno = useMemo(() => {
    const v = sp.get("ano");
    return v ? Number(v) : new Date().getFullYear();
  }, [sp]);
  const initialMes = useMemo(() => {
    const v = sp.get("mes");
    return v ? Number(v) : undefined;
  }, [sp]);

  const [ano, setAno] = useState<number>(initialAno);
  const [mes, setMes] = useState<number | "">(initialMes ?? "");

  const [profile, setProfile] = useState<DeputyProfile | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    // keep URL in sync when local state changes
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
        const p = await getDeputy(deputyId);
        const r = await getReport(deputyId, ano, mes ? Number(mes) : undefined);
        if (cancelled) return;
        setProfile(p);
        setReport(r);
      } catch (e) {
        const msg = e instanceof ApiError ? e.message : String(e);
        if (!cancelled) setErr(msg);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    if (!Number.isFinite(deputyId)) {
      setErr("Deputy ID inválido.");
      setLoading(false);
      return;
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [deputyId, ano, mes]);

  const byType = report?.aggregations.by_type ?? [];
  const bySupplier = report?.aggregations.by_supplier ?? [];
  const concentration = report?.indicators.concentration_top_n;
  const supplierAuditLink = (supplierId: string) =>
    `/fornecedores/${encodeURIComponent(supplierId)}?deputy_id=${deputyId}&ano=${ano}${
      mes ? `&mes=${mes}` : ""
    }`;
  const typeAuditLink = (tipo: string) =>
    `/deputados/${deputyId}/tipos/${encodeURIComponent(tipo)}?ano=${ano}${mes ? `&mes=${mes}` : ""}`;

  const displayFoto = profile?.foto ?? profile?.url_foto ?? null;
  const displayUf = profile?.uf ?? profile?.sigla_uf ?? null;
  const displayPartido = profile?.partido ?? profile?.sigla_partido ?? null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div className="min-w-0">
          <div className="text-sm text-slate-500">
            <Link className="hover:underline" to="/">
              Buscar
            </Link>{" "}
            / Deputado
          </div>
          <div className="mt-1 flex items-center gap-3">
            <div className="h-12 w-12 overflow-hidden rounded-full bg-slate-200">
              {displayFoto ? (
                <img
                  src={displayFoto}
                  alt={profile?.nome || `Deputado ${deputyId}`}
                  className="h-12 w-12 object-cover"
                />
              ) : null}
            </div>
            <div className="min-w-0">
              <div className="truncate text-xl font-semibold">
                {profile?.nome || `Deputado ${deputyId}`}
              </div>
              <div className="text-sm text-slate-500">
                {(displayPartido || "—") + " • " + (displayUf || "—")} • id{" "}
                {deputyId}
              </div>
            </div>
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
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <Spinner label="Carregando dados do Neo4j..." />
        </div>
      ) : err ? (
        <div className="rounded-xl border border-red-200 bg-white p-4 text-sm text-red-700 shadow-sm">
          {err}
          <div className="mt-2 text-slate-600">
            Dica: se este deputado ainda não existe no Neo4j, rode ingest primeiro.
          </div>
        </div>
      ) : report ? (
        <>
          {report.totals.expense_records === 0 ? (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              <div className="font-semibold">Sem dados de despesas para este período.</div>
              <div className="mt-1 text-amber-800">
                Por favor tente outro período.
              </div>
            </div>
          ) : null}
          <div className="grid gap-4 md:grid-cols-3">
            <Card
              title="Total no período"
              value={formatBRL(report.totals.total)}
              help="Soma de todos os valores de despesas registradas no período selecionado (ano/mês) para este deputado, com base nos dados previamente ingeridos no Neo4j."
            />
            <Card
              title="Nº de despesas"
              value={report.totals.expense_records}
              sub={`Período: ${ano}${mes ? `/${mes}` : ""}`}
              help="Quantidade de registros de despesa (linhas) no período selecionado. Não é quantidade de itens comprados, e sim de lançamentos."
            />
            <Card
              title={`Concentração (Top ${concentration?.top_n ?? 10})`}
              value={formatPct(concentration?.pct_total_in_top_n ?? 0)}
              sub={`Top total: ${formatBRL(concentration?.top_total ?? 0)}`}
              help="Mostra quanto do total do período foi pago aos Top 10 fornecedores (por valor). Fórmula: top_total / total. Ex.: 72% significa que 10 fornecedores receberam 72% de todo o gasto no período."
            />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
              <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
                Gastos por tipo
                <InfoTooltip text="Distribuição do total gasto por tipo de despesa (categoria oficial), no período selecionado. Mostra os 12 maiores tipos." />
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={byType.slice(0, 12)}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis
                      dataKey="tipo"
                      tick={{ fontSize: 10 }}
                      interval={0}
                      angle={-25}
                      textAnchor="end"
                      height={90}
                      tickFormatter={(v) => truncateLabel(v, 18)}
                    />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip
                      formatter={(v: any) => formatBRL(Number(v))}
                      labelFormatter={(l) => String(l)}
                    />
                    <Bar dataKey="total" fill="#059669" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-3 overflow-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Tipo</th>
                      <th className="py-2 pr-4">Registros</th>
                      <th className="py-2">Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {byType.slice(0, 12).map((r) => (
                      <tr key={r.tipo}>
                        <td className="py-2 pr-4">
                          <Link
                            className="text-emerald-700 hover:underline"
                            to={typeAuditLink(r.tipo)}
                            title="Abrir auditoria do tipo"
                          >
                            {r.tipo}
                          </Link>
                        </td>
                        <td className="py-2 pr-4">{r.count}</td>
                        <td className="py-2">{formatBRL(r.total)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
              <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
                Top fornecedores
                <InfoTooltip text="Top 10 fornecedores por total gasto no período selecionado. Útil para investigar concentração e recorrência." />
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={bySupplier.slice(0, 10)}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis
                      dataKey="supplier_nome"
                      tick={{ fontSize: 10 }}
                      interval={0}
                      angle={-25}
                      textAnchor="end"
                      height={90}
                      tickFormatter={(v) => truncateLabel(v, 18)}
                    />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip
                      formatter={(v: any) => formatBRL(Number(v))}
                      labelFormatter={(l) => String(l)}
                    />
                    <Bar dataKey="total" fill="#10b981" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-3 overflow-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Fornecedor</th>
                      <th className="py-2 pr-4">Registros</th>
                      <th className="py-2">Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {bySupplier.slice(0, 10).map((r) => (
                      <tr key={r.supplier_id}>
                        <td className="py-2 pr-4">
                          <Link
                            className="text-emerald-700 hover:underline"
                            to={supplierAuditLink(r.supplier_id)}
                            title="Abrir auditoria do fornecedor"
                          >
                            {r.supplier_nome}
                          </Link>
                        </td>
                        <td className="py-2 pr-4">{r.count}</td>
                        <td className="py-2">{formatBRL(r.total)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-1">
            <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
              <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
                Fornecedores recorrentes
                <InfoTooltip text="Fornecedores com múltiplos registros de despesa (recorrência) no período selecionado. Ajuda a priorizar revisão manual." />
              </div>
              {report.indicators.recurring_suppliers.length === 0 ? (
                <div className="text-sm text-slate-500">Nenhum fornecedor recorrente no período.</div>
              ) : (
                <div className="overflow-auto">
                  <table className="min-w-full text-sm">
                    <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                      <tr>
                        <th className="py-2 pr-4">Fornecedor</th>
                        <th className="py-2 pr-4">Registros</th>
                        <th className="py-2">Total</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {report.indicators.recurring_suppliers.slice(0, 10).map((r) => (
                        <tr key={r.supplier_id}>
                          <td className="py-2 pr-4">
                            <Link
                              className="text-emerald-700 hover:underline"
                              to={supplierAuditLink(r.supplier_id)}
                              title="Abrir auditoria do fornecedor"
                            >
                              {r.supplier_nome}
                            </Link>
                          </td>
                          <td className="py-2 pr-4">{r.expense_records}</td>
                          <td className="py-2">{formatBRL(r.total)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-500 shadow-sm">
            {report.disclaimer}
          </div>
        </>
      ) : null}
    </div>
  );
}


