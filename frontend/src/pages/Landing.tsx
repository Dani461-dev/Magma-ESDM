import { useEffect, useMemo, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import { CircleMarker, MapContainer, TileLayer, Tooltip, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { ArrowRight, BookOpenCheck, Check, Clock, Copy, FileSearch, Home, MapPin, Printer, Rss, Waves } from "lucide-react";
import { api, API_BASE } from "../lib/api";
import { formatWib, levelColor } from "../lib/format";
import { LabelTurunan, LevelPill } from "../components/ui";
import { FrozenBanner, NAV_BERANDA, SiteFooter, SiteHeader } from "../components/Layout";
import { ILUSTRASI, Ilustrasi } from "../components/Ilustrasi";
import { FotoLanskap } from "../components/FotoGunung";
import { fotoGunung } from "../lib/fotoGunung";

type Latest = { code: string; nama: string; tanggal: string; rekomendasi: string; noticenumber?: string };

function tglPendek(t?: string | null) {
  if (!t) return "";
  const d = new Date(`${t.slice(0, 10)}T00:00:00+07:00`);
  return Number.isNaN(d.getTime()) ? t : d.toLocaleDateString("id-ID", { day: "numeric", month: "short", timeZone: "Asia/Jakarta" });
}
function tglPanjang(t?: string | null) {
  if (!t) return "";
  const d = new Date(`${t.slice(0, 10)}T00:00:00+07:00`);
  return Number.isNaN(d.getTime()) ? t : d.toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Jakarta" });
}
function hariSejak(t: string) {
  return (Date.now() - new Date(`${t.slice(0, 10)}T00:00:00+07:00`).getTime()) / 86_400_000;
}

/** Perubahan teks terakhir dari jejak versi (terbaru lebih dulu). */
function analisis(versions: any[] | undefined) {
  if (!versions?.length) return null;
  const i = versions.slice(0, -1).findIndex((v) => v?.diff?.changed);
  if (i < 0) return { samaSejak: versions[versions.length - 1]?.tanggal as string };
  const baru = versions[i];
  const lama = versions[i + 1];
  return { berubah: baru.tanggal as string, baru, lama };
}

/** Memuat ulang bingkai supaya seluruh Indonesia selalu terlihat, juga saat lebar jendela berubah. */
function PasKeIndonesia() {
  const map = useMap();
  useEffect(() => {
    const pas = () => {
      map.invalidateSize();
      const { x: w, y: h } = map.getSize();
      const lebar = w >= 1024;
      // Peta mengisi seluruh hero, jadi Indonesia digeser ke area yang tidak tertutup teks:
      // sisi kanan di layar lebar, bagian bawah di layar sempit.
      map.fitBounds([[-11.5, 94.5], [6.5, 141.5]], {
        animate: false,
        paddingTopLeft: lebar ? [Math.round(w * 0.46), 90] : [8, Math.max(h - 450, Math.round(h * 0.45))],
        paddingBottomRight: lebar ? [24, 110] : [8, 275],
      });
    };
    pas();
    // Ukuran kontainer bisa berubah setelah layout selesai, bukan hanya saat jendela diubah.
    const pengamat = new ResizeObserver(pas);
    pengamat.observe(map.getContainer());
    return () => pengamat.disconnect();
  }, [map]);
  return null;
}

/**
 * Peta hero: setiap titik adalah satu gunung api dengan warna status resmi MAGMA.
 * Peta statis (tanpa geser) supaya tidak menjebak gulir halaman di layar sentuh.
 * Jalur keyboard ke tiap gunung ada di menu "Gunung Api" dan deretan kartu di bawah.
 */
function PetaHero({ volcanoes, sorotanCode, onOpen }: { volcanoes: any[]; sorotanCode?: string; onOpen: (code: string) => void }) {
  const titik = volcanoes.filter((v) => Number.isFinite(Number(v.lat)) && Number.isFinite(Number(v.lon)));
  const sorot = titik.find((v) => v.code === sorotanCode);
  return (
    <MapContainer
      center={[-2.5, 118]}
      zoom={4}
      zoomSnap={0.1}
      minZoom={3}
      maxZoom={9}
      zoomControl={false}
      dragging={false}
      touchZoom={false}
      doubleClickZoom={false}
      boxZoom={false}
      keyboard={false}
      scrollWheelZoom={false}
      attributionControl={false}
      className="hero-peta absolute inset-0 z-0 h-full w-full"
    >
      <PasKeIndonesia />
      <TileLayer
        url="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"
        attribution="Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap"
        maxNativeZoom={16}
      />
      {titik.map((v) => (
        <CircleMarker
          key={v.code}
          center={[Number(v.lat), Number(v.lon)]}
          radius={v.code === sorotanCode ? 8 : 6.5}
          pathOptions={{ color: "#FFFFFF", weight: 2, fillColor: levelColor(v.level), fillOpacity: 1 }}
          eventHandlers={{ click: () => onOpen(v.code) }}
        >
          <Tooltip direction="top" offset={[0, -6]}>{v.name} · {v.statusText || "status tidak dapat diverifikasi"}</Tooltip>
        </CircleMarker>
      ))}
      {sorot ? (
        <CircleMarker center={[Number(sorot.lat), Number(sorot.lon)]} radius={17} pathOptions={{ color: "#FF7A1A", weight: 3, fill: false, opacity: 1 }} interactive={false}>
          <Tooltip permanent direction="right" offset={[16, 0]} className="hero-label">{sorot.name}</Tooltip>
        </CircleMarker>
      ) : null}
    </MapContainer>
  );
}

function Panah() {
  return <span className="btn-panah" aria-hidden="true"><ArrowRight className="h-4 w-4" /></span>;
}

const KEBUTUHAN = [
  { judul: "Lacak Perubahan", isi: "Lihat versi lama dan baru rekomendasi gunung api.", to: "/app/jejak", img: ILUSTRASI.ikonLacak, Ikon: FileSearch },
  { judul: "Cek Titik", isi: "Apakah basecamp atau pos Anda masuk zona resmi?", to: "/app/peta", img: ILUSTRASI.ikonTitik, Ikon: MapPin },
  { judul: "Kajian Sekitar Desa", isi: "Semua kajian PVMBG di dekat desa Anda.", to: "/app/kajian", img: ILUSTRASI.ikonKajian, Ikon: Home },
  { judul: "Lembar Cetak", isi: "Satu halaman A4 untuk rapat dan balai desa.", to: "/app/lembar-desa", img: ILUSTRASI.ikonCetak, Ikon: Printer },
];

const ALASAN = [
  { teks: "Kutipan asli PVMBG", Ikon: BookOpenCheck },
  { teks: "Selalu ada sumber & waktu", Ikon: Clock },
  { teks: "Bisa dicetak", Ikon: Printer },
  { teks: "Feed terbuka untuk sistem lain", Ikon: Rss },
];

export function Landing() {
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus, staleTime: 60_000 });
  const varLatest = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest, staleTime: 300_000 });
  const volcanoes: any[] = (status.data?.data as any)?.volcanoes ?? [];
  const statusOf = (code: string) => volcanoes.find((v) => v.code === code);
  const navigate = useNavigate();
  const waktuStatus = (status.data as any)?.meta?.fetchedAt || (status.data as any)?.meta?.fetched_at || (status.data as any)?.meta?.diambil;
  const [tersalin, setTersalin] = useState<"" | "ok" | "gagal">("");

  const latest: Latest[] = useMemo(() => {
    const raw: any = varLatest.data?.data;
    const list: any[] = Array.isArray(raw) ? raw : (raw?.data ?? []);
    return list
      .map((it) => ({
        code: it?.gunung_api?.code,
        nama: it?.gunung_api?.nama,
        tanggal: it?.laporan_terakhir?.tanggal || "",
        rekomendasi: (it?.laporan_terakhir?.rekomendasi || "").trim(),
        noticenumber: it?.laporan_terakhir?.noticenumber,
      }))
      .filter((x) => x.code && x.nama);
  }, [varLatest.data]);

  // Kandidat: status resmi tertinggi lebih dulu, Semeru selalu ikut (desain §6.2).
  const kandidat = useMemo(() => {
    const lvl = (code: string) => volcanoes.find((v) => v.code === code)?.level ?? 0;
    const urut = [...latest].sort((a, b) => lvl(b.code) - lvl(a.code)).slice(0, 10);
    const smr = latest.find((x) => x.code === "SMR");
    if (smr && !urut.some((x) => x.code === "SMR")) urut[urut.length - 1] = smr;
    return urut;
  }, [latest, volcanoes]);

  const jejakQ = useQueries({
    queries: kandidat.map((v) => ({ queryKey: ["jejak-beranda", v.code], queryFn: () => api.jejak(v.code, undefined, undefined, 3), staleTime: 600_000, retry: false })),
  });
  const kunciData = jejakQ.map((q) => q.dataUpdatedAt).join();

  const rows = useMemo(() => kandidat.map((v, i) => ({
    ...v,
    a: analisis((jejakQ[i]?.data?.data as any)?.versions),
    gagal: Boolean(jejakQ[i]?.isError),
  })),
  // eslint-disable-next-line react-hooks/exhaustive-deps
  [kandidat, kunciData]);

  const kartu = useMemo(() => {
    const urut = [...rows].sort((a, b) => (b.a?.berubah || "").localeCompare(a.a?.berubah || ""));
    const lima = urut.slice(0, 5);
    const smr = rows.find((r) => r.code === "SMR");
    if (smr && !lima.some((r) => r.code === "SMR")) lima[4] = smr;
    return lima;
  }, [rows]);
  const sorotan = useMemo(() => [...rows].filter((r) => r.a?.berubah).sort((a, b) => b.a!.berubah!.localeCompare(a.a!.berubah!))[0], [rows]);
  const masihMemuat = varLatest.isLoading || jejakQ.some((q) => q.isLoading);

  const feedUrl = `${API_BASE}/feed/perubahan-rekomendasi.atom`;
  const salin = async () => {
    try { await navigator.clipboard.writeText(feedUrl); setTersalin("ok"); }
    catch { setTersalin("gagal"); }
  };

  const radiusLama: number[] = sorotan?.a?.lama?.fields?.radiiKm ?? [];
  const radiusBaru: number[] = sorotan?.a?.baru?.fields?.radiiKm ?? [];
  const radiusBerubah = radiusLama.join() !== radiusBaru.join() && (radiusLama.length || radiusBaru.length);

  return (
    <div className="min-h-screen overflow-x-clip bg-pasir text-tinta">
      <FrozenBanner />
      <SiteHeader nav={NAV_BERANDA} />

      {/* Hero layar penuh (§6.1): peta adalah latarnya, teks di atas gradasi gelap di sisi kiri. */}
      <section className="relative isolate -mt-[76px] min-h-[100svh] overflow-hidden rounded-b-[40px] bg-tinta text-white">
        <div className="absolute inset-0">
          <PetaHero volcanoes={volcanoes} sorotanCode={sorotan?.code || kandidat[0]?.code} onOpen={(c) => navigate(`/app/gunung/${c}`)} />
        </div>
        {/* Gradasi supaya teks putih terbaca di atas peta: gelap di sisi teks (kiri, atau atas di layar sempit). */}
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 bg-[linear-gradient(180deg,rgba(21,32,28,.97)_0%,rgba(21,32,28,.9)_55%,rgba(21,32,28,.1)_100%)] lg:bg-[linear-gradient(90deg,rgba(21,32,28,.97)_0%,rgba(21,32,28,.88)_34%,rgba(21,32,28,.25)_58%,rgba(21,32,28,0)_76%)]" />
        {/* Kontur oranye logo, memudar ke arah peta. */}
        <div aria-hidden="true" className="kontur-oranye pointer-events-none absolute inset-0 opacity-60 [mask-image:linear-gradient(90deg,#000_0%,transparent_65%)]" />

        <div className="relative z-10 mx-auto flex min-h-[100svh] max-w-[1240px] flex-col justify-center px-4 pb-[450px] pt-[120px] md:px-8 lg:pb-24 xl:px-0">
          <div className="max-w-[620px]">
            <span className="eyebrow !text-[#FF7A1A]">Rekomendasi resmi PVMBG, lebih mudah dipakai</span>
            <h1 className="judul-hero mt-5 !text-white">Rekomendasi Resmi,<br /><span className="text-[#FF7A1A]">Mudah Diikuti.</span></h1>
            <p className="mt-6 max-w-[34rem] text-[19px] leading-[30px] text-white/85">
              Lensa merangkum rekomendasi gunung api dan kajian gerakan tanah dari MAGMA Indonesia, tanpa mengubah isinya. Lihat apa yang berubah, dan apa yang berlaku di sekitar desa Anda.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to={sorotan ? `/app/jejak?code=${sorotan.code}` : "/app/jejak"} className="btn-oranye !pr-2">Lihat Perubahan <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span></Link>
              <Link to="/app/lembar-desa" className="btn-kedua">Cek Desa Saya</Link>
            </div>
            <ul className="mt-8 flex flex-wrap gap-3">
              <li className="chip-poin !bg-white/10 !text-white !shadow-none ring-1 ring-white/20 backdrop-blur"><span className="ikon"><Check className="h-4 w-4" /></span>Dikutip apa adanya</li>
              <li className="chip-poin !bg-white/10 !text-white !shadow-none ring-1 ring-white/20 backdrop-blur"><span className="ikon"><Clock className="h-4 w-4" /></span>Ada sumber &amp; waktu terbit</li>
              <li className="chip-poin !bg-white/10 !text-white !shadow-none ring-1 ring-white/20 backdrop-blur"><span className="ikon"><Printer className="h-4 w-4" /></span>Bisa dicetak untuk desa</li>
            </ul>
          </div>
        </div>

        {status.isLoading ? (
          <div className="kaca absolute right-4 top-[96px] z-20 rounded-full px-4 py-2 text-[13px] font-medium text-tinta">Memuat titik gunung api…</div>
        ) : status.isError ? (
          <div className="kaca absolute right-4 top-[96px] z-20 max-w-[320px] rounded-[16px] px-4 py-2 text-[13px] font-medium text-tinta">Titik gunung api belum bisa dimuat. Daftar lengkap ada di menu Gunung Api.</div>
        ) : null}

        {/* Atribusi peta dasar ditulis di sini, di atas gradasi, supaya tetap terbaca. */}
        <p className="absolute bottom-1.5 left-4 z-20 text-[11px] leading-[16px] text-white/80 lg:bottom-3 lg:left-8">Peta dasar &copy; Esri, HERE, Garmin, &copy; OpenStreetMap</p>

        {/* Kartu perubahan terbaru dan legenda: isi dari data, bukan diketik manual. */}
        <div className="absolute inset-x-4 bottom-8 z-20 flex flex-col gap-3 lg:inset-x-auto lg:bottom-10 lg:right-8 lg:w-[360px]">
          <div className="kaca rounded-[20px] p-3 pr-4">
            {sorotan ? (
              <Link to={`/app/jejak?code=${sorotan.code}`} className="flex items-center gap-3">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-[#FF7A1A] text-tinta"><Waves className="h-4 w-4" /></span>
                <span className="min-w-0 flex-1">
                  <span className="block text-[12px] font-medium leading-[16px] text-tinta-2">Perubahan terbaru</span>
                  <span className="block text-[15px] font-extrabold leading-[20px] text-tinta">{sorotan.nama}, {tglPendek(sorotan.a?.berubah)}</span>
                </span>
                <ArrowRight className="h-4 w-4 shrink-0 text-hijau" />
              </Link>
            ) : (
              <div className="text-[13px] text-tinta-2">{masihMemuat ? "Memeriksa perubahan terbaru…" : "Belum ada perubahan teks dalam laporan yang dimuat."}</div>
            )}
          </div>
          <div className="rounded-[20px] bg-tinta/75 p-3 backdrop-blur">
            <div className="flex flex-wrap items-center gap-2">
              {[[4, "IV", "Awas"], [3, "III", "Siaga"], [2, "II", "Waspada"], [1, "I", "Normal"]].map(([n, r, nama]) => (
                <LevelPill key={String(n)} level={Number(n)} text={`Level ${r} (${nama})`} />
              ))}
            </div>
            <p className="mt-2 text-[13px] leading-[20px] text-white/80">
              Satu titik satu gunung api. Ketuk titik untuk membuka halaman gunungnya.{waktuStatus ? ` Status diambil ${formatWib(String(waktuStatus))} WIB.` : ""}
            </p>
          </div>
        </div>
      </section>

      <main className="mx-auto max-w-[1240px] space-y-5 px-4 pb-10 pt-5 md:px-8 xl:px-0">

        {/* Gunung Mana yang Mau Dicek? (§6.2) */}
        <section className="panel">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <span className="eyebrow">Gunung api dipantau</span>
              <h2 className="judul-seksi mt-2">Gunung Mana yang Mau Dicek?</h2>
            </div>
            <Link to="/app/gunung" className="btn-semua">Lihat semua gunung <ArrowRight className="h-4 w-4" /></Link>
          </div>
          <div className="-mx-2 mt-8 flex snap-x gap-4 overflow-x-auto px-2 pb-3 lg:grid lg:grid-cols-5 lg:overflow-visible">
            {kartu.map((v) => (
              <Link key={v.code} to={`/app/gunung/${v.code}`} className="kartu flex w-[224px] shrink-0 snap-start flex-col p-2.5 lg:w-auto">
                <div className="relative aspect-[4/3] overflow-hidden rounded-[16px]">
                  <FotoLanskap kode={v.code} />
                  <div className="absolute bottom-2 left-2"><LevelPill level={statusOf(v.code)?.level ?? null} text={statusOf(v.code)?.statusText} /></div>
                </div>
                <div className="flex flex-1 flex-col px-1.5 pb-1 pt-3">
                  <h3 className="text-[17px] font-bold leading-6">{v.nama}</h3>
                  <p className="mt-0.5 line-clamp-2 text-[14px] leading-[22px] text-tinta-2">{statusOf(v.code)?.province || "Indonesia"}</p>
                  <div className="mt-auto flex items-center justify-between gap-2 pt-3">
                    {v.a?.berubah && hariSejak(v.a.berubah) <= 30
                      ? <span className="rounded-full bg-pakis px-2.5 py-1 text-[12px] font-bold text-tinta">Berubah {tglPendek(v.a.berubah)}</span>
                      : <span className="text-[12px] font-medium text-tinta-2">{v.a?.berubah ? `Berubah ${tglPendek(v.a.berubah)}` : v.a?.samaSejak ? `Tetap sejak ${tglPendek(v.a.samaSejak)}` : v.gagal ? "Riwayat belum dimuat" : "Memeriksa riwayat…"}</span>}
                    <Panah />
                  </div>
                </div>
              </Link>
            ))}
            {varLatest.isLoading ? <p className="text-tinta-2">Memuat gunung api dari MAGMA…</p> : null}
            {varLatest.isError ? <p className="text-tinta-2">Kami belum bisa memuat laporan dari MAGMA saat ini. Coba lagi dalam beberapa menit.</p> : null}
          </div>
        </section>

        {/* Pilih Kebutuhan Anda. (§6.3) */}
        <section className="panel">
          <div className="grid gap-4 lg:grid-cols-[1fr_auto] lg:items-end">
            <div>
              <span className="eyebrow">Cara memakai Lensa</span>
              <h2 className="judul-seksi mt-2">Pilih Kebutuhan Anda.</h2>
            </div>
            <p className="max-w-[34ch] text-[15px] leading-6 text-tinta-2">Dari memeriksa SOP pendakian sampai menyiapkan relokasi warga, mulai di sini.</p>
          </div>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {KEBUTUHAN.map(({ judul, isi, to, img, Ikon }) => (
              <Link key={judul} to={to} className="kartu flex gap-4 p-4">
                <div className="grid h-[72px] w-[72px] shrink-0 place-items-center overflow-hidden rounded-[16px] bg-pasir">
                  <Ilustrasi src={img} className="h-full w-full object-contain" cadangan={<span className="grid h-full w-full place-items-center bg-hijau-muda text-hijau"><Ikon className="h-8 w-8" strokeWidth={1.75} /></span>} />
                </div>
                <div className="flex min-w-0 flex-1 flex-col">
                  <h3 className="text-[17px] font-bold leading-6">{judul}</h3>
                  <p className="mt-1 text-[14px] leading-[21px] text-tinta-2">{isi}</p>
                  <div className="mt-auto flex justify-end pt-3"><Panah /></div>
                </div>
              </Link>
            ))}
          </div>
        </section>

        {/* Sorotan Perubahan + Kenapa Lensa? (§6.4, §6.5) */}
        <div className="grid gap-5 lg:grid-cols-[1.8fr_1fr]">
          <section className="panel">
            <span className="eyebrow">Sorotan perubahan</span>
            {sorotan?.a?.baru ? (
              <div className="mt-5 grid gap-6 md:grid-cols-[240px_1fr]">
                <div className="relative aspect-[7/5] overflow-hidden rounded-[16px] md:aspect-auto md:h-[200px]">
                  <FotoLanskap kode={sorotan.code} kredit="bawah" />
                </div>
                <div className="min-w-0 space-y-4">
                  <h2 className="judul-panel">{sorotan.nama}: Rekomendasi Berubah</h2>
                  <ul className="space-y-1.5 text-[14px] text-tinta-2">
                    <li className="flex items-center gap-2"><Clock className="h-4 w-4 text-hijau" />Terbit {tglPanjang(sorotan.a.berubah)} · laporan {sorotan.a.baru.noticenumber}</li>
                    <li className="flex items-center gap-2"><Waves className="h-4 w-4 text-hijau" />Status saat ini: <LevelPill level={statusOf(sorotan.code)?.level ?? null} text={statusOf(sorotan.code)?.statusText} /></li>
                  </ul>
                  {(sorotan.a.baru.diff?.addedSentences ?? []).length ? (
                    <figure className="kutipan-resmi" data-verbatim="true">
                      <figcaption className="kutipan-atribut">Kalimat baru dari PVMBG · laporan {tglPanjang(sorotan.a.berubah)}</figcaption>
                      <blockquote className="mt-2">{sorotan.a.baru.diff.addedSentences.join(" ")}</blockquote>
                    </figure>
                  ) : null}
                  {radiusBerubah ? (
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="text-[20px] font-extrabold">Radius {radiusLama.join(", ") || "tidak ada"} km → {radiusBaru.join(", ") || "tidak ada"} km</span>
                      <LabelTurunan />
                    </div>
                  ) : null}
                  <div className="flex flex-wrap gap-3 pt-1">
                    <Link to={`/app/jejak?code=${sorotan.code}`} className="btn-utama !pr-2">Lihat Perbandingan <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span></Link>
                    <Link to={`/app/cek-sop?code=${sorotan.code}`} className="btn-kedua">Cek SOP Anda</Link>
                  </div>
                </div>
              </div>
            ) : (
              <p className="mt-5 text-tinta-2">{masihMemuat ? "Memeriksa perubahan rekomendasi terbaru…" : "Belum ada perubahan teks rekomendasi dalam laporan yang dimuat. Lihat riwayat lengkap di halaman Apa yang Berubah."}</p>
            )}
          </section>

          <section className="panel">
            <span className="eyebrow">Kenapa Lensa?</span>
            <h2 className="judul-panel mt-2">Resmi Tanpa Diubah.</h2>
            <ul className="mt-6 grid gap-3">
              {ALASAN.map(({ teks, Ikon }) => (
                <li key={teks} className="chip-poin"><span className="ikon"><Ikon className="h-4 w-4" /></span>{teks}</li>
              ))}
            </ul>
          </section>
        </div>

        {/* Sambungkan Sistem Anda (§6.7). Seksi Suara Pengguna disembunyikan: belum ada kutipan asli berizin (§6.6). */}
        <section className="kontur-oranye overflow-hidden rounded-[32px] bg-tinta text-white shadow-[var(--shadow-lembut)]">
          <div className="relative h-36 overflow-hidden">
            <FotoLanskap kode="BRO" kredit="bawah" className="opacity-85" />
          </div>
          <div className="grid gap-6 p-8 lg:grid-cols-[1fr_1.2fr] lg:items-center lg:p-10">
            <div>
              <span className="eyebrow !text-pakis">Untuk pengembang</span>
              <h2 className="mt-2 text-[28px] font-extrabold leading-[34px] tracking-[-0.01em] text-white">Sambungkan Sistem Anda.</h2>
              <p className="mt-2 text-white/80">Feed perubahan rekomendasi, satu entri setiap kali teks PVMBG berubah.</p>
            </div>
            <div>
              <div className="flex items-center gap-2 rounded-full bg-white p-1.5 pl-5">
                <label htmlFor="alamat-feed" className="sr-only">Alamat feed</label>
                <input id="alamat-feed" readOnly value={feedUrl} className="min-w-0 flex-1 !border-0 !bg-transparent !p-0 font-mono !text-[13px] !text-tinta focus:!outline-none" onFocus={(e) => e.currentTarget.select()} />
                <button type="button" onClick={salin} className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-hijau text-white" aria-label="Salin alamat feed"><Copy className="h-4 w-4" /></button>
              </div>
              <p className="mt-3 text-[13px] text-white/75" aria-live="polite">
                {tersalin === "ok" ? "Alamat feed tersalin." : tersalin === "gagal" ? "Browser menolak menyalin otomatis. Pilih teks di kotak lalu salin manual." : "Feed ini dibaca oleh sistem Anda. Lensa tidak mengirim notifikasi."}
                {" "}<Link to="/app/feed" className="font-semibold text-white underline underline-offset-4">Dokumentasi API</Link>
              </p>
            </div>
          </div>
        </section>

        {/* Banner penutup (§6.8) */}
        <section className="relative overflow-hidden rounded-[32px] shadow-[var(--shadow-lembut)]">
          <div className="absolute inset-0">
            <FotoLanskap kode="MAR" kredit="tidak" />
          </div>
          <div className="absolute inset-0 bg-[linear-gradient(90deg,rgba(21,32,28,.92)_0%,rgba(21,32,28,.8)_45%,rgba(21,32,28,.15)_80%)]" />
          <div aria-hidden="true" className="kontur-oranye absolute inset-0" />
          {fotoGunung("MAR") ? <span className="pointer-events-none absolute bottom-2 right-3 z-10 rounded-full bg-black/45 px-2 py-0.5 text-[10px] leading-4 text-white/90">Foto: {fotoGunung("MAR")!.pembuat} · {fotoGunung("MAR")!.lisensi}</span> : null}
          <div className="relative grid gap-8 px-8 py-12 lg:grid-cols-[1fr_auto] lg:items-center lg:px-12 lg:py-16">
            <div className="max-w-[560px]">
              <span className="eyebrow !text-pakis">Bawa ke musyawarah desa</span>
              <h2 className="mt-3 text-[32px] font-extrabold leading-[38px] tracking-[-0.02em] text-white lg:text-[40px] lg:leading-[46px]">Siap Membawa Informasi Resmi ke Desa?</h2>
              <p className="mt-3 text-[17px] leading-7 text-white/85">Satu halaman A4 berbahasa sederhana untuk balai desa.</p>
              <Link to="/app/lembar-desa" className="btn-utama mt-7 !pr-2">Cetak Lembar Desa <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span></Link>
            </div>
            <Link to="/app/lembar-desa" className="kaca flex w-[230px] items-center gap-3 rounded-[24px] p-4 text-tinta">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-hijau text-white"><Printer className="h-5 w-5" /></span>
              <span><span className="block text-[15px] font-extrabold">Lembar Desa</span><span className="block text-[13px] text-tinta-2">Satu halaman A4</span></span>
            </Link>
          </div>
        </section>

        <p className="px-1 text-[13px] text-tinta-2">
          Status dan rekomendasi diambil dari MAGMA Indonesia{status.data?.meta ? `, ${formatWib((status.data.meta as any).diambil || status.data.meta.fetchedAt)} WIB` : ""}. Badge status memakai warna resmi MAGMA.
        </p>
      </main>

      <SiteFooter />
    </div>
  );
}
