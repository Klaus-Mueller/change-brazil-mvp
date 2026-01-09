import { ReactNode } from "react";
import { InfoTooltip } from "./InfoTooltip";

export function Card({
  title,
  value,
  sub,
  right,
  help,
}: {
  title: string;
  value: ReactNode;
  sub?: ReactNode;
  right?: ReactNode;
  help?: string;
}) {
  return (
    <div className="rounded-xl border border-emerald-100 bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-emerald-800/80">
            <span>{title}</span>
            {help ? <InfoTooltip text={help} /> : null}
          </div>
          <div className="mt-1 truncate text-2xl font-semibold text-slate-900">
            {value}
          </div>
          {sub ? <div className="mt-1 text-sm text-slate-600">{sub}</div> : null}
        </div>
        {right ? <div className="shrink-0">{right}</div> : null}
      </div>
    </div>
  );
}


