import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

const CONTACT_EMAIL = "dinheirodopovobrasil@gmail.com";

function encodeMailto(s: string) {
  return encodeURIComponent(s).replace(/%20/g, "+");
}

export function ContactPage() {
  const [nome, setNome] = useState("");
  const [assunto, setAssunto] = useState("");
  const [mensagem, setMensagem] = useState("");

  const mailtoHref = useMemo(() => {
    const subject = assunto?.trim() ? assunto.trim() : "Contato — Dinheiro do povo";
    const bodyLines = [
      "Olá!",
      "",
      `Nome: ${nome || "—"}`,
      "",
      "Mensagem:",
      mensagem || "—",
      "",
      "Enviado via formulário do Dinheiro do povo.",
    ];
    const body = bodyLines.join("\n");
    return `mailto:${CONTACT_EMAIL}?subject=${encodeMailto(subject)}&body=${encodeMailto(body)}`;
  }, [nome, assunto, mensagem]);

  return (
    <div className="space-y-6">
      <div className="text-sm text-slate-500">
        <Link className="hover:underline" to="/">
          Início
        </Link>{" "}
        / Contato
      </div>

      <div className="rounded-xl border border-emerald-100 bg-white p-6 shadow-sm">
        <div className="text-2xl font-semibold">Contato</div>
        <div className="mt-2 text-sm text-emerald-900/70">
          Quer sugerir melhorias, corrigir dados, enviar ideias ou pedir uma análise? Fale com a gente.
        </div>

        <div className="mt-4 rounded-lg border border-emerald-100 bg-emerald-50 p-3 text-sm">
          <div className="text-xs uppercase tracking-wide text-slate-500">Email</div>
          <div className="mt-1 font-medium text-emerald-950">{CONTACT_EMAIL}</div>
        </div>

        <div className="mt-6 grid gap-3">
          <label className="text-sm font-medium text-slate-700">
            Seu nome (opcional)
            <input
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
              placeholder="Ex.: Maria"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            Assunto
            <input
              value={assunto}
              onChange={(e) => setAssunto(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
              placeholder="Ex.: Sugestão de melhoria / Correção de dado / Parceria"
            />
          </label>

          <label className="text-sm font-medium text-slate-700">
            Mensagem
            <textarea
              value={mensagem}
              onChange={(e) => setMensagem(e.target.value)}
              className="mt-1 h-40 w-full resize-y rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200"
              placeholder="Escreva sua mensagem…"
            />
          </label>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <a
              href={mailtoHref}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
            >
              Abrir email para enviar
            </a>
            <div className="text-xs text-slate-500">
              Isso abre seu app de email (Gmail/Outlook etc.) com a mensagem preenchida.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}


