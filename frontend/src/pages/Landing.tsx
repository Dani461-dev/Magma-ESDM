import { useMemo, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, ArrowUpRight, Mountain, Search } from "lucide-react";
import { api } from "../lib/api";
import { formatDate, formatWib, levelColor, levelName } from "../lib/format";
import { CircleMarker, MapContainer, TileLayer, Tooltip } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { LevelPill } from "../components/ui";
import { ContourDivider, FrozenBanner, SiteFooter, SiteHeader, TimeRail } from "../components/Layout";

const NAV_BERANDA = [
  { to: "/app/gunung", label: "Gunung api" },
  { to: "/app/kajian", label: "Gerakan tanah" },
  { to: "/app/metode", label: "Cara kerja" },
  { to: "/app/feed", label: "Untuk pengembang" },
];

/** Tanggal perubahan teks rekomendasi terakhir dari jejak versi (terbaru lebih dulu). */
function perubahanTerakhir(versions: any[] | undefined): { berubah?: string; samaSejak?: string } | null {
  if (!versions?.length) return null;
  const ubah = versions.slice(0, -1).find((v) => v?.diff?.changed);
  return ubah ? { berubah: ubah.tanggal } : { samaSejak: versions[versions.length - 1]?.tanggal };
}

type Latest = { code: string; nama: string; level: number | null; tanggal: string; rekomendasi: string; url?: string; noticenumber?: string };

/** Peta Indonesia untuk hero: titik gunung api dari status MAGMA (desain.md §6.1, versi peta). */
function HeroMap({ volcanoes, featuredCode, onOpen }: { volcanoes: any[]; featuredCode?: string; onOpen: (code: string) => void }) {
  const points = volcanoes.filter((v) => Number.isFinite(Number(v.lat)) && Number.isFinite(Number(v.lon)));
  const featured = points.find((v) => v.code === featuredCode);
  return (
    <MapContainer
      center={[-1.6, 109.5]}
      zoom={4.7}
      zoomSnap={0.1}
      minZoom={4}
      maxZoom={9}
      zoomControl={false}
      scrollWheelZoom={false}
      className="hero-peta absolute inset-0 z-0 h-full w-full"
      attributionControl
    >
      <TileLayer
        url="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"
        attribution="Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap"
        maxNativeZoom={16}
      />
      {points.map((v) => (
        <CircleMarker
          key={v.code}
          center={[Number(v.lat), Number(v.lon)]}
          radius={v.code === featuredCode ? 9 : 5.5}
          pathOptions={{ color: v.code === featuredCode ? "#FF7A1A" : "#F4EFDC", weight: v.code === featuredCode ? 3 : 1.5, fillColor: levelColor(v.level), fillOpacity: 1 }}
          eventHandlers={{ click: () => onOpen(v.code) }}
        >
          <Tooltip direction="top" offset={[0, -6]}>{v.name} · {v.statusText || "status tidak dapat diverifikasi"}</Tooltip>
        </CircleMarker>
      ))}
      {featured ? (
        <CircleMarker center={[Number(featured.lat), Number(featured.lon)]} radius={18} pathOptions={{ color: "#FF7A1A", weight: 1.5, fill: false, opacity: 0.7 }} interactive={false}>
          <Tooltip permanent direction="right" offset={[14, 0]} className="hero-label">{featured.name}</Tooltip>
        </CircleMarker>
      ) : null}
    </MapContainer>
  );
}

const PEAKS = [
  "M0 150 L60 90 L95 110 L150 22 L205 110 L240 90 L300 150 Z", // kerucut tinggi
  "M0 150 L70 80 L110 60 L190 58 L230 80 L300 150 Z", // melebar
  "M0 150 L50 110 L110 50 L140 70 L170 40 L230 100 L300 150 Z", // puncak ganda
  "M0 150 L90 70 L150 46 L210 70 L300 150 Z", // perisai
];
function formatTgl(t: string) { const d = new Date(`${t.slice(0, 10)}T00:00:00+07:00`); return Number.isNaN(d.getTime()) ? t : d.toLocaleDateString("id-ID", { day: "numeric", month: "short", timeZone: "Asia/Jakarta" }); }
function hashCode(s: string) { let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) | 0; return Math.abs(h); }

