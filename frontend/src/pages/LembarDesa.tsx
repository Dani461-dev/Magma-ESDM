import { QrKode } from "../components/QrKode";
import { BagikanWhatsApp, PENUTUP_PESAN } from "../components/BagikanWhatsApp";
import { IkutiTempat } from "../components/IkutiTempat";
import { IsiTempatSaya } from "./TempatSaya";
import { bacaTempat } from "../lib/ikuti";
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { Bell, Printer, MapPinned, Crosshair, FileText, History, AlertTriangle, Phone, ExternalLink, Download, Search } from "lucide-react";
import { api } from "../lib/api";
import { PilihWilayah, type TitikWilayah } from "../components/PilihWilayah";
import { formatDate, formatWib } from "../lib/format";
import { DataMeta } from "../components/Compliance";
import { PageHeader, Card, CardBody, Badge, Empty, Loading, ErrorBox } from "../components/ui";

type Tab = "titik" | "perubahan" | "diikuti";

/** Titik terakhir disimpan per tab browser, supaya muat ulang halaman tidak menghapus lembar. Titik dari GPS tidak disimpan. */
const KUNCI_SESI = "lensa-lembar-terakhir";
type SesiLembar = { lat: string; lon: string; nama: string; kabupaten: string };
function bacaSesi(): SesiLembar | null {
  try {
    const x = JSON.parse(sessionStorage.getItem(KUNCI_SESI) || "null");
    if (x && Number.isFinite(Number(x.lat)) && Number.isFinite(Number(x.lon))) return x;
  } catch { /* abaikan */ }
  return null;
}

/** Alamat halaman ini sendiri, untuk QR: selalu benar di domain mana pun aplikasi dibuka. */
const alamatApp = typeof window !== "undefined" ? window.location.origin + window.location.pathname : "";

type PointInput = {
  lat: number;
  lon: number;
  nama: string;
  kabupaten: string;
  radiusKajian: number;
  radiusFasilitas: number;
};

