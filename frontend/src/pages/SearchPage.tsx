import { FormEvent, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ApiError, searchDeputies } from "../api/client";
import { Spinner } from "../components/Spinner";
import { lastFullYear } from "../utils/date";

export function SearchPage() {
  const nav = useNavigate();
  const defaultAno = useMemo(() => lastFullYear(), []);

  const [nome, setNome] = useState("");
  const [limit, setLimit] = useState(15);
  const [ano, setAno] = useState(defaultAno);
  const [mes, setMes] = useState<number | "">("");

  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [results, setResults] = useState<
    Array<{ id: number; nome: string; partido?: string | null; uf?: string | null; foto?: string | null }>
  >([]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setErr(null);
    setLoading(true);
    try {
      const data = await searchDeputies(nome.trim(), limit);
      setResults(data.results || []);
    } catch (e2) {
      const msg = e2 instanceof ApiError ? e2.message : String(e2);
      setErr(msg);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
        <div className="mb-1 text-lg font-semibold">Buscar deputado</div>
        <div className="mb-3 text-sm text-emerald-900/70">
          Dados públicos oficiais para transparência e controle social.
        </div>
        <form onSubmit={onSubmit} className="grid gap-3 md:grid-cols-12">
          <div className="md:col-span-6">
            <label className="block text-sm font-medium text-slate-700">Nome</label>
            <input
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder='Ex.: "Maria"'
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Limit</label>
            <input
              type="number"
              min={1}
              max={200}
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value || 15))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Ano</label>
            <input
              type="number"
              min={1900}
              max={2100}
              value={ano}
              onChange={(e) => setAno(Number(e.target.value || defaultAno))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </div>

          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Mês (opcional)</label>
            <input
              type="number"
              min={1}
              max={12}
              value={mes}
              onChange={(e) => {
                const v = e.target.value;
                setMes(v ? Number(v) : "");
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
            />
          </div>

          <div className="md:col-span-12">
            <button
              type="submit"
              disabled={!nome.trim() || loading}
              className="inline-flex items-center rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
            >
              {loading ? "Buscando..." : "Buscar"}
            </button>
            <span className="ml-3 text-sm text-slate-500">
              Dica: clique em um resultado para abrir o dashboard com o período selecionado.
            </span>
          </div>
        </form>
        {err ? <div className="mt-3 text-sm text-red-600">{err}</div> : null}
      </div>

      <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <div className="text-sm font-semibold text-slate-900">Resultados</div>
          {loading ? <Spinner /> : null}
        </div>
        {results.length === 0 ? (
          <div className="text-sm text-slate-500">Nenhum resultado ainda. Faça uma busca acima.</div>
        ) : (
          <div className="divide-y divide-slate-200">
            {results.map((r) => (
              <button
                key={r.id}
                onClick={() => {
                  const qp = new URLSearchParams();
                  qp.set("ano", String(ano));
                  if (mes) qp.set("mes", String(mes));
                  nav(`/deputados/${r.id}?${qp.toString()}`);
                }}
                className="flex w-full items-center gap-3 rounded-lg px-2 py-3 text-left hover:bg-emerald-50"
              >
                <div className="h-10 w-10 overflow-hidden rounded-full bg-slate-200">
                  {r.foto ? <img src={r.foto} alt={r.nome} className="h-10 w-10 object-cover" /> : null}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{r.nome}</div>
                  <div className="text-xs text-slate-500">
                    {r.partido || "—"} • {r.uf || "—"} • id {r.id}
                  </div>
                </div>
                <div className="text-xs font-medium text-emerald-700">Abrir →</div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}


