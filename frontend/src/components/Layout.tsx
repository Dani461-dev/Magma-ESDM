import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { ArrowRight, Clock, Code2, Menu, Pause, Play, Rss, Search, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { cn } from "../lib/format";
import { useQuery } from "@tanstack/react-query";
import { api, API_BASE } from "../lib/api";

type NavItem = { to: string; label: string; end?: boolean; menuSaja?: boolean };

const NAV: NavItem[] = [
  { to: "/app/kajian", label: "Gerakan Tanah" },
  { to: "/app/gunung", label: "Gunung Api" },
  { to: "/app/lembar-desa", label: "Lembar Cetak" },
  { to: "/app/jejak", label: "Apa yang Berubah" },
  { to: "/app/cek-sop", label: "Cek SOP" },
  { to: "/app/ikuti", label: "Tempat Saya" },
  { to: "/app", label: "Ringkasan", end: true },
  { to: "/app/peta", label: "Peta & Cek Titik", menuSaja: true },
  { to: "/app/laporan", label: "Laporan Harian", menuSaja: true },
  { to: "/app/gerakan-tanah", label: "Laporan Gerakan Tanah", menuSaja: true },
  { to: "/app/feed", label: "Untuk Pengembang", menuSaja: true },
  { to: "/app/metode", label: "Cara Kerja", menuSaja: true },
  { to: "/app/bpbd", label: "Petugas BPBD", menuSaja: true },
];

/** Menu beranda (desain.md v2 §6). */
export const NAV_BERANDA: NavItem[] = [
  { to: "/app/kajian", label: "Gerakan Tanah" },
  { to: "/app/gunung", label: "Gunung Api" },
  { to: "/app/lembar-desa", label: "Lembar Cetak" },
  { to: "/app/jejak", label: "Apa yang Berubah" },
];

function useDataMode() {
  // Mode data dari /api/status (satu sumber kebenaran status), bukan /api/health.
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus, staleTime: 60_000 });
  const d: any = status.data?.data ?? {};
  const mode: string = d.mode || (status.isError ? "error" : "");
  const raw = d.ambilTerakhir as string | undefined;
  const fetchedAt = raw ? new Date(raw) : null;
  return { mode: mode === "live" ? "" : mode, fetchedAt, snapshotLabel: d.snapshotLabel as string | null, volcanoes: (d.volcanoes ?? []) as any[] };
}

