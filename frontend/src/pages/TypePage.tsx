import { useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  ApiError,
  DeputyExpensesByTypeResponse,
  getDeputyExpensesByType,
} from "../api/client";
import { Spinner } from "../components/Spinner";
import { formatBRL } from "../utils/format";
import { lastFullYear } from "../utils/date";

function fmtDate(s?: string | null) {
  if (!s) return "—";
  const m = String(s).match(/^(\d{4}-\d{2}-\d{2})/);
  return m ? m[1] : String(s);
}

export function TypePage() {
  const params = useParams();
  const deputyId = Number(params.deputyId);
  const tipo = decodeURIComponent(String(params.tipo || ""));
  const [sp, setSp] = useSearchParams();

  const ano = useMemo(() => {
    const v = sp.get("ano");
    return v ? Number(v) : undefined;
  }, [sp]);
  const mes = useMemo(() => {
    const v = sp.get("mes");
    return v ? Number(v) : undefined;
  }, [sp]);
  const orderBy = useMemo(() => {
    const v = (sp.get("order_by") || "data").toLowerCase();
    return v === "valor" ? "valor" : "data";
  }, [sp]);
  const orderDir = useMemo(() => {
    const v = (sp.get("order_dir") || "desc").toLowerCase();
    return v === "asc" ? "asc" : "desc";
  }, [sp]);

  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  const [data, setData] = useState<DeputyExpensesByTypeResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setErr(null);
      setLoading(true);
      try {
        const payload = await getDeputyExpensesByType(deputyId, tipo, {
          ano: ano ?? lastFullYear(),
          mes,
          limit: 250,
          skip: 0,
          order_by: orderBy,
          order_dir: orderDir,
        });
        if (!cancelled) setData(payload);
      } catch (e) {
        const msg = e instanceof ApiError ? e.message : String(e);
        if (!cancelled) setErr(msg);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    if (!Number.isFinite(deputyId) || !tipo) {
      setErr("Parâmetros inválidos.");
      setLoading(false);
      return;
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [deputyId, tipo, ano, mes, orderBy, orderDir]);

  const backToDeputy = `/deputados/${deputyId}?ano=${ano ?? lastFullYear()}${
    mes ? `&mes=${mes}` : ""
  }`;

  return (
    <div className="space-y-6">
      <div className="text-sm text-slate-500">
        <Link className="hover:underline" to="/">
          Início
        </Link>
        {" / "}
        <Link className="hover:underline" to={backToDeputy}>
          Deputado
        </Link>
        {" / Tipo"}
      </div>

      {loading ? (
        <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
          <Spinner label="Carregando despesas do tipo..." />
        </div>
      ) : err ? (
        <div className="rounded-xl border border-red-200 bg-white p-4 text-sm text-red-700 shadow-sm">
          {err}
        </div>
      ) : data ? (
        <>
          <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0">
                <div className="text-xs uppercase tracking-wide text-slate-500">Tipo</div>
                <div className="mt-1 text-xl font-semibold">{data.tipo}</div>
                <div className="mt-2 text-sm text-slate-600">
                  Deputado:{" "}
                  <Link className="text-emerald-700 hover:underline" to={backToDeputy}>
                    {data.deputy.nome} (id {data.deputy.id})
                  </Link>
                </div>
                <div className="mt-1 text-sm text-slate-600">
                  Período:{" "}
                  <span className="font-medium">
                    {data.period.ano || "—"}
                    {data.period.mes ? `/${String(data.period.mes).padStart(2, "0")}` : ""}
                  </span>
                </div>
              </div>

              <div className="grid gap-2 text-sm">
                <div className="rounded-lg border border-emerald-100 bg-emerald-50 px-3 py-2">
                  <div className="text-xs text-slate-500">Total no período</div>
                  <div className="font-semibold text-emerald-950">{formatBRL(data.totals.total)}</div>
                </div>
                <div className="rounded-lg border border-emerald-100 bg-emerald-50 px-3 py-2">
                  <div className="text-xs text-slate-500">Registros</div>
                  <div className="font-semibold text-emerald-950">{data.totals.expense_records}</div>
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
              <div className="text-sm font-semibold">Despesas do tipo (auditoria)</div>
              <div className="flex items-center gap-2 text-sm">
                <span className="text-slate-500">Ordenar por</span>
                <select
                  value={`${orderBy}:${orderDir}`}
                  onChange={(e) => {
                    const [by, dir] = String(e.target.value).split(":");
                    const qp = new URLSearchParams(sp);
                    qp.set("order_by", by || "data");
                    qp.set("order_dir", dir || "desc");
                    setSp(qp, { replace: true });
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2 py-1 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
                >
                  <option value="data:desc">Data (mais recente)</option>
                  <option value="data:asc">Data (mais antiga)</option>
                  <option value="valor:desc">Valor (maior)</option>
                  <option value="valor:asc">Valor (menor)</option>
                </select>
              </div>
            </div>

            {data.expenses.length === 0 ? (
              <div className="text-sm text-slate-500">Nenhuma despesa encontrada para este filtro.</div>
            ) : (
              <div className="overflow-auto">
                <table className="min-w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Data</th>
                      <th className="py-2 pr-4">Fornecedor</th>
                      <th className="py-2 pr-4">Valor</th>
                      <th className="py-2 pr-4">Descrição</th>
                      <th className="py-2 pr-4">Documento</th>
                      <th className="py-2">Link</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {data.expenses.map((e) => (
                      <tr key={e.key}>
                        <td className="py-2 pr-4 whitespace-nowrap">{fmtDate(e.data_documento)}</td>
                        <td className="py-2 pr-4 min-w-[260px]">
                          {e.supplier_nome || "—"}
                          {e.supplier_id ? (
                            <div className="text-xs text-slate-500">{e.supplier_id}</div>
                          ) : null}
                        </td>
                        <td className="py-2 pr-4 whitespace-nowrap">{formatBRL(e.valor)}</td>
                        <td className="py-2 pr-4 min-w-[280px]">
                          <div className="line-clamp-2">{e.descricao || "—"}</div>
                        </td>
                        <td className="py-2 pr-4 whitespace-nowrap">{e.documento || "—"}</td>
                        <td className="py-2 whitespace-nowrap">
                          {e.url_documento ? (
                            <a
                              className="text-emerald-700 hover:underline"
                              href={e.url_documento}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Abrir documento
                            </a>
                          ) : (
                            <span className="text-slate-400">—</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      ) : null}
    </div>
  );
}


