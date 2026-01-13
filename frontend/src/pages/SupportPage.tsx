import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

const PIX_KEY = "dinheirodopovobrasil@gmail.com";

function CopyButton({ text }: { text: string }) {
  const [status, setStatus] = useState<"idle" | "copied" | "error">("idle");

  async function onCopy() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus("copied");
      window.setTimeout(() => setStatus("idle"), 1500);
    } catch {
      setStatus("error");
      window.setTimeout(() => setStatus("idle"), 2000);
    }
  }

  return (
    <button
      type="button"
      onClick={onCopy}
      className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
    >
      {status === "copied" ? "Copiado!" : status === "error" ? "Falhou" : "Copiar"}
    </button>
  );
}

export function SupportPage() {
  const pixKey = useMemo(() => PIX_KEY, []);

  return (
    <div className="space-y-6">
      <div className="text-sm text-slate-500">
        <Link className="hover:underline" to="/">
          Início
        </Link>{" "}
        / Apoie
      </div>

      <div className="rounded-xl border border-emerald-100 bg-white p-5 shadow-sm">
        <div className="text-2xl font-semibold">Apoie o Dinheiro do povo</div>
        <div className="mt-2 text-sm text-emerald-900/70">
          Seu apoio ajuda a manter a infraestrutura e acelerar melhorias no portal de transparência.
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-emerald-100 bg-white p-5 shadow-sm">
          <div className="text-sm font-semibold">Pix (chave)</div>
          <div className="mt-1 text-sm text-slate-600">
            Chave Pix (e-mail):
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <code className="rounded-lg bg-slate-100 px-3 py-2 text-sm break-all">{pixKey}</code>
            <CopyButton text={pixKey} />
          </div>
          <div className="mt-3 text-xs text-slate-500">
            Dica: após copiar, cole no app do seu banco e confirme o destinatário antes de pagar.
          </div>
        </div>

        <div className="rounded-xl border border-emerald-100 bg-white p-5 shadow-sm">
          <div className="text-sm font-semibold">Transparência</div>
          <div className="mt-2 text-sm text-slate-600 space-y-2">
            <div>
              - O site é público e focado em **auditabilidade** (links, filtros e comprovantes quando disponíveis).
            </div>
            <div>
              - Indicadores são quantitativos e **não são acusação**.
            </div>
            <div>
              - A receita é usada para infra, ingestão contínua e novas análises.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

