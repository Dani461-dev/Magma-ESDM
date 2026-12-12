import type { Meta } from "../types";
import { formatWib } from "../lib/format";
import { AlertCircle, ShieldCheck } from "lucide-react";

export function StaleBanner({ meta }: { meta: Meta & { mode?: string } }) {
  const stale = (meta as any).isStale || (meta as any).snapshot || (meta as any).mode === "beku";
  if (!stale) return null;
  const text = (meta as any).banner || (meta as any).snapshotLabel || (meta as any).mode === "beku"
    ? "Mode beku: data terakhir yang terverifikasi ditampilkan. Cek MAGMA untuk kondisi terkini."
    : "Data ini berasal dari cache dan mungkin bukan kondisi terkini.";
  return (
    <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
      <div>{text}</div>
    </div>
  );
}

export function DataMeta({ meta, publishedAt }: { meta: Meta & { mode?: string }; publishedAt?: string | null }) {
  const modeRaw = (meta as any).mode || (meta.isStale ? "cache" : "live");
  const mode = modeRaw === "live" ? "" : modeRaw;
  const modeTone = mode === "beku" ? "text-red-700 bg-red-50 border-red-200" : "text-amber-700 bg-amber-50 border-amber-200";
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-[#F0DEDB] bg-[#FCF7F6] px-4 py-3 text-xs text-[#6B6560]">
      <span className="inline-flex items-center gap-1.5 font-semibold text-[#1F1A17]"><ShieldCheck className="h-3.5 w-3.5 text-[#D83A2F]" />Sumber: {(meta as any).sumber || meta.source}</span>
      {mode ? <span className={`inline-flex rounded-full border px-2 py-0.5 font-semibold uppercase tracking-wide ${modeTone}`}>{mode}</span> : null}
      <span>Diambil: {formatWib((meta as any).diambil || meta.fetchedAt)}</span>
      {publishedAt || (meta as any).diterbitkan ? <span>Terbit: {formatWib(publishedAt || (meta as any).diterbitkan)}</span> : null}
      <span className="text-[#9A4A44]">{(meta as any).disclaimer || meta.disclaimer}</span>
    </div>
  );
}

export function DerivedNote({ label }: { label?: string | null }) {
  return <span className="inline-flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">ⓘ {label || "Informasi turunan Lensa, bukan informasi resmi PVMBG"}</span>;
}
