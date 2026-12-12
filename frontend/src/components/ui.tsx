import type { ReactNode } from "react";
import type { Volcano } from "../types";
import { levelColor, levelName, cn } from "../lib/format";
import { AlertTriangle, ArrowUpRight, Loader2 } from "lucide-react";

export function Spinner() {
  return <Loader2 className="h-5 w-5 animate-spin text-lumut" aria-label="Memuat" />;
}
export function Loading({ label = "Memuat data…" }: { label?: string }) {
  return <div className="flex items-center gap-3 rounded-[20px] border border-garis bg-kertas px-5 py-6 text-sm text-batu"><Spinner />{label}</div>;
}
export function ErrorBox({ error }: { error: unknown }) {
  const message = error instanceof Error ? error.message : String(error);
  return (
    <div className="rounded-[20px] border border-garis bg-krem px-5 py-4 text-sm text-hutan">
      <div className="flex items-center gap-2 font-semibold"><AlertTriangle className="h-4 w-4" />Kami belum bisa memuat data ini</div>
      <div className="mt-1 text-batu">{message.replace(/[.\s]+$/, "")}. Coba lagi dalam beberapa menit, atau cek langsung di MAGMA.</div>
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="rounded-[20px] border border-dashed border-line-strong bg-kertas px-5 py-8 text-center text-sm text-batu">{children}</div>;
}

/** Pita gelap pembuka halaman (desain.md §6.2): judul krem di atas latar hutan. */
export function PageHeader({ eyebrow, title, description, actions }: { eyebrow?: string; title: string; description?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="kontur-bg relative overflow-hidden rounded-[32px] bg-hutan px-6 py-8 text-krem sm:px-10 sm:py-10 print:hidden">
      <MountainSilhouette className="pointer-events-none absolute -right-6 bottom-0 hidden h-[78%] w-auto opacity-90 md:block" />
      <div className="relative flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-3xl space-y-3">
          {eyebrow ? <div className="text-sm font-medium text-krem/70">{eyebrow}</div> : null}
          <h1 className="font-display text-[36px] font-extrabold leading-[1.05] tracking-[-0.02em] text-krem sm:text-[56px]">{title}</h1>
          {description ? <p className="max-w-[72ch] text-[16px] leading-[26px] text-krem/80">{description}</p> : null}
        </div>
        {actions ? <div className="relative flex flex-wrap items-center gap-2">{actions}</div> : null}
      </div>
    </div>
  );
}

/** Siluet gunung berlapis + garis kontur, dekoratif. */
export function MountainSilhouette({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 420 220" className={className} aria-hidden="true" preserveAspectRatio="xMaxYMax meet">
      <path d="M0 220 L120 110 L170 140 L250 40 L300 90 L340 70 L420 140 L420 220 Z" fill="#1F5A44" />
      <path d="M250 40 L268 58 L258 62 L250 54 L242 63 L234 58 Z" fill="#F4EFDC" opacity=".85" />
      <path d="M0 220 L80 170 L160 190 L260 130 L360 175 L420 160 L420 220 Z" fill="#174A39" />
      <g fill="none" stroke="#FF7A1A" strokeOpacity=".35" strokeWidth="1.4" strokeLinecap="round">
        <path d="M150 150 C190 128 220 120 250 96 C280 120 310 130 360 150" />
        <path d="M190 120 C215 104 232 92 250 72 C268 92 290 106 320 120" />
      </g>
    </svg>
  );
}

/** Badge status MAGMA (desain.md §5.4): pill berwarna resmi, titik putih + teks level. */
export function LevelBadge({ volcano }: { volcano: Volcano }) {
  const text = volcano.statusText || "Status tidak tercantum";
  return <StatusPill level={volcano.level} text={text} title={`ga_status: ${volcano.levelNumeric ?? "—"}`} />;
}
export function LevelPill({ level, text }: { level?: number | null; text?: string | null }) {
  return <StatusPill level={level} text={text || levelName(level)} small />;
}
function StatusPill({ level, text, title, small }: { level?: number | null; text: string; title?: string; small?: boolean }) {
  if (level == null) {
    // desain.md §5.4: status tidak terverifikasi tidak boleh tampil sebagai status.
    return (
      <span title="Status terkini tidak dapat diverifikasi. Lihat MAGMA." className={cn("inline-flex items-center rounded-full border border-garis bg-kertas font-semibold text-batu", small ? "px-2.5 py-0.5 text-[12px]" : "px-3 py-1 text-[13px]")}>
        Status tidak dapat diverifikasi
      </span>
    );
  }
  return (
    <span
      title={title}
      className={cn("inline-flex items-center gap-2 rounded-full font-semibold text-white", small ? "px-2.5 py-0.5 text-[12px]" : "px-3 py-1 text-[13px]")}
      style={{ background: levelColor(level) }}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-white" />
      {text}
    </span>
  );
}

export function Stat({ value, label, tone }: { value: ReactNode; label: string; tone?: string }) {
  return (
    <div className="rounded-[20px] border border-garis bg-kertas px-5 py-4">
      <div className={cn("font-display text-[32px] font-extrabold leading-tight tracking-[-0.02em] text-hutan", tone)}>{value}</div>
      <div className="mt-1 text-sm text-batu">{label}</div>
    </div>
  );
}
export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("rounded-[20px] border border-garis bg-kertas", className)}>{children}</div>;
}
export function CardBody({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("p-6", className)}>{children}</div>;
}
export function SectionTitle({ title, sub, right }: { title: string; sub?: string; right?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h2 className="font-display text-[22px] font-bold leading-tight tracking-[-0.01em] text-hutan">{title}</h2>
        {sub ? <p className="mt-1 text-sm text-batu">{sub}</p> : null}
      </div>
      {right}
    </div>
  );
}
export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "red" | "green" | "amber" | "blue" }) {
  const map = {
    neutral: "bg-embun text-batu border-garis",
    red: "bg-kutipan text-lumut border-garis",
    green: "bg-kutipan text-lumut border-garis",
    amber: "bg-krem text-hutan border-garis",
    blue: "bg-info-bg text-tautan border-garis",
  };
  return <span className={cn("inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[12px] font-semibold", map[tone])}>{children}</span>;
}

/** Kartu Kutipan PVMBG (desain.md §5.2). Isi tidak boleh dipotong, diringkas, atau diterjemahkan. */
export function Kutipan({ children, atribut = "Teks asli PVMBG", href, gelap, besar, className }: {
  children: ReactNode; atribut?: ReactNode; href?: string | null; gelap?: boolean; besar?: boolean; className?: string;
}) {
  return (
    <figure className={cn("kutipan-resmi", gelap && "gelap", className)} data-verbatim="true">
      <figcaption className="kutipan-atribut">{atribut}</figcaption>
      <blockquote className={cn("mt-3", besar && "!text-[24px] !leading-[38px]")}>{children}</blockquote>
      {href ? (
        <a href={href} target="_blank" rel="noreferrer" className={cn("mt-4 inline-flex items-center gap-1 text-sm font-semibold underline underline-offset-4", gelap ? "text-pakis" : "text-tautan")}>
          Baca laporan lengkap di MAGMA <ArrowUpRight className="h-4 w-4" />
        </a>
      ) : null}
    </figure>
  );
}

/** Label Informasi Turunan (desain.md §5.3). */
export function LabelTurunan({ children }: { children?: ReactNode }) {
  return <span className="label-turunan">{children || "Informasi turunan Lensa, bukan informasi resmi PVMBG"}</span>;
}
