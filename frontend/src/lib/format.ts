const WIB = "Asia/Jakarta";

function parseDate(value?: string | null): Date | null {
  if (!value) return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(trimmed)) return new Date(trimmed.replace(" ", "T") + "+07:00");
  if (/^\d{4}-\d{2}-\d{2}$/.test(trimmed)) return new Date(trimmed + "T12:00:00+07:00");
  const parsed = new Date(trimmed);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

export function formatWib(value?: string | null): string {
  const date = parseDate(value);
  if (!date) return "—";
  return new Intl.DateTimeFormat("id-ID", { timeZone: WIB, day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(date);
}
export function formatDate(value?: string | null): string {
  const date = parseDate(value);
  if (!date) return "—";
  return new Intl.DateTimeFormat("id-ID", { timeZone: WIB, day: "2-digit", month: "long", year: "numeric" }).format(date);
}
export function levelColor(level?: number | null): string {
  switch (level) {
    case 4: return "#D7261E";
    case 3: return "#C2410C";
    case 2: return "#A16207";
    case 1: return "#047857";
    default: return "#64748B";
  }
}
/** Warna terang untuk ikon dan legenda PETA (bidang besar, bukan teks). Teks tetap memakai levelColor yang lebih gelap. */
export function levelColorPeta(level?: number | null): string {
  switch (level) {
    case 4: return "#E5322B";
    case 3: return "#F2711C";
    case 2: return "#F2B705";
    case 1: return "#2EAE62";
    default: return "#8492A6";
  }
}
export function levelBg(level?: number | null): string {
  switch (level) {
    case 4: return "#FDE8E7";
    case 3: return "#FFF1E8";
    case 2: return "#FFEDD5";
    case 1: return "#ECFDF7";
    default: return "#F5F5F4";
  }
}
export function levelName(level?: number | null): string {
  switch (level) {
    case 4: return "Awas";
    case 3: return "Siaga";
    case 2: return "Waspada";
    case 1: return "Normal";
    default: return "Tidak diketahui";
  }
}
export function levelBadgeClass(level?: number | null): string {
  switch (level) {
    case 4: return "bg-awas-bg text-awas border-awas/20";
    case 3: return "bg-siaga-bg text-siaga border-siaga/20";
    case 2: return "bg-waspada-bg text-waspada border-waspada/20";
    case 1: return "bg-normal-bg text-normal border-normal/20";
    default: return "bg-unknown-bg text-unknown border-unknown/20";
  }
}
export function htmlToText(html?: string | null): string {
  if (!html) return "";
  if (typeof window === "undefined" || !window.DOMParser) return html.replace(/<[^>]+>/g, " ");
  const doc = new DOMParser().parseFromString(String(html), "text/html");
  return (doc.body.textContent || "").replace(/\s+\n/g, "\n").trim();
}
export function snippet(text?: string | null, length = 220): string {
  if (!text) return "";
  const clean = text.replace(/\s+/g, " ").trim();
  return clean.length <= length ? clean : clean.slice(0, length).trimEnd() + "…";
}
export function isoDateToday(): string { return new Intl.DateTimeFormat("en-CA", { timeZone: WIB }).format(new Date()); }
export function isoDateDaysAgo(days: number): string { const d = new Date(); d.setDate(d.getDate() - days); return new Intl.DateTimeFormat("en-CA", { timeZone: WIB }).format(d); }
export function formatClock(): string { return new Intl.DateTimeFormat("id-ID", { timeZone: WIB, hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(new Date()) + " WIB"; }
export function cn(...parts: Array<string | false | null | undefined>) { return parts.filter(Boolean).join(" "); }

export function numberOrDash(value?: number | null): string {
  return typeof value === "number" && Number.isFinite(value) ? value.toLocaleString("id-ID") : "—";
}
export function severityBadge(severity?: string | null): string {
  switch ((severity || "").toLowerCase()) {
    case "extreme": return "badge danger";
    case "severe": return "badge solid";
    case "moderate": return "badge warn";
    case "minor": return "badge info";
    default: return "badge";
  }
}