export function LembarDesa() {
  const statusList = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const volcanoes: any[] = (statusList.data?.data as any)?.volcanoes ?? (statusList.data?.data as any)?.gunung ?? [];

  const [params] = useSearchParams();
  const [sesi] = useState<SesiLembar | null>(() => (params.get("lat") || params.get("code") ? null : bacaSesi()));
  const [tab, setTab] = useState<Tab>(params.get("tab") === "perubahan" ? "perubahan" : params.get("tab") === "diikuti" ? "diikuti" : "titik");
  const [jumlahIkut, setJumlahIkut] = useState(() => bacaTempat().length);
  useEffect(() => {
    const segarkan = () => setJumlahIkut(bacaTempat().length);
    window.addEventListener("lensa-tempat-berubah", segarkan);
    return () => window.removeEventListener("lensa-tempat-berubah", segarkan);
  }, []);
  const [code, setCode] = useState(params.get("code") || "");
  const [nama, setNama] = useState(params.get("nama") || sesi?.nama || "");
  const [kabupaten, setKabupaten] = useState(params.get("kabupaten") || sesi?.kabupaten || "");
  const [lat, setLat] = useState(params.get("lat") || sesi?.lat || "");
  const [lon, setLon] = useState(params.get("lon") || sesi?.lon || "");
  const [radiusKajian, setRadiusKajian] = useState(10);
  const [radiusFasilitas, setRadiusFasilitas] = useState(5);
  const [point, setPoint] = useState<PointInput | null>(() => {
    if (sesi) return { lat: Number(sesi.lat), lon: Number(sesi.lon), nama: sesi.nama || "Titik dipilih", kabupaten: sesi.kabupaten, radiusKajian: 10, radiusFasilitas: 5 };
    const pLat = Number(params.get("lat")); const pLon = Number(params.get("lon"));
    if (!params.get("lat") || !params.get("lon") || !Number.isFinite(pLat) || !Number.isFinite(pLon)) return null;
    return { lat: pLat, lon: pLon, nama: params.get("nama") || "Titik dipilih", kabupaten: params.get("kabupaten") || "", radiusKajian: 10, radiusFasilitas: 5 };
  });
  const [inputNote, setInputNote] = useState<string | null>(null);
  const [cari, setCari] = useState("");
  const [cariQ, setCariQ] = useState("");
  const hasilDesa = useQuery({ queryKey: ["desa", cariQ], queryFn: () => api.desa(cariQ), enabled: cariQ.length >= 3, retry: false });
  const barisDesa: any[] = (hasilDesa.data?.data as any)?.hasil ?? [];
  const [kabTouched, setKabTouched] = useState(Boolean(params.get("kabupaten") || sesi?.kabupaten));
  // Titik dari GPS: tautan yang dibagikan memuat lokasi pengguna, jadi diberi tahu sebelum dibagikan.
  const [dariGps, setDariGps] = useState(false);

  useEffect(() => {
    if (!point || dariGps) return;
    try { sessionStorage.setItem(KUNCI_SESI, JSON.stringify({ lat: String(point.lat), lon: String(point.lon), nama: point.nama, kabupaten: point.kabupaten })); } catch { /* penyimpanan penuh atau dimatikan */ }
  }, [point, dariGps]);

  const selected = useMemo(() => volcanoes.find((v) => v.code === code), [volcanoes, code]);
  const nLat = Number(lat);
  const nLon = Number(lon);
  const coordsValid = lat.trim() !== "" && lon.trim() !== "" && Number.isFinite(nLat) && Number.isFinite(nLon) && nLat >= -90 && nLat <= 90 && nLon >= -180 && nLon <= 180;

  const geo = useQuery({
    queryKey: ["lembar-geo", coordsValid ? nLat : null, coordsValid ? nLon : null],
    queryFn: () => api.myLocation(nLat, nLon),
    enabled: coordsValid,
    staleTime: 300_000,
    retry: false,
  });

  useEffect(() => {
    if (kabTouched || !geo.data) return;
    const inner: any = (geo.data as any)?.data?.data ?? (geo.data as any)?.data;
    const kab = inner?.kab_kota;
    if (typeof kab === "string" && kab.trim()) setKabupaten(kab.trim());
  }, [geo.data, kabTouched]);

  const makePoint = (): PointInput | null => {
    if (!Number.isFinite(nLat) || !Number.isFinite(nLon)) { setInputNote("Isi lintang dan bujur yang valid."); return null; }
    if (nLat < -90 || nLat > 90 || nLon < -180 || nLon > 180) { setInputNote("Lintang/bujur di luar rentang yang sah."); return null; }
    setInputNote(null);
    return { lat: nLat, lon: nLon, nama: nama || "Titik dipilih", kabupaten, radiusKajian, radiusFasilitas };
  };

  useEffect(() => {
    if (!coordsValid) return;
    const timer = setTimeout(() => {
      const next = { lat: nLat, lon: nLon, nama: nama || "Titik dipilih", kabupaten, radiusKajian, radiusFasilitas };
      setPoint(next);
    }, 900);
    return () => clearTimeout(timer);
  }, [coordsValid, nLat, nLon, nama, kabupaten, radiusKajian, radiusFasilitas]);

  const applyVolcano = (nextCode: string) => {
    setDariGps(false);
    setCode(nextCode);
    const v = volcanoes.find((item) => item.code === nextCode);
    if (!v) return;
    if (typeof v.lat === "number") setLat(String(v.lat));
    if (typeof v.lon === "number") setLon(String(v.lon));
    setKabupaten(v.kabupaten || "");
    setKabTouched(false);
    setNama((prev) => prev || `Sekitar Gunung ${v.name || v.nama || nextCode}`);
    setInputNote(null);
  };

  const useMyLocation = () => {
    setInputNote(null);
    if (!navigator.geolocation) { setInputNote("Perangkat/browser tidak mendukung geolokasi."); return; }
    navigator.geolocation.getCurrentPosition(
      (pos) => { setLat(String(pos.coords.latitude)); setLon(String(pos.coords.longitude)); setDariGps(true); },
      () => setInputNote("Izin lokasi ditolak atau lokasi tidak tersedia."),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const pilihDesa = (r: any) => {
    setDariGps(false);
    setNama(`Desa ${r.nama}`);
    setKabupaten(r.kabupaten || "");
    setKabTouched(true);
    setCariQ("");
    if (r.lat != null && r.lon != null) {
      setLat(String(r.lat)); setLon(String(r.lon));
      setInputNote(null);
    } else {
      // Belum ada titik acuan di data Lensa: minta titik perkiraan dari nama wilayah, dan beri tahu warga.
      setLat(""); setLon(""); setPoint(null);
      setInputNote(`Mencari titik perkiraan Desa ${r.nama}…`);
      api.wilayahTitik(r.kode)
        .then((res: any) => {
          const d = res.data;
          if (!d?.ditemukan) {
            setInputNote(`Titik Desa ${r.nama} belum bisa ditemukan. Tekan "Pakai lokasi saya" saat berada di desa, atau isi koordinat di pengaturan lanjutan.`);
            return;
          }
          setNama(`Desa ${r.nama} (titik perkiraan)`);
          setLat(String(d.lat)); setLon(String(d.lon));
          setInputNote(d.catatan);
        })
        .catch(() => setInputNote(`Titik Desa ${r.nama} belum bisa dicari saat ini. Tekan "Pakai lokasi saya" saat berada di desa, atau isi koordinat di pengaturan lanjutan.`));
    }
  };

  const dariMenuWilayah = (t: TitikWilayah) => {
    setDariGps(false);
    setNama(`Desa ${t.desa}${t.resmi ? "" : " (titik perkiraan)"}`);
    setKabupaten(t.kabupaten || "");
    setKabTouched(true);
    setLat(String(t.lat)); setLon(String(t.lon));
    setInputNote(t.catatan);
  };

  const build = () => {
    const next = makePoint();
    if (next) setPoint(next);
  };

  const lembar = useQuery({
    queryKey: ["lembar-desa", point?.lat, point?.lon, point?.nama, point?.kabupaten, point?.radiusKajian, point?.radiusFasilitas],
    queryFn: () => api.lembarDesa({ lat: point!.lat, lon: point!.lon, nama: point!.nama, kabupaten: point!.kabupaten, radius_kajian_km: point!.radiusKajian, radius_fasilitas_km: point!.radiusFasilitas }),
    enabled: Boolean(point),
    retry: 0,
  });

  const perubahan = useQuery({
    queryKey: ["lembar-perubahan", code],
    queryFn: () => api.lembarPerubahan(code),
    enabled: tab === "perubahan" && Boolean(code),
    retry: 0,
  });

  const [csvSibuk, setCsvSibuk] = useState(false);
  const [csvGalat, setCsvGalat] = useState<string | null>(null);
  const unduhCsv = async () => {
    if (!point) return;
    setCsvSibuk(true); setCsvGalat(null);
    try {
      const blob = await api.fasilitasCsv(point.lat, point.lon, point.radiusFasilitas);
      const url = URL.createObjectURL(blob);
      const a = Object.assign(document.createElement("a"), { href: url, download: `daftar-fasilitas-${(point.nama || "titik").replace(/[^\w-]+/g, "-").toLowerCase()}.csv` });
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      setCsvGalat(e instanceof Error ? e.message : "Daftar fasilitas gagal diunduh.");
    } finally {
      setCsvSibuk(false);
    }
  };

  const d: any = (lembar.data as any)?.data;
  const zona = d?.zona_resmi || {};
  const lapisan: any[] = zona.lapisan || [];
  const gunung = d?.gunung_api_terdekat || {};
  const daftarGunung: any[] = gunung.daftar || [];
  const kajian = d?.kajian_sekitar || {};
  const hasilKajian: any[] = kajian.hasil || [];
  const fas = d?.fasilitas || {};
  const perJenis: any[] = fas.per_jenis || [];
  const kontak = d?.kontak_bpbd || {};
  const tindakan = d?.jenis_tindakan_terbanyak || {};
  const kategori: any[] = tindakan.kategori || [];
  const kalimat: string[] = d?.kalimat_wajib || [];

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Cek desa saya"
        title="Lembar Desa"
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <button className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark" onClick={() => window.print()}><Printer className="h-4 w-4" />Cetak / PDF</button>
          </div>
        }
      />

      <div className="flex flex-wrap gap-2 rounded-2xl border border-line bg-white p-2 shadow-[0_1px_2px_rgba(15,23,42,.04)] print:hidden">
        {([
          ["titik", "Lembar Titik", MapPinned],
          ["perubahan", "Lembar Perubahan", History],
          ["diikuti", "Desa yang Saya Ikuti", Bell],
        ] as const).map(([id, label, Icon]) => (
          <button key={id} onClick={() => setTab(id)} className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab === id ? "bg-primary text-white shadow-[0_6px_16px_rgba(15,23,42,.2)]" : "text-muted hover:bg-[#EFF6FF] hover:text-ink"}`}>
            <Icon className="h-4 w-4" />{label}
            {id === "diikuti" && jumlahIkut > 0 ? <span className={`rounded-full px-2 py-0.5 text-[12px] font-bold ${tab === id ? "bg-white text-primary" : "bg-[#FF7A1A] text-tinta"}`}>{jumlahIkut}</span> : null}
          </button>
        ))}
      </div>

      {tab === "titik" ? (
        <>
          <Card className="print:hidden">
            <CardBody className="space-y-4">
              <div>
                <h2 className="text-[20px] font-bold text-tinta">Desa mana yang ingin Anda cek?</h2>
                <p className="mt-1 text-[15px] text-tinta-2">Ketik nama desa (boleh ditambah nama kabupaten), atau pakai lokasi Anda sekarang.</p>
              </div>
              <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setCariQ(cari.trim()); }}>
                <label htmlFor="cari-desa" className="sr-only">Nama desa</label>
                <input id="cari-desa" type="search" value={cari} onChange={(e) => setCari(e.target.value)} placeholder="Contoh: Kota Kulon Garut" className="min-w-0 flex-1 rounded-xl border border-line bg-white px-3 py-2.5 text-[16px]" />
                <button type="submit" className="btn-utama"><Search className="h-4 w-4" />Cari desa</button>
                <button type="button" className="btn-kedua" onClick={useMyLocation}><Crosshair className="h-4 w-4 text-hijau" />Pakai lokasi saya</button>
              </form>
              {cariQ.length >= 3 ? (
                hasilDesa.isLoading ? <Loading label="Mencari desa…" />
                : hasilDesa.isError ? <div className="text-[14px] text-tinta-2">Pencarian desa belum bisa dipakai saat ini. Pakai lokasi Anda, atau isi titik di pengaturan lanjutan.</div>
                : barisDesa.length === 0 ? <div className="text-[14px] text-tinta-2">Desa "{cariQ}" belum ditemukan. Periksa ejaannya atau tambahkan nama kecamatan.</div>
                : (
                  <ul className="divide-y divide-garis rounded-xl border border-line bg-white">
                    {barisDesa.slice(0, 8).map((r: any) => (
                      <li key={r.kode}>
                        <button type="button" onClick={() => pilihDesa(r)} className="flex min-h-[48px] w-full items-center justify-between gap-3 px-4 py-2 text-left hover:bg-pasir">
                          <span><span className="font-semibold text-tinta">{r.nama}</span> <span className="text-[14px] text-tinta-2">Kec. {r.kecamatan}, {r.kabupaten}</span></span>
                          <span className="shrink-0 text-[12px] text-batu">{r.lat != null ? "Pilih" : "Titik perkiraan"}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )
              ) : cariQ ? <div className="text-[14px] text-tinta-2">Ketik minimal 3 huruf.</div> : null}
              <details className="rounded-xl border border-line bg-[#F8FAFC]">
                <summary className="cursor-pointer px-4 py-3 text-sm font-semibold text-tinta">Atau pilih lewat menu provinsi, kabupaten, kecamatan, desa</summary>
                <div className="border-t border-line p-4 md:max-w-md"><PilihWilayah onTitik={dariMenuWilayah} tombol="Susun lembar desa ini" /></div>
              </details>
              {inputNote ? <div className="rounded-xl border border-garis bg-krem px-4 py-3 text-sm text-hutan">{inputNote}</div> : null}
              <details className="rounded-xl border border-line bg-[#F8FAFC]">
                <summary className="cursor-pointer px-4 py-3 text-sm font-semibold text-tinta">Pengaturan lanjutan (koordinat, jarak pencarian)</summary>
                <div className="space-y-4 border-t border-line p-4">
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Isi titik dari puncak gunung api</div>
                  <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => applyVolcano(e.target.value)}>
                    <option value="">Tidak dipakai</option>
                    {volcanoes.map((v) => <option key={v.code} value={v.code}>{v.name || v.nama}</option>)}
                    {volcanoes.length === 0 ? <option value={code}>{code}</option> : null}
                  </select>
                </label>
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Nama lokasi</div>
                  <input value={nama} onChange={(e) => setNama(e.target.value)} placeholder="Contoh: Balai Desa …" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Kabupaten/kota</div>
                  <input value={kabupaten} onChange={(e) => { setKabupaten(e.target.value); setKabTouched(true); }} placeholder="Contoh: Sleman" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <div className="grid grid-cols-2 gap-3">
                  <label className="block">
                    <div className="mb-1 text-xs font-semibold text-muted">Lintang</div>
                    <input value={lat} onChange={(e) => setLat(e.target.value)} inputMode="decimal" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm font-mono" />
                  </label>
                  <label className="block">
                    <div className="mb-1 text-xs font-semibold text-muted">Bujur</div>
                    <input value={lon} onChange={(e) => setLon(e.target.value)} inputMode="decimal" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm font-mono" />
                  </label>
                </div>
              </div>
              <div className="grid gap-3 md:grid-cols-3">
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Radius kajian (km)</div>
                  <input type="number" min={1} max={100} value={radiusKajian} onChange={(e) => setRadiusKajian(Number(e.target.value))} className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Radius fasilitas (km)</div>
                  <input type="number" min={1} max={50} value={radiusFasilitas} onChange={(e) => setRadiusFasilitas(Number(e.target.value))} className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" />
                </label>
                <div className="flex items-end">
                  <button onClick={build} className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark"><FileText className="h-4 w-4" />Susun lembar</button>
                </div>
              </div>
              {selected ? <div className="text-xs text-muted">Status gunung terpilih: <span className="font-semibold text-ink">{selected.statusText || selected.status || "Tidak tersedia"}</span></div> : null}
              <div className="text-[11px] text-muted">Kabupaten terisi otomatis dari koordinat bila belum diubah manual. Lembar diperbarui otomatis sekitar 1 detik setelah input berubah.</div>
                </div>
              </details>
            </CardBody>
          </Card>

          {!point ? (
            <Empty>Cari nama desa Anda atau tekan “Pakai lokasi saya”. Lembar akan tersusun otomatis.</Empty>
          ) : lembar.isLoading ? <Loading label="Menyusun lembar…" /> : lembar.isError ? <ErrorBox error={lembar.error} /> : d ? (
            <div className="space-y-4">
              {lembar.data?.meta ? <DataMeta meta={lembar.data.meta as any} /> : null}
              <div className="grid gap-3 md:grid-cols-2">
                <IkutiTempat sorot lat={Number(d.lat)} lon={Number(d.lon)} nama={d.nama || point.nama} kabupaten={kabupaten} />
                <BagikanWhatsApp
                  sorot
                  pesan={[
                    `Lembar Desa ${d.nama || "titik terpilih"}${kabupaten ? ` (${kabupaten})` : ""} dari Lensa MAGMA: zona resmi PVMBG di titik desa, rekomendasi gunung api terdekat, kajian gerakan tanah, dan fasilitas penting. Bisa dicetak untuk balai desa.`,
                    `${alamatApp}#/app/lembar-desa?${new URLSearchParams({ lat: String(d.lat), lon: String(d.lon), nama: d.nama || "", kabupaten: kabupaten || "" })}`,
                    PENUTUP_PESAN,
                  ].join("\n\n")}
                  catatan={dariGps ? "Tautan ini memuat titik lokasi Anda saat ini. Bagikan hanya kalau Anda setuju lokasi itu diketahui penerima." : undefined}
                />
              </div>

              <div className="rounded-2xl border border-[#BFDBFE] bg-white p-6 shadow-[0_1px_2px_rgba(15,23,42,.04)] print:border-[#999] print:shadow-none">
                <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-[#0F172A] pb-4">
                  <div>
                    <div className="text-[11px] font-bold tracking-normal text-primary">Lensa MAGMA</div>
                    <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-ink">LEMBAR DESA — INFORMASI TITIK</h2>
                    <p className="mt-1 text-sm text-muted">Untuk dibacakan/ditempel. Bukan kanal peringatan resmi PVMBG.</p>
                  </div>
                  <div className="rounded-xl border border-[#E2E8F0] bg-[#EFF6FF] px-4 py-3 text-right text-xs">
                    <div className="font-semibold text-ink">Sumber: MAGMA PVMBG</div>
                    <div className="mt-1 text-muted">Dicetak: {formatWib(d.tanggal_cetak)}</div>
                    <div className="mt-1 font-mono text-[10px] text-muted">{Number(d.lat).toFixed(5)}, {Number(d.lon).toFixed(5)}</div>
                    <div className="mt-3"><QrKode url={`${alamatApp}#/app/lembar-desa?${new URLSearchParams({ lat: String(d.lat), lon: String(d.lon), nama: d.nama || "", kabupaten: kabupaten || "" })}`} /></div>
                  </div>
                </div>

                <div className="mt-5 grid gap-4 md:grid-cols-3">
                  <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">LOKASI</div>
                    <div className="mt-1 text-lg font-bold text-ink">{d.nama || "Titik dipilih"}</div>
                    <div className="mt-1 text-sm text-muted">{kabupaten || "Kabupaten tidak diisi"}</div>
                    <div className="mt-2 text-[11px] text-muted">Radius kajian {d.radius_kajian_km} km · fasilitas {fas.radius_km ?? "-"} km</div>
                  </div>
                  <div className="rounded-xl border border-line bg-[#F8FAFC] p-4 md:col-span-2">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Zona resmi PVMBG di titik ini</div>
                    {lapisan.length === 0 ? <div className="mt-2 text-sm text-muted">Titik ini tidak masuk zona mana pun di peta resmi.</div> : (
                      <div className="mt-2 space-y-3">
                        {lapisan.map((l: any) => (
                          <div key={l.lapisan}>
                            <div className="text-xs font-semibold text-ink">{l.nama_lapisan}</div>
                            {l.status === "ada" ? (
                              <div className="mt-1 flex flex-wrap gap-2">
                                {l.zona.map((z: any, i: number) => (
                                  <div key={i} className="rounded-lg border border-line bg-white px-2.5 py-1.5 text-[11px]">
                                    {z.tampil?.length ? z.tampil.map((t: any) => <span key={t.label} className="mr-2"><span className="text-muted">{t.label}:</span> <span className="font-semibold text-ink">{String(t.nilai)}</span></span>) : <span className="text-muted">Atribut kosong</span>}
                                  </div>
                                ))}
                              </div>
                            ) : l.status === "tidak_dapat_diperiksa" ? (
                              <div className="mt-1 text-[11px] text-batu">Tidak dapat diperiksa{l.alasan ? ` (${l.alasan})` : ""} — lihat MAGMA.</div>
                            ) : <div className="mt-1 text-[11px] text-muted">Tidak ada zona pada titik ini.</div>}
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="mt-3 text-[10px] leading-4 text-muted">{zona.catatan}</div>
                  </div>
                </div>

                <div className="mt-5">
                  <div className="text-[10px] font-bold tracking-normal text-muted">Gunung api terdekat dan rekomendasi PVMBG-nya</div>
                  {daftarGunung.length === 0 ? <div className="mt-2 text-sm text-muted">Tidak ada gunung api terpantau dalam radius {gunung.radius_km ?? 50} km.</div> : (
                    <div className="mt-2 space-y-3">
                      {daftarGunung.map((g: any) => (
                        <div key={g.kode} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div>
                              <div className="text-base font-bold text-ink">{g.nama} <span className="font-mono text-xs text-muted">({g.kode})</span></div>
                              <div className="text-[11px] text-muted">Jarak lurus {Number(g.jarak_km).toFixed(1)} km · {g.status_teks || "Status tidak tersedia"} · {g.status_tanggal || "Tanggal tidak tersedia"}</div>
                            </div>
                            <Badge tone="neutral">Rekomendasi resmi</Badge>
                          </div>
                          <div className="mt-3 whitespace-pre-wrap rounded-lg border border-line bg-white p-3 text-[13px] leading-6 text-[#0F172A]">{g.rekomendasi || "Rekomendasi tidak tersedia. Rujuk magma.esdm.go.id."}</div>
                          <div className="mt-2 text-[10px] text-muted">Nomor laporan: {g.noticenumber || "-"} · Dikutip langsung, tidak diubah Lensa.</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="mt-5 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Kajian PVMBG sekitar</div>
                    {hasilKajian.length === 0 ? <div className="mt-2 text-sm text-muted">{kajian.label_kosong || "Tidak ada kajian di sekitar titik."}</div> : (
                      <div className="mt-2 space-y-2">
                        {hasilKajian.slice(0, 6).map((k: any) => (
                          <div key={k.id} className="rounded-lg border border-line bg-white p-3">
                            <div className="text-sm font-semibold text-ink">{k.judul}</div>
                            <div className="mt-1 text-[11px] text-muted">{k.tanggal ? formatDate(k.tanggal) : "-"} · {k.jarak_km != null ? `${Number(k.jarak_km).toFixed(1)} km dari titik` : "di kabupaten yang sama"} · {[k.kecamatan, k.kabupaten_kota].filter(Boolean).join(", ")}</div>
                            {k.rekomendasi_tampil ? <div className="mt-1 text-[11px] text-muted">{k.rekomendasi_catatan}</div> : null}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Fasilitas penting terdekat</div>
                    {perJenis.length === 0 ? <div className="mt-2 text-sm text-muted">Tidak ada fasilitas dalam radius {fas.radius_km ?? "-"} km.</div> : (
                      <div className="mt-2 space-y-2">
                        {perJenis.map((j: any) => (
                          <div key={j.jenis} className="rounded-lg border border-line bg-white p-3">
                            <div className="text-xs font-bold capitalize text-ink">{j.nama_jenis} <span className="font-normal text-muted">({j.total_dalam_radius} dalam radius)</span></div>
                            <ul className="mt-1 space-y-1">
                              {j.hasil.map((h: any) => (
                                <li key={h.id} className="flex flex-wrap items-baseline justify-between gap-x-3 text-[12px] text-ink">
                                  <span>{h.nama || "Tanpa nama"} <span className="text-muted">· {Number(h.jarak_km).toFixed(1)} km</span></span>
                                  <span className="text-[11px] text-muted">Zona gerakan tanah: <b className="font-semibold text-ink">{h.zona?.kelas || "belum diperiksa"}</b></span>
                                </li>
                              ))}
                            </ul>
                            {j.jenis === "titik_kumpul" ? <div className="mt-1 text-[11px] text-muted">Titik kumpul tercatat di OpenStreetMap, belum tentu ditetapkan BPBD. Ikuti arahan BPBD dan petugas setempat.</div> : null}
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="mt-2 text-[10px] leading-4 text-muted">{fas.label} {fas.lisensi} Kelas zona dikutip dari peta zona kerentanan gerakan tanah PVMBG di lokasi tiap fasilitas.</div>
                    <button type="button" onClick={unduhCsv} disabled={csvSibuk} className="btn-semua mt-3 print:hidden"><Download className="h-4 w-4" />{csvSibuk ? "Menyiapkan…" : "Unduh Daftar Fasilitas (CSV)"}</button>
                    <p className="mt-1 text-[10px] leading-4 text-muted print:hidden">Untuk BPBD: semua fasilitas dalam radius {fas.radius_km ?? radiusFasilitas} km. BPBD yang memutuskan dan menghubungi fasilitas lewat jalur resminya.</p>
                    {csvGalat ? <p className="mt-1 text-[11px] text-hutan print:hidden">{csvGalat}</p> : null}
                  </div>
                </div>

                <div className="mt-5 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Kontak BPBD</div>
                    {kontak.status === "ada" ? (
                      <div className="mt-2 text-sm">
                        <div className="font-semibold text-ink">{kontak.nama}</div>
                        <div className="mt-1 inline-flex items-center gap-1.5 text-muted"><Phone className="h-3.5 w-3.5" />{kontak.telepon}</div>
                        {kontak.sumber_url ? <a className="mt-1 flex items-center gap-1 text-[11px] font-semibold text-primary hover:underline" href={kontak.sumber_url} target="_blank" rel="noreferrer">Sumber resmi <ExternalLink className="h-3 w-3" /></a> : null}
                      </div>
                    ) : <div className="mt-2 text-sm text-muted">Kontak BPBD belum diisi untuk kabupaten ini. Hubungi jalur resmi setempat.</div>}
                  </div>
                  <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
                    <div className="text-[10px] font-bold tracking-normal text-muted">Jenis tindakan yang paling sering diminta PVMBG (dihitung Lensa)</div>
                    {kategori.length === 0 ? <div className="mt-2 text-sm text-muted">Belum tersedia.</div> : (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {kategori.slice(0, 6).map((k: any) => <span key={k.kategori} className="rounded-full bg-surface-dim px-2.5 py-1 text-[11px] text-ink">{k.kategori} · {k.jumlah}/{k.dari}</span>)}
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-5 rounded-xl border border-garis bg-krem p-4 text-sm text-hutan">
                  <div className="flex items-center gap-2 font-bold"><AlertTriangle className="h-4 w-4" />Peringatan penting</div>
                  <p className="mt-1 leading-6">Dokumen ini bukan kanal peringatan resmi PVMBG. Untuk keputusan evakuasi/darurat, selalu rujuk magma.esdm.go.id dan instruksi resmi BPBD/PVMBG.</p>
                  <div className="mt-2 text-[11px]">{kalimat.join(" ")}</div>
                </div>
                <div className="mt-3 text-[10px] text-muted">{d.privasi}</div>
              </div>
            </div>
          ) : null}
        </>
      ) : tab === "diikuti" ? (
        <IsiTempatSaya />
      ) : (
        <>
          <Card className="print:hidden">
            <CardBody className="space-y-3">
              <div className="grid gap-3 md:grid-cols-2">
                <label className="block">
                  <div className="mb-1 text-xs font-semibold text-muted">Gunung api</div>
                  <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => setCode(e.target.value)}>
                    <option value="">Pilih gunung api…</option>
                    {volcanoes.map((v) => <option key={v.code} value={v.code}>{v.name || v.nama}</option>)}
                    {volcanoes.length === 0 ? <option value={code}>{code}</option> : null}
                  </select>
                </label>
                <div className="flex items-end">
                  <button onClick={() => perubahan.refetch()} className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#EFF6FF]"><History className="h-4 w-4 text-primary" />Muat ulang</button>
                </div>
              </div>
              <div className="text-xs text-muted">Membandingkan teks rekomendasi yang berlaku sekarang dengan teks sebelum pergantian terakhir.</div>
            </CardBody>
          </Card>

          {perubahan.isLoading ? <Loading label="Menyusun lembar perubahan…" /> : perubahan.isError ? <ErrorBox error={perubahan.error} /> : (() => {
            const p: any = (perubahan.data as any)?.data;
            if (!p) return null;
            if (p.status !== "ada") return <Empty>{p.catatan || "Riwayat rekomendasi belum tersedia."}</Empty>;
            const baru = p.baru || {};
            const lama = p.lama;
            const diff = p.perubahan_teks || {};
            return (
              <div className="space-y-4">
                {perubahan.data?.meta ? <DataMeta meta={perubahan.data.meta as any} /> : null}
                <BagikanWhatsApp
                  pesan={[
                    `Rekomendasi PVMBG untuk ${p.nama_gunung || code} yang berlaku sekarang dipakai sejak ${baru.tanggal ? formatDate(baru.tanggal) : "-"}. Lihat teksnya dan kalimat yang berubah di Lensa MAGMA:`,
                    `${alamatApp}#/app/jejak?code=${encodeURIComponent(p.code || code)}`,
                    PENUTUP_PESAN,
                  ].join("\n\n")}
                />
                <div className="rounded-2xl border border-[#BFDBFE] bg-white p-6 shadow-[0_1px_2px_rgba(15,23,42,.04)] print:border-[#999] print:shadow-none">
                  <div className="flex flex-wrap items-start justify-between gap-4 border-b-2 border-[#0F172A] pb-4">
                    <div>
                      <div className="text-[11px] font-bold tracking-normal text-primary">Lensa MAGMA</div>
                      <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-ink">Lembar perubahan rekomendasi</h2>
                      <p className="mt-1 text-sm text-muted">{p.nama_gunung || code} · {p.jumlah_versi} teks rekomendasi berbeda tercatat{p.riwayat_dari ? ` sejak ${formatDate(p.riwayat_dari)}` : ""}</p>
                    </div>
                    <div className="rounded-xl border border-[#E2E8F0] bg-[#EFF6FF] px-4 py-3 text-right text-xs">
                      <div className="font-semibold text-ink">Sumber: MAGMA PVMBG</div>
                      <div className="mt-1 text-muted">Dicetak: {formatWib(p.tanggal_cetak)}</div>
                      <div className="mt-3"><QrKode url={`${alamatApp}#/app/jejak?code=${encodeURIComponent(p.code || code)}`} /></div>
                    </div>
                  </div>

                  <div className="mt-5 space-y-3">
                    <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone="green">Berlaku sekarang</Badge>
                        <span className="text-xs text-muted">sejak {baru.tanggal ? formatDate(baru.tanggal) : "-"}</span>
                      </div>
                      <div className="mt-3 whitespace-pre-wrap rounded-lg border border-line bg-white p-3 text-[13px] leading-6 text-[#0F172A]">{baru.teks_verbatim || "Rekomendasi tidak tersedia."}</div>
                    </div>

                    <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
                      <div className="text-[12px] font-bold tracking-normal text-muted">{lama ? `Yang berubah dibanding teks yang dipakai sejak ${lama.tanggal ? formatDate(lama.tanggal) : "-"} (dibaca otomatis oleh Lensa)` : "Yang berubah (dibaca otomatis oleh Lensa)"}</div>
                      {diff.changed ? (
                        <div className="mt-2 space-y-3">
                          {(p.ringkasan_ubah || []).length ? (
                            <ul className="space-y-1">{p.ringkasan_ubah.map((r: string) => <li key={r} className="text-[16px] font-bold text-ink">{r}</li>)}</ul>
                          ) : <p className="text-sm text-ink">Susunan kalimatnya berubah. Jarak, arah, dan sungai yang disebut tetap sama.</p>}
                        </div>
                      ) : <div className="mt-2 text-sm text-muted">Tidak ada perubahan teks dibanding versi sebelumnya.</div>}
                    </div>
                  </div>

                  <div className="mt-5 rounded-xl border border-garis bg-krem p-4 text-sm text-hutan">
                    <div className="flex items-center gap-2 font-bold"><AlertTriangle className="h-4 w-4" />Peringatan penting</div>
                    <div className="mt-1 leading-6">{(p.kalimat_wajib || []).join(" ")}</div>
                  </div>
                </div>
              </div>
            );
          })()}
        </>
      )}
    </div>
  );
}