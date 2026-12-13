import { useMemo, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, Crosshair, MapPin, X } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { FACILITY_META, type FacilityCategory, type FacilityPoint } from "../lib/facilities";
import { RiskMap, type FacilityVisibility, type MapPoint, type TargetTerbang } from "./RiskMap";
import { LabelTurunan, LevelPill } from "./ui";

function jarakKm(aLat: number, aLon: number, bLat: number, bLon: number) {
  const rad = (d: number) => (d * Math.PI) / 180;
  const dLat = rad(bLat - aLat);
  const dLon = rad(bLon - aLon);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(aLat)) * Math.cos(rad(bLat)) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
}

type Lokasi = MapPoint & { akurasi?: number; dari: "gps" | "klik" };
type StatusGps = "diam" | "mencari" | "ditolak" | "tidak-ada" | "habis-waktu" | "tidak-didukung";

const PESAN_GPS: Record<Exclude<StatusGps, "diam" | "mencari">, string> = {
  ditolak: "Izin lokasi ditolak. Aktifkan izin lokasi untuk situs ini di peramban, lalu coba lagi. Anda juga bisa mengeklik titik di peta.",
  "tidak-ada": "Lokasi perangkat tidak tersedia saat ini. Coba lagi, atau klik titik di peta.",
  "habis-waktu": "Pencarian lokasi melewati batas waktu. Coba lagi, atau klik titik di peta.",
  "tidak-didukung": "Peramban ini tidak mendukung pencarian lokasi. Klik titik di peta untuk memeriksa.",
};

function Lapisan({ aktif, warna, label, onClick }: { aktif: boolean; warna: string; label: string; onClick: () => void }) {
  return (
    <button
      type="button"
      aria-pressed={aktif}
      onClick={onClick}
      className={`inline-flex min-h-[40px] items-center gap-2 rounded-full px-4 text-[13px] font-semibold transition ${aktif ? "bg-kartu text-tinta shadow-[var(--shadow-lembut)] ring-2" : "bg-pasir text-tinta-2 ring-1 ring-garis hover:bg-kartu"}`}
      style={aktif ? { ["--tw-ring-color" as string]: warna } : undefined}
    >
      <span className="h-2.5 w-2.5 rounded-full" style={{ background: warna, opacity: aktif ? 1 : 0.4 }} />
      {label}
    </button>
  );
}

/**
 * Peta pemantauan Ringkasan: gunung api (warna status resmi), gempa bumi terbaru, kajian gerakan tanah,
 * fasilitas OSM, dan Cek Lokasi yang menerbangkan peta ke posisi pengguna.
 * Koordinat pengguna hanya ada di memori halaman: tidak masuk URL, penyimpanan peramban, atau cache server.
 */
