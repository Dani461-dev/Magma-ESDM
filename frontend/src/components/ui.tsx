import type { ReactNode } from "react";
import type { Volcano } from "../types";
import { levelBadgeClass, levelColor, levelName, cn } from "../lib/format";
import { AlertTriangle, Loader2 } from "lucide-react";

export function Spinner() {
  return <Loader2 className="h-5 w-5 animate-spin text-primary" aria-label="Memuat" />;
}
export function Loading({ label = "Memuat data…" }: { label?: string }) {
  return <div className="flex items-center gap-3 rounded-xl border border-line bg-white px-4 py-6 text-sm text-muted"><Spinner />{label}</div>;
}
export function ErrorBox({ error }: { error: unknown }) {
  const message = error instanceof Error ? error.message : String(error);
  return (
    <div className="rounded-xl border border-awas/20 bg-awas-bg px-4 py-4 text-sm text-awas">
      <div className="flex items-center gap-2 font-semibold"><AlertTriangle className="h-4 w-4" />Gagal memuat data</div>
      <div className="mt-1 text-[#7A1D18]">{message}</div>
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="rounded-xl border border-dashed border-line-strong bg-surface-dim px-4 py-8 text-center text-sm text-muted">{children}</div>;
}
export function PageHeader({ eyebrow, title, description, actions }: { eyebrow?: string; title: string; description?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="space-y-1.5">
        {eyebrow ? <span className="inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.18em] text-primary">{eyebrow}</span> : null}
        <h1 className="text-3xl font-extrabold tracking-tight text-ink">{title}</h1>
        {description ? <p className="max-w-3xl text-sm leading-6 text-muted">{description}</p> : null}
      </div>
      {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
    </div>
  );
}
export function LevelBadge({ volcano }: { volcano: Volcano }) {
  const text = volcano.statusText || "Status tidak tercantum";
  return (
    <span className={cn("inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-semibold", levelBadgeClass(volcano.level))} title={`ga_status: ${volcano.levelNumeric ?? "—"}`}>
      <span className="h-2 w-2 rounded-full" style={{ background: levelColor(volcano.level) }} />
      {text}
    </span>
  );
}
export function Stat({ value, label, tone }: { value: ReactNode; label: string; tone?: string }) {
  return (
    <div className="rounded-2xl border border-line bg-white px-5 py-4 shadow-[0_1px_2px_rgba(31,26,23,.04)]">
      <div className={cn("text-3xl font-extrabold tracking-tight text-ink", tone)}>{value}</div>
      <div className="mt-1 text-sm text-muted">{label}</div>
    </div>
  );
}
export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("rounded-2xl border border-line bg-white shadow-[0_1px_2px_rgba(31,26,23,.04)]", className)}>{children}</div>;
}
export function CardBody({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("p-5", className)}>{children}</div>;
}
export function SectionTitle({ title, sub, right }: { title: string; sub?: string; right?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 className="text-lg font-bold tracking-tight text-ink">{title}</h2>
        {sub ? <p className="mt-0.5 text-sm text-muted">{sub}</p> : null}
      </div>
      {right}
    </div>
  );
}
export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "red" | "green" | "amber" | "blue" }) {
  const map = { neutral: "bg-surface-dim text-muted border-line", red: "bg-primary-soft text-primary border-primary/15", green: "bg-normal-bg text-normal border-normal/20", amber: "bg-waspada-bg text-waspada border-waspada/20", blue: "bg-info-bg text-info border-info/20" };
  return <span className={cn("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold", map[tone])}>{children}</span>;
}
export function LevelPill({ level, text }: { level?: number | null; text?: string | null }) {
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold", levelBadgeClass(level))}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: levelColor(level) }} />
      {text || levelName(level)}
    </span>
  );
}