function clock(d: Date | null) {
  if (!d) return "";
  return new Intl.DateTimeFormat("id-ID", { timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit" }).format(d).replace(":", ".");
}

function LogoPill() {
  return (
    <Link to="/" className="kaca flex h-[52px] shrink-0 items-center gap-2.5 whitespace-nowrap rounded-full pl-1.5 pr-5" aria-label="Lensa MAGMA, ke beranda">
      <img src="./logo.jpeg" alt="" className="h-10 w-10 rounded-full object-cover" />
      <span className="text-[14px] font-extrabold tracking-[0.04em] text-tinta">LENSA MAGMA</span>
    </Link>
  );
}

/** Pencarian gunung api dan desa. Dialog asli: Escape menutup, fokus terkunci di dalamnya. */
function CariDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const navigate = useNavigate();
  const { volcanoes } = useDataMode();
  const [q, setQ] = useState("");
  const [desaQ, setDesaQ] = useState("");
  const desa = useQuery({ queryKey: ["desa", desaQ], queryFn: () => api.desa(desaQ), enabled: desaQ.length >= 3, retry: false });

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (open && !el.open) el.showModal();
    if (!open && el.open) el.close();
  }, [open]);

  const cocok = useMemo(() => {
    const t = q.trim().toLowerCase();
    if (t.length < 2) return [];
    return volcanoes.filter((v) => String(v.name).toLowerCase().includes(t) || String(v.code).toLowerCase() === t).slice(0, 6);
  }, [q, volcanoes]);
  const desaRows: any[] = (desa.data?.data as any)?.hasil ?? [];

  const pergi = (to: string) => { onClose(); navigate(to); };

  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => { if (e.target === ref.current) onClose(); }} className="m-auto mt-24 w-[min(640px,calc(100vw-32px))] rounded-[24px] border border-white bg-panel p-0 text-tinta shadow-[var(--shadow-melayang)] backdrop:bg-tinta/30 backdrop:backdrop-blur-sm" aria-label="Cari gunung api atau desa">
      <form className="flex items-center gap-2 border-b border-garis p-3" onSubmit={(e) => { e.preventDefault(); setDesaQ(q.trim()); }}>
        <Search className="ml-2 h-5 w-5 shrink-0 text-hijau" />
        <label htmlFor="cari-global" className="sr-only">Nama gunung api atau desa</label>
        <input id="cari-global" type="search" autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Nama gunung api atau desa" className="min-w-0 flex-1 !border-0 !bg-transparent !px-2 !text-[16px] focus:!outline-none" />
        <button type="submit" className="btn-semua">Cari desa</button>
        <button type="button" onClick={onClose} className="grid h-11 w-11 place-items-center rounded-full hover:bg-pasir" aria-label="Tutup pencarian"><X className="h-5 w-5" /></button>
      </form>
      <div className="max-h-[60vh] overflow-auto p-3 text-[15px]">
        {q.trim().length < 2 ? <p className="px-3 py-2 text-tinta-2">Ketik minimal 2 huruf. Gunung api muncul langsung; tekan Cari desa untuk mencari desa.</p> : null}
        {cocok.length ? (
          <ul aria-label="Gunung api">
            {cocok.map((v) => (
              <li key={v.code}>
                <button type="button" onClick={() => pergi(`/app/gunung/${v.code}`)} className="flex min-h-[44px] w-full items-center justify-between rounded-[12px] px-3 text-left hover:bg-pasir">
                  <span><b>{v.name}</b> <span className="text-tinta-2">· {v.province || "Gunung api"}</span></span>
                  <ArrowRight className="h-4 w-4 text-hijau" />
                </button>
              </li>
            ))}
          </ul>
        ) : q.trim().length >= 2 ? <p className="px-3 py-2 text-tinta-2">Tidak ada gunung api bernama "{q.trim()}".</p> : null}
        {desaQ.length >= 3 ? (
          <div className="mt-2 border-t border-garis pt-2">
            {desa.isLoading ? <p className="px-3 py-2 text-tinta-2">Mencari desa…</p>
              : desa.isError ? <p className="px-3 py-2 text-tinta-2">Pencarian desa belum bisa dipakai saat ini. <button type="button" className="font-semibold text-hijau-tua underline" onClick={() => pergi("/app/lembar-desa")}>Isi koordinat langsung</button>.</p>
              : desaRows.length === 0 ? <p className="px-3 py-2 text-tinta-2">Desa "{desaQ}" belum ditemukan di data desa Lensa. <button type="button" className="font-semibold text-hijau-tua underline" onClick={() => pergi("/app/lembar-desa")}>Isi koordinat langsung</button>.</p>
              : (
                <ul aria-label="Desa">
                  {desaRows.slice(0, 6).map((r) => (
                    <li key={r.kode}>
                      <button type="button" onClick={() => pergi(`/app/lembar-desa?${new URLSearchParams(r.lat != null && r.lon != null ? { lat: String(r.lat), lon: String(r.lon), nama: r.nama, kabupaten: r.kabupaten || "" } : { nama: r.nama, kabupaten: r.kabupaten || "" })}`)} className="flex min-h-[44px] w-full items-center justify-between rounded-[12px] px-3 text-left hover:bg-pasir">
                        <span><b>{r.nama}</b> <span className="text-tinta-2">· Kec. {r.kecamatan}, {r.kabupaten}</span></span>
                        <ArrowRight className="h-4 w-4 text-hijau" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
          </div>
        ) : null}
      </div>
    </dialog>
  );
}

/** Menu bar melayang (desain.md v2 §5.1). */
export function SiteHeader({ nav = NAV }: { nav?: NavItem[]; dark?: boolean }) {
  const [open, setOpen] = useState(false);
  const [cari, setCari] = useState(false);
  return (
    <header className="sticky top-4 z-40 mt-4 px-4 print:hidden md:px-8">
      <div className="mx-auto flex max-w-[1240px] items-center justify-between gap-3">
        <LogoPill />
        <nav className="kaca hidden h-[52px] items-center gap-1 rounded-full p-1.5 min-[1400px]:flex" aria-label="Navigasi utama">
          {nav.filter((n) => !n.menuSaja).map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => cn(
              "inline-flex h-10 items-center whitespace-nowrap rounded-full px-4 text-[14px] font-semibold transition-colors",
              isActive ? "bg-kartu text-hijau-tua shadow-[inset_0_1px_2px_rgba(15,23,42,.08),0_1px_2px_rgba(15,23,42,.06)]" : "text-tinta hover:text-hijau-tua",
            )}>{n.label}</NavLink>
          ))}
        </nav>
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => setCari(true)} className="kaca grid h-[52px] w-[52px] place-items-center rounded-full text-tinta" aria-label="Cari gunung api atau desa">
            <Search className="h-5 w-5" />
          </button>
          <Link to="/app/lembar-desa" className="btn-utama !hidden whitespace-nowrap !pr-2 sm:!inline-flex">
            Cek Desa Saya <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span>
          </Link>
          <button type="button" className="kaca grid h-[52px] w-[52px] place-items-center rounded-full text-tinta min-[1400px]:hidden" onClick={() => setOpen((v) => !v)} aria-label={open ? "Tutup menu" : "Buka menu"} aria-expanded={open}>
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>
      {open ? (
        <nav className="kaca mx-auto mt-2 max-w-[1240px] rounded-[24px] p-2 min-[1400px]:hidden" onClick={() => setOpen(false)} aria-label="Navigasi utama">
          {[...nav, ...(nav === NAV ? [] : NAV.filter((n) => !nav.some((m) => m.to === n.to)))].map((n) => (
            <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => cn("block rounded-[16px] px-4 py-3 text-[15px] font-semibold", isActive ? "bg-kartu text-hijau-tua" : "text-tinta")}>{n.label}</NavLink>
          ))}
        </nav>
      ) : null}
      <CariDialog open={cari} onClose={() => setCari(false)} />
    </header>
  );
}