/** Tile ilustrasi gunung (desain.md §5.5). Siluet berbeda per gunung. */
function MountainArt({ seed }: { seed: string }) {
  const h = hashCode(seed);
  const peak = PEAKS[h % PEAKS.length];
  const sky = ["#D9E7D2", "#E9F0E4", "#E8E8D4", "#E4ECDA"][h % 4];
  return (
    <svg viewBox="0 0 300 225" className="h-full w-full" aria-hidden="true" preserveAspectRatio="xMidYMax slice">
      <rect width="300" height="225" fill={sky} />
      <circle cx={60 + (h % 180)} cy="46" r="16" fill="#F4EFDC" />
      <g transform="translate(0 40)"><path d={peak} fill="#1F5A44" /></g>
      <g fill="none" stroke="#FF7A1A" strokeOpacity=".45" strokeWidth="1.2"><path d="M40 170 C100 150 200 150 260 170" /><path d="M70 150 C120 135 180 135 230 150" /></g>
      <path d="M0 200 C60 180 120 195 180 185 S270 180 300 190 L300 225 L0 225 Z" fill="#0E3B2E" />
      <path d="M0 215 C80 205 160 212 300 205 L300 225 L0 225 Z" fill="#4F8FB8" opacity=".5" />
    </svg>
  );
}

