export function InfoTooltip({ text }: { text: string }) {
  return (
    <span className="relative inline-flex items-center align-middle">
      <span className="group relative inline-flex">
        <span
          className="inline-flex h-5 w-5 cursor-help items-center justify-center rounded-full border border-emerald-200 bg-emerald-50 text-[11px] font-bold text-emerald-800"
          aria-label={text}
          title={text}
        >
          i
        </span>
        <span className="pointer-events-none absolute left-1/2 top-full z-20 mt-2 hidden w-72 -translate-x-1/2 rounded-lg border border-emerald-100 bg-white p-2 text-xs text-slate-700 shadow-lg group-hover:block">
          {text}
        </span>
      </span>
    </span>
  );
}


