import { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";

export function Layout({ children }: { children: ReactNode }) {
  const loc = useLocation();
  const isHome = loc.pathname === "/";
  const isBuscar = loc.pathname === "/buscar";
  const isSobre = loc.pathname === "/sobre";
  const isContato = loc.pathname === "/contato";
  const isApoie = loc.pathname === "/apoie";

  return (
    <div className="min-h-screen">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 flex-col border-r border-emerald-900/30 bg-emerald-950 p-4 text-emerald-50 md:flex">
          <div className="mb-6">
            <Link to="/" className="flex items-center gap-3 text-lg font-semibold tracking-tight hover:text-white">
              <img
                src="/img/logo.png"
                alt="Dinheiro do povo"
                className="h-160 w-160 rounded-lg bg-emerald-50 object-contain"
                loading="lazy"
              />
            </Link>
            <div className="w-full text-center text-md text-emerald-200/80">
              Transparência • Liberdade pública
            </div>
          </div>
          <nav className="space-y-1">
            <Link
              to="/"
              className={[
                "block rounded-md px-3 py-2 text-sm",
                isHome
                  ? "bg-emerald-900/60 font-medium"
                  : "hover:bg-emerald-900/30",
              ].join(" ")}
            >
              Visão geral
            </Link>
            <Link
              to="/buscar"
              className={[
                "block rounded-md px-3 py-2 text-sm",
                isBuscar
                  ? "bg-emerald-900/60 font-medium"
                  : "hover:bg-emerald-900/30",
              ].join(" ")}
            >
              Buscar deputado
            </Link>
            <div className="pt-2">
              <div className="px-3 pb-1 text-[10px] font-medium uppercase tracking-wide text-emerald-200/70">
                Projeto
              </div>
              <Link
                to="/apoie"
                className={[
                  "block rounded-md px-3 py-2 text-sm",
                  isApoie ? "bg-emerald-900/60 font-medium" : "hover:bg-emerald-900/30",
                ].join(" ")}
              >
                Apoie (Pix)
              </Link>
              <Link
                to="/sobre"
                className={[
                  "block rounded-md px-3 py-2 text-sm",
                  isSobre
                    ? "bg-emerald-900/60 font-medium"
                    : "hover:bg-emerald-900/30",
                ].join(" ")}
              >
                Sobre
              </Link>
              <Link
                to="/contato"
                className={[
                  "block rounded-md px-3 py-2 text-sm",
                  isContato
                    ? "bg-emerald-900/60 font-medium"
                    : "hover:bg-emerald-900/30",
                ].join(" ")}
              >
                Contato
              </Link>
            </div>
          </nav>
        </aside>

        <main className="flex-1">
          <header className="sticky top-0 z-10 border-b border-emerald-100 bg-white/75 backdrop-blur">
            <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
              <div className="flex items-center gap-2">
                <Link to="/">
                
                <img
                  src="/img/icon.png"
                  alt=""
                  className="h-12 w-100 rounded-sm object-contain"
                  loading="lazy"
                />
                </Link>
                <Link to="/" className="font-medium text-slate-900 hover:text-emerald-900">
                  Dinheiro do povo
                </Link>
              </div>
            </div>
          </header>

          <div className="mx-auto max-w-6xl px-4 py-6">{children}</div>
        </main>
      </div>
    </div>
  );
}