/** Banner data beku/usang: strip tipis selebar layar di paling atas, teks bergeser pelan (dapat dijeda). */
export function FrozenBanner() {
  const { mode, fetchedAt } = useDataMode();
  const [jeda, setJeda] = useState(false);
  if (!mode) return null;
  const tanggal = fetchedAt ? fetchedAt.toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Jakarta" }) : "";
  const text = mode === "beku"
    ? `Data per ${tanggal}, ${clock(fetchedAt)} WIB. Akses API kompetisi telah berakhir. Cek MAGMA untuk informasi terkini.`
    : mode === "cache" && fetchedAt
      ? `Peringatan: data berhenti diperbarui pada ${tanggal}, pukul ${clock(fetchedAt)} WIB. Status di bawah bisa sudah berubah; jangan dipakai untuk keputusan darurat. Cek MAGMA untuk informasi terkini.`
      : "Kami belum bisa memuat status terbaru dan belum ada data tersimpan. Lihat MAGMA.";
  // Beku (arsip yang memang diharapkan) oranye tua; data usang atau tidak ada data merah. Kontras teks putih >= 6:1.
  const warna = mode === "beku" ? "bg-[#9A3412]" : "bg-[#B91C1C]";
  const butir = (sembunyi: boolean) => (
    <span className="inline-block px-10" aria-hidden={sembunyi || undefined}>
      {text}{" "}
      <a className="font-semibold underline underline-offset-4" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer" tabIndex={sembunyi ? -1 : undefined}>magma.esdm.go.id</a>
    </span>
  );
  return (
    <div className={cn("w-full text-white print:hidden", warna)} role="status">
      <div className="mx-auto flex max-w-[1480px] items-center gap-3 px-4 py-2 text-[14px] leading-[22px] md:px-8">
        <Clock className="h-4 w-4 shrink-0" aria-hidden="true" />
        <div className="marquee min-w-0 flex-1">
          <div className="marquee-isi" data-jeda={jeda} style={{ ["--durasi" as string]: `${Math.max(24, Math.round(text.length * 0.2))}s` }}>
            {butir(false)}
            <span className="marquee-salinan">{butir(true)}</span>
          </div>
        </div>
        <button type="button" onClick={() => setJeda((v) => !v)} className="marquee-tombol grid h-7 w-7 shrink-0 place-items-center rounded-full border border-white/50 hover:bg-white/15" aria-label={jeda ? "Jalankan teks berjalan" : "Jeda teks berjalan"}>
          {jeda ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
        </button>
      </div>
    </div>
  );
}

/** Rel waktu lama; tidak dipakai di desain v2, dipertahankan agar impor lama tetap valid. */
export function TimeRail(_: { dark?: boolean }) {
  return null;
}

/** Pembatas garis kontur bergelombang. */
export function ContourDivider({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 1200 40" preserveAspectRatio="none" className={cn("h-10 w-full", className)} aria-hidden="true">
      <g fill="none" stroke="#2563EB" strokeOpacity=".25" strokeWidth="1.5" strokeLinecap="round">
        <path d="M0 14 C150 2 300 26 450 14 S750 2 900 14 S1100 26 1200 14" />
        <path d="M0 26 C150 14 300 38 450 26 S750 14 900 26 S1100 38 1200 26" />
      </g>
    </svg>
  );
}

/** Footer satu baris + atribusi wajib (desain.md v2 §5.10). */
export function SiteFooter() {
  return (
    <footer className="px-4 pb-10 pt-6 print:hidden md:px-8">
      <div className="mx-auto max-w-[1240px] border-t border-garis pt-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <span className="flex items-center gap-2.5"><img src="./logo.jpeg" alt="" className="h-9 w-9 rounded-full object-cover" /><span className="text-[14px] font-extrabold tracking-[0.04em]">LENSA MAGMA</span></span>
            <span className="text-[14px] text-tinta-2">Rekomendasi resmi, mudah diikuti.</span>
          </div>
          <nav className="tautan-kaki flex flex-wrap gap-x-6 text-[14px] font-semibold" aria-label="Tautan kaki">
            <Link className="hover:text-hijau-tua" to="/app/gunung">Gunung Api</Link>
            <Link className="hover:text-hijau-tua" to="/app/kajian">Gerakan Tanah</Link>
            <Link className="hover:text-hijau-tua" to="/app/peta">Peta &amp; Cek Titik</Link>
            <Link className="hover:text-hijau-tua" to="/app/laporan">Laporan Harian</Link>
            <Link className="hover:text-hijau-tua" to="/app/metode">Cara Kerja</Link>
            <Link className="hover:text-hijau-tua" to="/app/feed">API</Link>
            <Link className="hover:text-hijau-tua" to="/app/ikuti">Tempat Saya</Link>
            <Link className="hover:text-hijau-tua" to="/app/bpbd">Masuk Petugas BPBD</Link>
          </nav>
          <div className="flex gap-2">
            <a className="kaca grid h-11 w-11 place-items-center rounded-full" href="https://github.com/Dani461-dev/Magma-ESDM" target="_blank" rel="noreferrer" aria-label="Kode sumber di GitHub"><Code2 className="h-5 w-5" /></a>
            <a className="kaca grid h-11 w-11 place-items-center rounded-full" href={`${API_BASE}/feed/perubahan-rekomendasi.atom`} target="_blank" rel="noreferrer" aria-label="Feed perubahan rekomendasi"><Rss className="h-5 w-5" /></a>
          </div>
        </div>
        <p className="mt-6 text-[13px] leading-[20px] text-tinta-2">
          <b className="text-tinta">Sumber: MAGMA Indonesia, PVMBG.</b> Waktu terbit tertera di setiap informasi. Lensa MAGMA bukan kanal peringatan resmi PVMBG. Untuk status dan rekomendasi terkini, selalu cek{" "}
          <a className="font-semibold text-hijau-tua underline underline-offset-4" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer">magma.esdm.go.id</a>.
        </p>
      </div>
    </footer>
  );
}

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-pasir text-tinta">
      <a
        href="#konten"
        className="lompat-isi"
        onClick={(e) => { e.preventDefault(); document.getElementById("konten")?.focus(); }}
      >
        Langsung ke isi halaman
      </a>
      <FrozenBanner />
      <SiteHeader />
      <main id="konten" tabIndex={-1} className="flex-1 px-4 py-8 outline-none md:px-8">
        <div className="mx-auto max-w-[1240px]">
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
