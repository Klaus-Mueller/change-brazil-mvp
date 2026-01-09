import { ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";

export function Layout({ children }: { children: ReactNode }) {
  const loc = useLocation();
  const isHome = loc.pathname === "/";
  const isBuscar = loc.pathname === "/buscar";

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
          </nav>
        </aside>

        <main className="flex-1">
          <header className="sticky top-0 z-10 border-b border-emerald-100 bg-white/75 backdrop-blur">
            <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
              <div className="flex items-center gap-2">
                <img
                  src="/img/icon.png"
                  alt=""
                  className="h-12 w-100 rounded-sm object-contain"
                  loading="lazy"
                />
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


