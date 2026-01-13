import { Link } from "react-router-dom";

export function AboutPage() {
  return (
    <div className="space-y-6">
      <div className="text-sm text-slate-500">
        <Link className="hover:underline" to="/">
          Início
        </Link>{" "}
        / Sobre
      </div>

      <div className="rounded-xl border border-emerald-100 bg-white p-6 shadow-sm">
        <div className="text-2xl font-semibold">Sobre nós</div>
        <div className="mt-2 text-sm text-emerald-900/70">
          O <span className="font-semibold">Dinheiro do povo</span> existe para tornar o uso de dinheiro público
          <span className="font-semibold"> mais fácil de entender</span> e
          <span className="font-semibold"> mais simples de auditar</span>.
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-emerald-100 bg-emerald-50 p-4">
            <div className="text-sm font-semibold text-emerald-950">Nossa visão</div>
            <div className="mt-2 text-sm text-slate-700">
              Transparência que vira ação: qualquer pessoa deve conseguir verificar, em poucos cliques, para onde vai
              a verba pública — com contexto, dados oficiais e links de auditoria.
            </div>
          </div>
          <div className="rounded-xl border border-emerald-100 bg-emerald-50 p-4">
            <div className="text-sm font-semibold text-emerald-950">Nossos princípios</div>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
              <li>
                <span className="font-medium">Dados oficiais</span>: usamos fontes públicas e documentadas.
              </li>
              <li>
                <span className="font-medium">Auditabilidade</span>: priorizamos links e trilhas de verificação.
              </li>
              <li>
                <span className="font-medium">Sem acusação</span>: indicadores são quantitativos e explicáveis.
              </li>
              <li>
                <span className="font-medium">Clareza</span>: linguagem acessível, com metodologia simples.
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
          <div className="font-semibold">Como funciona</div>
          <div className="mt-1">
            O projeto analisa dados públicos disponiveis para toda sociedade através de API da câmara dos deputados e gera dashboards e páginas de auditoria (por fornecedor e por
            tipo), incluindo links para comprovantes quando disponíveis.
          </div>
        </div>
      </div>
    </div>
  );
}


