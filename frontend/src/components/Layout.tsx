import { Link, NavLink, Outlet } from "react-router-dom";
import { Clock, Menu, X } from "lucide-react";
import { useState } from "react";
import { BrandMark, BrandWordmark } from "./Brand";
import { cn } from "../lib/format";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";

type NavItem = { to: string; label: string; end?: boolean; menuSaja?: boolean };

const NAV: NavItem[] = [
  { to: "/app", label: "Ringkasan", end: true },
  { to: "/app/gunung", label: "Gunung api" },
  { to: "/app/jejak", label: "Apa yang berubah" },
  { to: "/app/cek-sop", label: "Cek SOP" },
  { to: "/app/peta", label: "Peta & cek titik" },
  { to: "/app/kajian", label: "Gerakan tanah" },
  { to: "/app/laporan", label: "Laporan VAR", menuSaja: true },
  { to: "/app/feed", label: "Untuk pengembang" },
  { to: "/app/metode", label: "Metode", menuSaja: true },
];

function useDataMode() {
  // Mode data dari /api/status (satu sumber kebenaran status), bukan /api/health.
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus, staleTime: 60_000 });
  const d: any = status.data?.data ?? {};
  const mode: string = d.mode || (status.isError ? "error" : "");
  const raw = d.ambilTerakhir as string | undefined;
  const fetchedAt = raw ? new Date(raw) : null;
  return { mode: mode === "live" ? "" : mode, fetchedAt, snapshotLabel: d.snapshotLabel as string | null, pesan: d.pesan as string | null };
}

function clock(d: Date | null) {
  if (!d) return "—";
  return new Intl.DateTimeFormat("id-ID", { timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit" }).format(d).replace(":", ".");
}

/** Header (desain.md §5.1). `dark` dipakai di Beranda, menyatu dengan hero. */
export function SiteHeader({ dark = false, nav = NAV }: { dark?: boolean; nav?: NavItem[] }) {
  const [open, setOpen] = useState(false);
  const linkBase = dark ? "text-krem/80 hover:text-krem" : "text-batu hover:text-hutan";
  return (
    <header className={cn("sticky top-0 z-40 print:hidden", dark ? "bg-hutan" : "border-b border-garis bg-kertas/95 backdrop-blur")}>
      <div className="mx-auto flex max-w-[1200px] items-center justify-between gap-3 px-5 py-4 sm:gap-6 md:px-8 xl:px-0">
        <Link to="/" className="flex shrink-0 items-center gap-3 whitespace-nowrap rounded-full" aria-label="Lensa MAGMA, ke beranda">
          <BrandMark light={dark} />
          <BrandWordmark light={dark} />
        </Link>
        <nav className="hidden items-center gap-0.5 xl:flex" aria-label="Navigasi utama">
          {nav.filter((n) => !n.menuSaja).map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => cn(
              "inline-flex min-h-[44px] items-center whitespace-nowrap rounded-full px-2.5 text-[14px] font-semibold transition-colors",
              isActive ? (dark ? "bg-lumut text-krem" : "bg-kutipan text-hutan") : linkBase,
            )}>{n.label}</NavLink>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <Link to="/app/lembar-desa" className="pill-btn gelap !hidden sm:!inline-flex !min-h-[44px] whitespace-nowrap !px-5 !text-[14px]">Cek desa</Link>
          <button
            className={cn("grid h-11 w-11 place-items-center rounded-full border xl:hidden", dark ? "border-krem/30 text-krem" : "border-garis text-hutan")}
            onClick={() => setOpen((v) => !v)}
            aria-label={open ? "Tutup menu" : "Buka menu"}
            aria-expanded={open}
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>
      {open ? (
        <nav className={cn("border-t px-5 pb-4 pt-2 xl:hidden", dark ? "border-lumut bg-hutan" : "border-garis bg-kertas")} onClick={() => setOpen(false)} aria-label="Navigasi utama">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => cn(
              "block rounded-[12px] px-4 py-3 text-[15px] font-semibold",
              isActive ? (dark ? "bg-lumut text-krem" : "bg-kutipan text-hutan") : linkBase,
            )}>{n.label}</NavLink>
          ))}
        </nav>
      ) : null}
    </header>
  );
}