function DesaSearch() {
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const [submitted, setSubmitted] = useState("");
  const res = useQuery({ queryKey: ["desa", submitted], queryFn: () => api.desa(submitted), enabled: submitted.length >= 2, retry: false });
  const data: any = res.data?.data ?? {};
  const rows: any[] = data.hasil ?? [];
  return (
    <div>
      <form className="mt-5 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setSubmitted(q.trim()); }}>
        <label className="sr-only" htmlFor="cari-desa">Nama desa</label>
        <input id="cari-desa" type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ketik nama desa, misalnya Cibodas" className="min-h-[48px] min-w-0 flex-1 !rounded-[12px] !border-garis !px-4 !text-[16px]" />
        <button className="pill-btn terang" type="submit"><Search className="h-4 w-4" />Cari</button>
      </form>
      {submitted.length >= 2 ? (
        <div className="mt-3 text-[14px]">
          {res.isLoading ? <span className="text-batu">Mencari…</span>
            : res.isError ? <span className="text-batu">Kami belum bisa mencari desa saat ini. <Link className="font-semibold text-tautan underline" to="/app/lembar-desa">Isi koordinat langsung</Link>.</span>
            : rows.length === 0 ? <span className="text-batu">{data.pesan || "Tidak ada desa yang cocok."} <Link className="font-semibold text-tautan underline" to="/app/lembar-desa">Isi koordinat langsung</Link>.</span>
            : (
              <ul className="divide-y divide-garis overflow-hidden rounded-[12px] border border-garis">
                {rows.slice(0, 5).map((r) => (
                  <li key={r.kode}>
                    <button type="button" className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-embun" onClick={() => navigate(`/app/lembar-desa?${new URLSearchParams({ lat: String(r.lat), lon: String(r.lon), nama: r.nama, kabupaten: r.kabupaten || "" })}`)}>
                      <span><span className="font-semibold text-hutan">{r.nama}</span><span className="text-batu"> · Kec. {r.kecamatan}, {r.kabupaten}</span></span>
                      <ArrowRight className="h-4 w-4 shrink-0 text-lumut" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
        </div>
      ) : null}
    </div>
  );
}

export function Landing() {
  const navigate = useNavigate();
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus, staleTime: 60_000 });
  const varLatest = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest, staleTime: 300_000 });
  const volcanoes: any[] = (status.data?.data as any)?.volcanoes ?? (status.data?.data as any)?.gunung ?? [];
  const [pick, setPick] = useState("");

  const latest: Latest[] = useMemo(() => {
    const raw: any = varLatest.data?.data;
    const list: any[] = Array.isArray(raw) ? raw : (raw?.data ?? []);
    return list
      .map((it) => ({
        code: it?.gunung_api?.code,
        nama: it?.gunung_api?.nama,
        level: typeof it?.gunung_api?.status === "number" ? it.gunung_api.status : null,
        tanggal: it?.laporan_terakhir?.tanggal || "",
        rekomendasi: (it?.laporan_terakhir?.rekomendasi || "").trim(),
        url: it?.url,
        noticenumber: it?.laporan_terakhir?.noticenumber,
      }))
      .filter((x) => x.code && x.nama)
      .sort((a, b) => (b.tanggal || "").localeCompare(a.tanggal || ""));
  }, [varLatest.data]);

  // Level selalu dari status resmi gagal-tertutup (/api/status), bukan dari laporan VAR.
  const featured = useMemo(() => {
    const lvl = (code: string) => volcanoes.find((v) => v.code === code)?.level ?? 0;
    const withRek = latest.filter((x) => x.rekomendasi);
    return [...withRek].sort((a, b) => lvl(b.code) - lvl(a.code))[0];
  }, [latest, volcanoes]);
  const kandidat = useMemo(() => {
    const lvl = (code: string) => volcanoes.find((v) => v.code === code)?.level ?? 0;
    return [...latest].sort((a, b) => lvl(b.code) - lvl(a.code)).slice(0, 10);
  }, [latest, volcanoes]);
  const jejakQ = useQueries({
    queries: kandidat.map((v) => ({ queryKey: ["jejak-beranda", v.code], queryFn: () => api.jejak(v.code, undefined, undefined, 3), staleTime: 600_000, retry: false })),
  });
  const ubahOf = (code: string) => {
    const i = kandidat.findIndex((v) => v.code === code);
    return i < 0 ? null : perubahanTerakhir((jejakQ[i]?.data?.data as any)?.versions);
  };
  const tiles = useMemo(() => {
    const rows = kandidat.map((v, i) => ({ ...v, ubah: perubahanTerakhir((jejakQ[i]?.data?.data as any)?.versions), gagal: Boolean(jejakQ[i]?.isError) }));
    return rows.sort((a, b) => (b.ubah?.berubah || "").localeCompare(a.ubah?.berubah || "") || (b.tanggal || "").localeCompare(a.tanggal || ""));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kandidat, jejakQ.map((q) => q.dataUpdatedAt).join()]);
  const adaPerubahan = tiles.some((t) => t.ubah?.berubah);
  const provinceOf = (code: string) => volcanoes.find((v) => v.code === code)?.province || "";
  const statusOf = (code: string) => volcanoes.find((v) => v.code === code);

  return (
    <div className="min-h-screen overflow-x-clip bg-embun text-hutan">
      <SiteHeader dark nav={NAV_BERANDA} />
      <FrozenBanner />
      <TimeRail dark />

      {/* Hero (desain.md §6.1, dengan peta) */}
      <section className="relative overflow-hidden bg-hutan text-krem">
        <HeroMap volcanoes={volcanoes} featuredCode={featured?.code} onOpen={(code) => navigate(`/app/gunung/${code}`)} />
        <div className="pointer-events-none absolute inset-0 z-[1] bg-[linear-gradient(90deg,#0E3B2E_0%,rgba(14,59,46,.9)_28%,rgba(14,59,46,.25)_46%,rgba(14,59,46,0)_60%)]" />
        <div className="pointer-events-none absolute inset-x-0 top-0 z-[1] h-24 bg-[linear-gradient(180deg,#0E3B2E,rgba(14,59,46,0))]" />
        <div className="pointer-events-none relative z-10 mx-auto grid grid-cols-1 max-w-[1200px] gap-10 px-5 pb-8 pt-16 lg:min-h-[720px] lg:pb-40 md:px-8 lg:grid-cols-[minmax(0,1fr)_440px] lg:pt-20 xl:px-0">
          <div className="pointer-events-auto max-w-[620px]">
            <h1 className="font-display text-[48px] font-extrabold leading-[1.04] tracking-[-0.03em] text-krem sm:text-[72px] lg:text-[80px] lg:leading-[84px]">
              Rekomendasi resmi, mudah diikuti.
            </h1>
            <p className="mt-6 max-w-[34rem] text-[19px] leading-[30px] text-krem/85">
              Lensa merangkum rekomendasi gunung api dan kajian gerakan tanah dari MAGMA, tanpa mengubah isinya.
            </p>
            <Link to={featured ? `/app/jejak?code=${featured.code}` : "/app/jejak"} className="group mt-10 inline-flex items-center gap-5 rounded-full text-[17px] font-semibold text-krem">
              <span className="grid h-16 w-16 place-items-center rounded-full border-[1.5px] border-krem transition-colors group-hover:bg-krem group-hover:text-hutan">
                <ArrowRight className="h-6 w-6" />
              </span>
              Lihat apa yang berubah
            </Link>
          </div>

          <div className="melayang-anim pointer-events-auto self-center lg:justify-self-end lg:w-[440px]">
            {featured ? (
              <figure className="rounded-[32px] bg-kertas p-7 text-hutan shadow-melayang" data-verbatim="true">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <LevelPill level={statusOf(featured.code)?.level ?? null} text={statusOf(featured.code)?.statusText} />
                    <span className="font-display text-[22px] font-bold">{featured.nama}</span>
                  </div>
                </div>
                <figcaption className="mt-4 text-[14px] font-medium text-lumut">Teks asli PVMBG · Laporan {formatWib(featured.tanggal)} WIB</figcaption>
                <blockquote className="kutipan-teks mt-3 max-h-[220px] overflow-auto border-l-4 border-lumut pl-4 pr-2" tabIndex={0}>
                  {featured.rekomendasi}
                </blockquote>
                <div className="mt-6 flex items-center justify-between gap-3">
                  {ubahOf(featured.code)?.berubah ? <span className="rounded-full bg-pakis px-3 py-1 text-[13px] font-bold text-hutan">Berubah {formatTgl(ubahOf(featured.code)!.berubah!)}</span>
                    : ubahOf(featured.code)?.samaSejak ? <span className="rounded-full bg-kutipan px-3 py-1 text-[13px] font-semibold text-hutan">Tidak berubah sejak {formatTgl(ubahOf(featured.code)!.samaSejak!)}</span>
                    : <span className="rounded-full bg-kutipan px-3 py-1 text-[13px] font-semibold text-hutan">Laporan {formatDate(featured.tanggal)}</span>}
                  <Link to={featured.noticenumber ? `/app/laporan/${featured.code}/${featured.noticenumber}` : `/app/gunung/${featured.code}`} className="text-[14px] font-semibold text-tautan underline underline-offset-4">
                    Baca laporan lengkap
                  </Link>
                </div>
              </figure>
            ) : (
              <div className="rounded-[32px] bg-kertas p-7 text-batu shadow-melayang">
                {varLatest.isLoading ? "Memuat rekomendasi terbaru dari MAGMA…" : "Kami belum bisa menghubungi MAGMA. Kutipan disembunyikan supaya tidak ada informasi lama yang terlihat baru. Coba lagi dalam beberapa menit."}
              </div>
            )}
          </div>
        </div>
        <div className="pointer-events-auto relative z-10 mx-auto w-full max-w-[1200px] px-5 pb-20 md:px-8 lg:absolute lg:bottom-32 lg:left-1/2 lg:-translate-x-1/2 lg:pb-0 xl:px-0">
          <div className="inline-flex flex-wrap items-center gap-x-4 gap-y-2 rounded-full bg-hutan/85 px-4 py-2 text-[13px] text-krem/85 backdrop-blur">
            <span className="font-semibold text-krem">{volcanoes.length || "—"} gunung api terpantau</span>
            {[4, 3, 2, 1].map((l) => (
              <span key={l} className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full border border-krem/70" style={{ background: levelColor(l) }} />{levelName(l)}</span>
            ))}
            <span className="text-krem/60">Warna titik = status resmi MAGMA{status.data?.meta ? `, diambil ${formatWib((status.data.meta as any).diambil || status.data.meta.fetchedAt)} WIB` : ""}. Klik titik untuk detail.</span>
          </div>
        </div>
        <svg viewBox="0 0 1440 48" preserveAspectRatio="none" className="pointer-events-none absolute inset-x-0 bottom-0 z-10 h-12 w-full" aria-hidden="true">
          <path d="M0 48 L0 30 C240 6 480 40 720 22 S1200 8 1440 26 L1440 48 Z" fill="#F2F5EE" />
        </svg>
      </section>

      <main className="mx-auto max-w-[1200px] px-5 md:px-8 xl:px-0">
        {/* Dua pertanyaan utama */}
        <section className="py-16">
          <h2 className="font-display text-[30px] font-bold leading-[38px] tracking-[-0.01em] sm:text-[36px] sm:leading-[42px]">Mau cek apa hari ini?</h2>
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            <div className="rounded-[20px] border border-garis bg-kertas p-7">
              <div className="flex items-center gap-3"><Mountain className="h-6 w-6 text-lumut" strokeWidth={1.75} /><h3 className="text-[22px] font-bold leading-[30px]">Rekomendasi gunung api</h3></div>
              <p className="mt-2 text-batu">Baca rekomendasi terbaru dan lihat apa yang berubah dari versi sebelumnya.</p>
              <form className="mt-5 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); if (pick) navigate(`/app/jejak?code=${pick}`); }}>
                <label className="sr-only" htmlFor="pilih-gunung">Pilih gunung</label>
                <select id="pilih-gunung" value={pick} onChange={(e) => setPick(e.target.value)} className="min-h-[48px] min-w-0 flex-1 !rounded-[12px] !border-garis !px-4 !text-[16px]">
                  <option value="">Pilih gunung…</option>
                  {[...volcanoes].sort((a, b) => String(a.name).localeCompare(String(b.name))).map((v) => <option key={v.code} value={v.code}>{v.name}</option>)}
                </select>
                <button className="pill-btn terang" type="submit" disabled={!pick}>Lihat</button>
              </form>
            </div>
            <div className="rounded-[20px] border border-garis bg-kertas p-7">
              <div className="flex items-center gap-3"><Search className="h-6 w-6 text-lumut" strokeWidth={1.75} /><h3 className="text-[22px] font-bold leading-[30px]">Kajian di sekitar desa</h3></div>
              <p className="mt-2 text-batu">Cari desa untuk melihat zona resmi, kajian PVMBG terdekat, dan Lembar Desa siap cetak.</p>
              <DesaSearch />
            </div>
          </div>
        </section>

        {/* Tile gunung */}
        <section className="pb-12">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <h2 className="font-display text-[30px] font-bold leading-[38px] tracking-[-0.01em] sm:text-[36px] sm:leading-[42px]">{adaPerubahan ? "Gunung yang rekomendasinya berubah baru-baru ini" : "Gunung api dengan laporan terbaru"}</h2>
            <Link to="/app/gunung" className="font-semibold text-tautan underline underline-offset-4">Semua gunung api</Link>
          </div>
          <div className="-mx-5 mt-8 flex snap-x gap-5 overflow-x-auto px-5 pb-4 md:mx-0 md:px-0">
            {tiles.map((v) => (
              <Link key={v.code} to={`/app/gunung/${v.code}`} className="w-[260px] shrink-0 snap-start overflow-hidden rounded-[32px] border border-garis bg-kertas">
                <div className="relative aspect-[4/3]">
                  <MountainArt seed={v.code} />
                  <div className="absolute bottom-3 left-3"><LevelPill level={statusOf(v.code)?.level ?? null} text={statusOf(v.code)?.statusText} /></div>
                </div>
                <div className="p-5">
                  <h3 className="text-[22px] font-bold leading-[30px]">{v.nama}</h3>
                  <div className="text-[14px] font-medium text-batu">{provinceOf(v.code) || "Indonesia"}</div>
                  <div className="mt-3 text-[14px] font-semibold text-hutan">{v.ubah?.berubah ? `Rekomendasi berubah ${formatTgl(v.ubah.berubah)}` : v.ubah?.samaSejak ? `Tidak berubah sejak ${formatTgl(v.ubah.samaSejak)}` : v.gagal ? "Riwayat rekomendasi belum bisa dimuat" : "Memeriksa riwayat rekomendasi…"}</div>
                  <div className="text-[13px] text-batu">Laporan {formatWib(v.tanggal)} WIB</div>
                </div>
              </Link>
            ))}
            {varLatest.isLoading ? <div className="text-batu">Memuat laporan terbaru…</div> : null}
            {!varLatest.isLoading && latest.length === 0 ? <div className="rounded-[20px] border border-dashed border-garis bg-kertas p-6 text-batu">Kami belum bisa memuat laporan dari MAGMA saat ini. Coba lagi dalam beberapa menit.</div> : null}
          </div>
        </section>

        <ContourDivider />

        {/* Untuk siapa */}
        <section id="cara-kerja" className="py-16">
          <h2 className="font-display text-[30px] font-bold leading-[38px] tracking-[-0.01em] sm:text-[36px] sm:leading-[42px]">Dibuat untuk orang yang mengambil keputusan</h2>
          <ul className="mt-8 border-t border-hutan/20">
            {[
              { t: "BPBD & pemda", d: "Lihat kajian PVMBG di sekitar lokasi relokasi dan bandingkan dengan zona resmi.", to: "/app/kajian", cta: "Buka peta kajian" },
              { t: "Pengelola pendakian", d: "Masukkan tanggal SOP Anda, lalu lihat apa saja yang sudah diubah PVMBG sejak itu dan cetak lembarnya.", to: "/app/cek-sop", cta: "Cek SOP Anda" },
              { t: "Perangkat desa", d: "Cetak Lembar Desa berisi zona resmi, kajian terdekat, dan kontak BPBD untuk musyawarah.", to: "/app/lembar-desa", cta: "Cetak Lembar Desa" },
            ].map((x) => (
              <li key={x.t} className="grid gap-2 border-b border-hutan/20 py-6 md:grid-cols-[280px_1fr_auto] md:items-baseline md:gap-8">
                <h3 className="font-display text-[26px] font-bold leading-[32px]">{x.t}</h3>
                <p className="text-batu">{x.d}</p>
                <Link to={x.to} className="font-semibold text-tautan underline underline-offset-4">{x.cta}</Link>
              </li>
            ))}
          </ul>
        </section>

        {/* Pernyataan batas */}
        <section className="pb-20">
          <div className="kontur-bg rounded-[32px] bg-hutan px-8 py-14 text-krem sm:px-14">
            <h2 className="font-display text-[40px] font-extrabold leading-[1.05] tracking-[-0.02em] sm:text-[56px] sm:leading-[60px]">Lensa bukan kanal peringatan.</h2>
            <p className="mt-5 max-w-[60ch] text-[19px] leading-[30px] text-krem/85">
              Kami tidak menilai sebuah tempat. Kami mengutip PVMBG apa adanya, menunjukkan kapan teks itu terbit, dan selalu menautkan ke MAGMA sebagai sumbernya.
            </p>
            <a href="https://magma.esdm.go.id" target="_blank" rel="noreferrer" className="pill-btn gelap mt-8">Buka MAGMA <ArrowUpRight className="h-4 w-4" /></a>
          </div>
        </section>
      </main>

      <SiteFooter />
    </div>
  );
}