export function PetaPemantauan({
  volcanoes, facilityPoints, photoByCode,
}: {
  volcanoes: any[]; facilityPoints: FacilityPoint[]; photoByCode: Record<string, string | null | undefined>;
}) {
  const [tampilGunung, setTampilGunung] = useState(true);
  const [tampilGempa, setTampilGempa] = useState(true);
  const [tampilTanah, setTampilTanah] = useState(false);
  const [fasilitas, setFasilitas] = useState<FacilityVisibility>({});
  const [halamanGempa, setHalamanGempa] = useState(1);
  const [lokasi, setLokasi] = useState<Lokasi | null>(null);
  const [gps, setGps] = useState<StatusGps>("diam");
  const [terbang, setTerbang] = useState<TargetTerbang | null>(null);

  const gempaQ = useQueries({
    queries: Array.from({ length: halamanGempa }, (_, i) => ({ queryKey: ["quake-map", i + 1], queryFn: () => api.earthquakes(i + 1), staleTime: 300_000 })),
  });
  const tanahQ = useQuery({ queryKey: ["ground-map"], queryFn: () => api.ground(1), staleTime: 300_000, enabled: tampilTanah });

  const gempa = useMemo(() => {
    const semua: any[] = gempaQ.flatMap((q) => ((q.data?.data as any)?.data ?? []) as any[]);
    const unik = new Map<string, any>();
    for (const g of semua) if (g?.id != null && !unik.has(String(g.id))) unik.set(String(g.id), g);
    return [...unik.values()];
  }, [gempaQ]);
  const tanah: any[] = (tanahQ.data?.data as any)?.data ?? [];
  const gempaMemuat = gempaQ.some((q) => q.isLoading || q.isFetching);
  const gempaGagal = gempaQ.some((q) => q.isError);
  const metaGempa = gempaQ[0]?.data?.meta as any;
  const waktuGempa = metaGempa?.fetchedAt || metaGempa?.fetched_at || metaGempa?.diambil;

  const hitungFasilitas = useMemo(() => {
    const out: Record<FacilityCategory, number> = { rumah_sakit: 0, puskesmas_klinik: 0, pos: 0, kantor_desa: 0, titik_kumpul: 0 };
    for (const f of facilityPoints) out[f.kategori] += 1;
    return out;
  }, [facilityPoints]);

  const risk = useQuery({
    queryKey: ["my-location", lokasi?.lat, lokasi?.lng],
    queryFn: () => api.myLocation(lokasi!.lat, lokasi!.lng),
    enabled: Boolean(lokasi),
    staleTime: 0,
    gcTime: 0,
    retry: false,
  });
  const hasil: any = (risk.data as any)?.data?.data ?? (risk.data as any)?.data ?? null;

  const terdekat = useMemo(() => {
    if (!lokasi) return null;
    let best: any = null;
    for (const v of volcanoes) {
      if (typeof v?.lat !== "number" || typeof v?.lon !== "number") continue;
      const d = jarakKm(lokasi.lat, lokasi.lng, v.lat, v.lon);
      if (!best || d < best.jarak) best = { ...v, jarak: d };
    }
    return best;
  }, [lokasi, volcanoes]);

  const cekLokasi = () => {
    if (!("geolocation" in navigator)) { setGps("tidak-didukung"); return; }
    setGps("mencari");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const titik = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        setLokasi({ ...titik, akurasi: pos.coords.accuracy, dari: "gps" });
        setTerbang({ ...titik, zoom: 12, nonce: Date.now() });
        setGps("diam");
      },
      (err) => setGps(err.code === 1 ? "ditolak" : err.code === 3 ? "habis-waktu" : "tidak-ada"),
      { enableHighAccuracy: true, timeout: 10_000, maximumAge: 0 },
    );
  };
  const hapusLokasi = () => { setLokasi(null); setGps("diam"); };
  const fokusGempa = (g: any) => {
    if (typeof g.latitude !== "number" || typeof g.longitude !== "number") return;
    setTampilGempa(true);
    setTerbang({ lat: g.latitude, lng: g.longitude, zoom: 8, nonce: Date.now() });
  };

  return (
    <section className="panel space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="eyebrow">Peta pemantauan</span>
          <h2 className="judul-panel mt-2">Gunung Api, Gempa Bumi, dan Lokasi Anda.</h2>
          <p className="mt-2 max-w-[70ch] text-[16px] leading-[26px] text-tinta-2">
            Status gunung api, gempa bumi terbaru, dan kajian gerakan tanah dari MAGMA PVMBG. Tekan Cek Lokasi untuk menerbangkan peta ke posisi Anda dan melihat zona resmi di sana.
          </p>
        </div>
        <Link to="/app/peta" className="btn-semua">Buka Peta Lengkap <ArrowRight className="h-4 w-4" /></Link>
      </div>

      <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Lapisan peta">
        <Lapisan aktif={tampilGunung} warna="#1A7A50" label={`Gunung Api (${volcanoes.length})`} onClick={() => setTampilGunung((v) => !v)} />
        <Lapisan aktif={tampilGempa} warna="#DC2626" label={`Gempa Bumi (${gempaMemuat && !gempa.length ? "…" : gempa.length})`} onClick={() => setTampilGempa((v) => !v)} />
        <Lapisan aktif={tampilTanah} warna="#D97706" label={`Gerakan Tanah${tampilTanah ? ` (${tanahQ.isLoading ? "…" : tanah.length})` : ""}`} onClick={() => setTampilTanah((v) => !v)} />
        {(Object.keys(FACILITY_META) as FacilityCategory[]).map((k) => (
          <Lapisan key={k} aktif={Boolean(fasilitas[k])} warna={FACILITY_META[k].color} label={`${FACILITY_META[k].label} (${hitungFasilitas[k]})`} onClick={() => setFasilitas((p) => ({ ...p, [k]: !p[k] }))} />
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_380px]">
        <div className="min-w-0 space-y-3 xl:sticky xl:top-24 xl:self-start">
          <div className="overflow-hidden rounded-[24px] border-[6px] border-white shadow-[var(--shadow-lembut)] [&_.leaflet-container]:!h-[640px] [&>div]:!rounded-none [&>div]:!border-0 [&>div]:!shadow-none">
            <RiskMap
              volcanoes={volcanoes}
              ground={tanah}
              quakes={gempa}
              point={lokasi}
              onPick={(p) => { setLokasi({ ...p, dari: "klik" }); setGps("diam"); }}
              showVolcanoes={tampilGunung}
              showGround={tampilTanah}
              showQuakes={tampilGempa}
              facilities={facilityPoints}
              facilityVisibility={fasilitas}
              photoByCode={photoByCode}
              center={[-2.5, 118]}
              zoom={4.4}
              zoomSnap={0.1}
              akurasi={lokasi?.dari === "gps" ? lokasi.akurasi : undefined}
              labelTitik={lokasi?.dari === "gps" ? "Lokasi Anda saat ini" : "Titik diperiksa"}
              terbangKe={terbang}
            />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {[[4, "IV", "Awas"], [3, "III", "Siaga"], [2, "II", "Waspada"], [1, "I", "Normal"]].map(([n, r, nama]) => (
              <LevelPill key={String(n)} level={Number(n)} text={`Level ${r} (${nama})`} />
            ))}
          </div>
          <p className="text-[13px] leading-[20px] text-tinta-2">
            Pin gunung api diwarnai status resmi. Klik peta untuk memeriksa titik lain. Peta dasar &copy; OpenStreetMap. Gunung api, gempa bumi, dan gerakan tanah dari MAGMA PVMBG. Fasilitas dari OpenStreetMap, mungkin tidak lengkap; titik kumpul belum tentu ditetapkan BPBD.
          </p>
        </div>

        <div className="min-w-0 space-y-4">
          <div className="kartu p-6">
            <span className="eyebrow">Cek lokasi</span>
            <h3 className="judul-panel mt-1 !text-[22px] !leading-[28px]">Zona Resmi di Tempat Anda.</h3>

            {!lokasi ? (
              <>
                <p className="mt-2 text-[15px] leading-[24px] text-tinta-2">Peta terbang ke posisi perangkat Anda, lalu zona resmi MAGMA di titik itu ditampilkan apa adanya.</p>
                <button type="button" className="btn-utama mt-4 w-full !pr-2" onClick={cekLokasi} disabled={gps === "mencari"}>
                  <Crosshair className="h-4 w-4" />{gps === "mencari" ? "Mencari lokasi…" : "Cek Lokasi Saya"}
                  <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span>
                </button>
                <p className="mt-3 text-[13px] leading-[20px] text-tinta-2">Atau klik titik di peta. Posisi Anda hanya dipakai di peramban ini dan tidak disimpan.</p>
              </>
            ) : (
              <div className="mt-3 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="text-[13px] leading-[20px] text-tinta-2">
                    <span className="inline-flex items-center gap-1.5 font-semibold text-tinta"><MapPin className="h-4 w-4 text-hijau" />{lokasi.dari === "gps" ? "Lokasi Anda saat ini" : "Titik yang diperiksa"}</span>
                    <div className="mt-0.5 font-mono text-[12px]">{lokasi.lat.toFixed(5)}, {lokasi.lng.toFixed(5)}{lokasi.akurasi ? ` · akurasi sekitar ${Math.round(lokasi.akurasi)} m` : ""}</div>
                  </div>
                  <button type="button" className="btn-semua shrink-0" onClick={hapusLokasi} aria-label="Hapus lokasi dari peta"><X className="h-4 w-4" />Hapus</button>
                </div>

                {risk.isLoading ? (
                  <div className="rounded-[16px] bg-hijau-muda px-4 py-3 text-[14px] text-hijau-tua" role="status">Memeriksa zona resmi di MAGMA…</div>
                ) : risk.isError ? (
                  <div className="rounded-[16px] bg-beku px-4 py-3 text-[14px] text-tinta" role="alert">Zona resmi di titik ini belum bisa diperiksa sekarang. Coba lagi dalam beberapa menit, atau lihat MAGMA langsung.</div>
                ) : hasil ? (
                  <dl className="space-y-2 text-[14px]">
                    <div className="flex flex-wrap gap-2">
                      <span className="rounded-full bg-hijau-muda px-3 py-1 text-[12px] font-semibold text-hijau-tua">{hasil.provinsi || "Provinsi tidak terdeteksi"}</span>
                      <span className="rounded-full bg-pasir px-3 py-1 text-[12px] font-semibold text-tinta-2 ring-1 ring-garis">{hasil.kab_kota || "Kab/kota tidak terdeteksi"}</span>
                    </div>
                    <div className="kutipan-resmi !px-4 !py-3" data-verbatim="true">
                      <div className="kutipan-atribut">Gunung api · peta resmi PVMBG</div>
                      {hasil.volcano && typeof hasil.volcano === "object" && Object.keys(hasil.volcano).length ? (
                        <div className="mt-1 space-y-0.5">{Object.entries(hasil.volcano).slice(0, 6).map(([k, v]) => <div key={k}><span className="text-tinta-2">{k}:</span> {String(v)}</div>)}</div>
                      ) : <div className="mt-1 text-tinta-2">Titik ini tidak berada di dalam poligon layer kawasan rawan gunung api MAGMA.</div>}
                    </div>
                    <div className="kutipan-resmi !px-4 !py-3" data-verbatim="true">
                      <div className="kutipan-atribut">Gerakan tanah · peta resmi PVMBG</div>
                      {hasil.ground_movement ? (
                        <div className="mt-1"><div className="font-semibold">{hasil.ground_movement.unsur || hasil.ground_movement.zona || "Ada data"}</div>{hasil.ground_movement.keterangan ? <div className="mt-0.5 text-tinta-2">{hasil.ground_movement.keterangan}</div> : null}</div>
                      ) : <div className="mt-1 text-tinta-2">Tidak ada data zona gerakan tanah di titik ini.</div>}
                    </div>
                    <div className="kutipan-resmi !px-4 !py-3" data-verbatim="true">
                      <div className="kutipan-atribut">Gempa bumi · peta resmi PVMBG</div>
                      {hasil.earthquake ? (
                        <div className="mt-1"><div className="font-semibold">{hasil.earthquake.kelas || "Ada data"}</div>{hasil.earthquake.namobj ? <div className="mt-0.5 text-tinta-2">{hasil.earthquake.namobj}</div> : null}</div>
                      ) : <div className="mt-1 text-tinta-2">Tidak ada data zona gempa bumi di titik ini.</div>}
                    </div>
                    {hasil.tsunami ? (
                      <details className="rounded-[16px] bg-pasir px-4 py-3 ring-1 ring-garis">
                        <summary className="cursor-pointer font-semibold text-hijau-tua">Ada data tsunami, lihat rincian</summary>
                        <pre className="mt-2 whitespace-pre-wrap font-mono text-[12px] text-tinta-2">{JSON.stringify(hasil.tsunami, null, 2)}</pre>
                      </details>
                    ) : null}
                  </dl>
                ) : <div className="text-[14px] text-tinta-2">Tidak ada hasil zona untuk titik ini.</div>}

                {terdekat ? (
                  <div className="rounded-[16px] bg-pasir p-4 ring-1 ring-garis">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="text-[13px] font-medium text-tinta-2">Gunung api terdekat</div>
                      <LabelTurunan />
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <span className="text-[17px] font-bold text-tinta">{terdekat.name}</span>
                      <LevelPill level={Number(terdekat.level)} text={terdekat.statusText} />
                    </div>
                    <div className="mt-1 text-[13px] text-tinta-2">Jarak lurus {terdekat.jarak.toFixed(1)} km dari titik. Bukan jarak tempuh.</div>
                    <Link to={`/app/jejak?code=${terdekat.code}`} className="btn-semua mt-3">Lihat Rekomendasi Resmi <ArrowRight className="h-4 w-4" /></Link>
                  </div>
                ) : null}
                <p className="text-[12px] leading-[18px] text-tinta-2">Dikutip apa adanya dari MAGMA PVMBG. Lensa tidak menyimpulkan aman atau tidak. Ikuti arahan PVMBG dan BPBD.</p>
              </div>
            )}

            <div aria-live="polite">
              {gps !== "diam" && gps !== "mencari" ? <div className="mt-3 rounded-[16px] bg-beku px-4 py-3 text-[14px] leading-[22px] text-tinta" role="alert">{PESAN_GPS[gps]}</div> : null}
            </div>
          </div>

          <div className="kartu p-6">
            <div className="flex items-baseline justify-between gap-3">
              <h3 className="text-[18px] font-extrabold text-tinta">Gempa Bumi Terbaru</h3>
              <span className="text-[13px] text-tinta-2">{gempa.length} tercatat</span>
            </div>
            {gempaGagal && !gempa.length ? (
              <p className="mt-3 rounded-[16px] bg-beku px-4 py-3 text-[14px] text-tinta" role="alert">Riwayat gempa belum bisa dimuat. Coba muat ulang halaman.</p>
            ) : gempaMemuat && !gempa.length ? (
              <p className="mt-3 text-[14px] text-tinta-2" role="status">Memuat riwayat gempa…</p>
            ) : !gempa.length ? (
              <p className="mt-3 text-[14px] text-tinta-2">Belum ada data gempa bumi dari MAGMA.</p>
            ) : (
              <ul className="mt-3 divide-y divide-garis">
                {gempa.slice(0, 4).map((g) => (
                  <li key={g.id}>
                    <button type="button" onClick={() => fokusGempa(g)} className="flex w-full items-start gap-3 py-3 text-left hover:text-hijau-tua">
                      <span className="grid h-10 min-w-[44px] shrink-0 place-items-center rounded-[12px] bg-[#FDECEA] px-2 text-[14px] font-extrabold text-[#B42318]">M {g.magnitude ?? "?"}</span>
                      <span className="min-w-0">
                        <span className="block truncate text-[14px] font-semibold text-tinta">{g.lokasi || g.kota_terdekat || g.judul || "Lokasi tidak tersedia"}</span>
                        <span className="block text-[12px] text-tinta-2">{formatWib(String(g.local_datetime || g.date || "")) || "Waktu tidak tersedia"}{g.kedalaman != null ? ` · kedalaman ${g.kedalaman}` : ""}</span>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-3 flex flex-wrap gap-2">
              {halamanGempa < 5 ? <button type="button" className="btn-semua" onClick={() => setHalamanGempa((n) => n + 1)} disabled={gempaMemuat}>{gempaMemuat ? "Memuat…" : "Muat Sebelumnya"}</button> : null}
              <Link to="/app/gempa-tsunami" className="btn-semua">Semua Gempa <ArrowRight className="h-4 w-4" /></Link>
            </div>
            {waktuGempa ? <p className="mt-3 text-[12px] leading-[18px] text-tinta-2">Diambil {formatWib(String(waktuGempa))} WIB. Sumber: MAGMA PVMBG.</p> : null}
          </div>
        </div>
      </div>
    </section>
  );
}