/** Rel waktu (gaya Reboot Earth): garis tipis vertikal di sisi kanan layar. */
export function TimeRail({ dark = false }: { dark?: boolean }) {
  const { fetchedAt } = useDataMode();
  return (
    <div className="pointer-events-none fixed inset-y-0 right-0 z-30 hidden w-10 items-center justify-center 2xl:flex" aria-hidden="true">
      <div className={cn("absolute inset-y-24 left-1/2 w-px", dark ? "bg-krem/20" : "bg-garis")} />
      <div className={cn("relative px-1 py-3 text-[12px] font-medium [writing-mode:vertical-rl]", dark ? "bg-hutan text-krem/70" : "bg-embun text-batu")}>
        Data diambil {clock(fetchedAt)} WIB
      </div>
    </div>
  );
}

/** Banner Data Beku (desain.md §5.11). */
export function FrozenBanner() {
  const { mode, fetchedAt, snapshotLabel } = useDataMode();
  if (!mode) return null;
  const tanggal = fetchedAt ? fetchedAt.toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Jakarta" }) : "—";
  const text = mode === "beku"
    ? (snapshotLabel || `Data per ${tanggal}, ${clock(fetchedAt)} WIB. Akses API kompetisi telah berakhir, jadi data ini tidak diperbarui lagi. Cek MAGMA untuk informasi terkini.`)
    : "Status terkini tidak dapat diverifikasi, jadi status gunung api disembunyikan supaya tidak ada informasi lama yang terlihat baru. Lihat MAGMA untuk status terkini.";
  return (
    <div className="border-b border-garis bg-krem print:hidden" role="status">
      <div className="mx-auto flex max-w-[1200px] items-start gap-3 px-5 py-3 text-[14px] text-hutan md:px-8 xl:px-0">
        <Clock className="mt-0.5 h-4 w-4 shrink-0" />
        <span>{text} <a className="font-semibold text-tautan underline underline-offset-4" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer">magma.esdm.go.id</a></span>
      </div>
    </div>
  );
}

/** Pembatas garis kontur bergelombang (desain.md §3.4). */
export function ContourDivider({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 1200 40" preserveAspectRatio="none" className={cn("h-10 w-full", className)} aria-hidden="true">
      <g fill="none" stroke="#1F5A44" strokeOpacity=".35" strokeWidth="1.5" strokeLinecap="round">
        <path d="M0 14 C150 2 300 26 450 14 S750 2 900 14 S1100 26 1200 14" />
        <path d="M0 26 C150 14 300 38 450 26 S750 14 900 26 S1100 38 1200 26" />
      </g>
    </svg>
  );
}

/** Footer (desain.md §5.12). */
export function SiteFooter() {
  return (
    <footer className="kontur-bg bg-hutan text-krem print:hidden">
      <div className="mx-auto flex max-w-[1200px] flex-col gap-8 px-5 py-14 md:flex-row md:items-end md:justify-between md:px-8 xl:px-0">
        <div className="max-w-xl space-y-3">
          <div className="flex items-center gap-3"><BrandMark light className="h-9 w-9" /><BrandWordmark light /></div>
          <p className="pt-2 text-[16px] font-bold">Sumber: MAGMA Indonesia, PVMBG.</p>
          <p className="text-[14px] leading-[22px] text-krem/80">
            Lensa MAGMA bukan kanal peringatan resmi PVMBG. Untuk status dan rekomendasi terkini, selalu cek{" "}
            <a className="font-semibold text-pakis underline underline-offset-4" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer">magma.esdm.go.id</a>.
          </p>
        </div>
        <nav className="flex flex-wrap gap-x-6 gap-y-2 text-[14px] font-semibold" aria-label="Tautan kaki">
          <Link className="text-krem/80 hover:text-krem" to="/app/metode">Cara kerja</Link>
          <Link className="text-krem/80 hover:text-krem" to="/app/feed">Feed &amp; API</Link>
          <a className="text-krem/80 hover:text-krem" href="https://github.com/Dani461-dev/Magma-ESDM" target="_blank" rel="noreferrer">Kode sumber</a>
        </nav>
      </div>
    </footer>
  );
}

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-embun text-hutan">
      <SiteHeader />
      <FrozenBanner />
      <TimeRail />
      <main className="flex-1 px-5 py-8 md:px-8 xl:px-0">
        <div className="mx-auto max-w-[1200px]">
          <Outlet />
          {/* Atribusi wajib saat dicetak (header/footer disembunyikan di cetakan) */}
          <div className="mt-6 hidden border-t-2 border-black pt-3 text-[11pt] leading-snug text-black print:block">
            <strong>Sumber: MAGMA Indonesia, PVMBG.</strong> Lembar ini bukan peringatan resmi PVMBG. Cek MAGMA (magma.esdm.go.id) untuk status dan rekomendasi terkini.
          </div>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
