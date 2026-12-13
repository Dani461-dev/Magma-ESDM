import { useEffect, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { CircleMarker, MapContainer, TileLayer, useMap, useMapEvents } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { Crosshair } from "lucide-react";
import { API_BASE, wmsUrl } from "../lib/api";
import { formatWib } from "../lib/format";
import { IkutiTempat } from "./IkutiTempat";
import { PilihWilayah, type TitikWilayah } from "./PilihWilayah";

export type ZonaLayer = { id: string; label: string };

type Props = {
  center: [number, number];
  zoom?: number;
  layers: ZonaLayer[];
  /** POST ke backend (koordinat tidak masuk URL). */
  fetcher: (lat: number, lon: number) => Promise<any>;
  resultHint: string;
  extra?: (data: any) => React.ReactNode;
  onPoint?: (lat: number, lon: number) => void;
  /** Titik dari luar (mis. hasil cari desa): peta pindah ke sana dan zonanya diperiksa. */
  titikLuar?: { lat: number; lon: number; nonce: number } | null;
};

function TerbangKe({ point, zoom }: { point: [number, number] | null; zoom: number }) {
  const map = useMap();
  useEffect(() => { if (point) map.setView(point, zoom === 0 ? Math.max(map.getZoom(), 13) : zoom); }, [point, zoom, map]);
  return null;
}

function ClickToPick({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({ click: (e) => onPick(Number(e.latlng.lat.toFixed(5)), Number(e.latlng.lng.toFixed(5))) });
  return null;
}

/** Hilangkan field teknis geometri; nilai lain dikutip apa adanya. */
const TECH = /^(shape_|objectid|fid$|gid$|srs_id$)/i;

/** Nama yang mudah dibaca untuk atribut yang maknanya jelas; nilainya tetap dikutip apa adanya. */
const NAMA_ATRIBUT: Record<string, string> = {
  unsur: "Kelas zona", keterangan: "Keterangan", tahun: "Tahun peta", wilayah: "Wilayah",
  zona_perki: "Kelas zona (peta dasar)", namobj: "Nama", rekom: "Rekomendasi pada peta",
  thnrek: "Tahun rekomendasi", remark: "Keterangan", thterbit: "Tahun terbit",
};

/**
 * Cek titik terhadap layer zona resmi PVMBG (desain.md §5.8, Panduan §6.9).
 * Gambar layer (GetMap) tidak dimuat: MAGMA menolaknya, dan menarik tile per
 * geser peta melanggar larangan penarikan massal. Yang dipakai hanya
 * GetLegendGraphic (legenda resmi) dan GetFeatureInfo (atribut di titik).
 */
export function ZonaTitik({ center, zoom = 10, layers, fetcher, resultHint, extra, onPoint, titikLuar }: Props) {
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [point, setPoint] = useState<[number, number] | null>(null);
  const [zoomTitik, setZoomTitik] = useState(0);
  const [catatanWilayah, setCatatanWilayah] = useState<string | null>(null);
  const [ikut, setIkut] = useState<{ lat: number; lon: number; nama?: string; kabupaten?: string } | null>(null);
  const mut = useMutation({ mutationFn: ({ la, lo }: { la: number; lo: number }) => fetcher(la, lo) });

  const run = (la: number, lo: number) => {
    if (!Number.isFinite(la) || la < -11 || la > 6) { setNote("Lintang di Indonesia berkisar −11 sampai 6. Cek lagi angkanya."); return; }
    if (!Number.isFinite(lo) || lo < 94 || lo > 142) { setNote("Bujur di Indonesia berkisar 94 sampai 142. Cek lagi angkanya."); return; }
    setNote(null);
    setPoint([la, lo]);
    mut.mutate({ la, lo });
    onPoint?.(la, lo);
  };

  const dariWilayah = (t: TitikWilayah) => {
    setLat(String(t.lat)); setLon(String(t.lon));
    setZoomTitik(t.tingkat === "desa" ? 14 : t.tingkat === "kecamatan" ? 12 : 10);
    run(t.lat, t.lon);
    setIkut(t.tingkat === "desa" ? { lat: t.lat, lon: t.lon, nama: t.desa, kabupaten: t.kabupaten } : null);
    setCatatanWilayah(`${[t.desa, t.kecamatan && t.kecamatan !== t.desa ? t.kecamatan : "", t.kabupaten].filter(Boolean).join(", ")}. ${t.catatan}`);
  };

  useEffect(() => {
    if (!titikLuar) return;
    setLat(String(titikLuar.lat)); setLon(String(titikLuar.lon));
    setNote(null);
    setPoint([titikLuar.lat, titikLuar.lon]);
    mut.mutate({ la: titikLuar.lat, lo: titikLuar.lon });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [titikLuar?.nonce]);

  const data: any = mut.data?.data ?? null;
  const meta: any = mut.data?.meta ?? null;
  const zona: any[] = data?.zona_resmi ?? [];

  // Kartu keterangan zona resmi satu lapisan. Di layar lebar tampil di bawah legendanya, di layar kecil di samping formulir.
  const kartuZona = (z: any, penuh = false) => {
    const label = layers.find((l) => l.id === z.layer)?.label || z.layer;
    const attrs: any[] = z.attributes ?? [];
    return (
      <figure key={z.layer} className={`kutipan-resmi !px-4 !py-4 ${penuh ? "h-full" : ""}`} data-verbatim="true">
          <figcaption className="kutipan-atribut">Keterangan peta resmi PVMBG · {label}</figcaption>
          {z.error ? <div className="mt-2 text-[14px] text-batu">Layer ini tidak dapat diperiksa saat ini. Lihat MAGMA.</div>
            : attrs.length === 0 ? <div className="mt-2 text-[14px] text-batu">Titik ini tidak berada di dalam zona pada peta ini.</div>
            : attrs.map((a, i) => (
              <div key={i}>
                <dl className="mt-2 grid grid-cols-[6.5rem_minmax(0,1fr)] gap-x-3 gap-y-1.5 text-[14px]">
                  {Object.entries(a).filter(([k, v]) => NAMA_ATRIBUT[k.toLowerCase()] && v !== null && v !== "").map(([k, v]) => (
                    <div key={k} className="contents">
                      <dt className="text-[13px] leading-[22px] text-batu">{NAMA_ATRIBUT[k.toLowerCase()]}</dt>
                      <dd className="font-resmi leading-[22px] text-hutan">{String(v)}</dd>
                    </div>
                  ))}
                </dl>
                {Object.entries(a).some(([k, v]) => !NAMA_ATRIBUT[k.toLowerCase()] && !TECH.test(k) && v !== null && v !== "") ? (
                  <details className="mt-2 text-[13px]">
                    <summary className="cursor-pointer text-batu">Kode lain di peta (untuk petugas)</summary>
                    <dl className="mt-1 grid grid-cols-[6.5rem_minmax(0,1fr)] gap-x-3 gap-y-0.5">
                      {Object.entries(a).filter(([k, v]) => !NAMA_ATRIBUT[k.toLowerCase()] && !TECH.test(k) && v !== null && v !== "").map(([k, v]) => (
                        <div key={k} className="contents">
                          <dt className="font-mono text-[12px] text-batu">{k}</dt>
                          <dd className="font-resmi text-hutan">{String(v)}</dd>
                        </div>
                      ))}
                    </dl>
                  </details>
                ) : null}
              </div>
            ))}
          {z.fetched_at ? <div className="mt-2 text-[12px] text-batu">Diambil {formatWib(new Date(Number(z.fetched_at) * 1000).toISOString())} WIB</div> : null}
        </figure>
    );
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_420px]">
      <div className="space-y-3">
        <div className="relative overflow-hidden rounded-[24px] border-[6px] border-white shadow-[var(--shadow-lembut)]">
          <MapContainer center={center} zoom={zoom} scrollWheelZoom={false} className="h-[420px] w-full">
            <TileLayer url={`${API_BASE}/api/peta/tile/{z}/{x}/{y}.png`} attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' />
            <ClickToPick onPick={(a, b) => { setLat(String(a)); setLon(String(b)); setZoomTitik(0); setCatatanWilayah(null); setIkut({ lat: a, lon: b }); run(a, b); }} />
            <TerbangKe point={point} zoom={zoomTitik} />
            {point ? <CircleMarker center={point} radius={9} pathOptions={{ color: "#0F172A", weight: 3, fillColor: "#FF7A1A", fillOpacity: 1 }} /> : null}
          </MapContainer>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {layers.map((l) => (
          <figure key={l.id} className="kartu h-full p-4">
            <figcaption className="text-[14px] font-semibold text-tinta">Legenda resmi: {l.label}</figcaption>
            <img
              className="mt-3 max-w-full"
              alt={`Legenda resmi ${l.label}`}
              src={wmsUrl({ service: "WMS", version: "1.1.1", request: "GetLegendGraphic", layer: l.id, format: "image/png" })}
              onError={(e) => { (e.currentTarget as HTMLImageElement).replaceWith(Object.assign(document.createElement("span"), { textContent: "Legenda tidak dapat dimuat dari MAGMA saat ini.", className: "text-[13px] text-batu" })); }}
            />
          </figure>
          ))}
        </div>
        {/* Keterangan zona di titik terpilih: satu baris grid sendiri, kiri-kanan sejajar dan setinggi sama. */}
        {zona.length > 0 ? (
          <div className="hidden gap-3 sm:grid-cols-2 lg:grid">
            {layers.map((l) => {
              const z = zona.find((x) => x.layer === l.id);
              return z ? <div key={l.id} className="min-w-0">{kartuZona(z, true)}</div> : <div key={l.id} />;
            })}
          </div>
        ) : null}
        <p className="text-[13px] leading-[20px] text-batu">
          Warna zona tidak bisa digambar di peta ini karena layanan peta MAGMA tidak mengizinkannya. Keterangan zona di titik yang Anda pilih tetap diambil langsung dari peta resmi PVMBG.
        </p>
      </div>

      {/* Kartu Cek titik (desain.md §5.8) */}
      <div className="kaca h-fit rounded-[24px] p-6">
        <span className="eyebrow">Pilih wilayah</span><h3 className="judul-panel mt-1 !text-[22px] !leading-[28px]">Periksa Desa Anda.</h3>
        <div className="mt-4">
          <PilihWilayah onTitik={dariWilayah} tombol="Cek desa ini" />
        </div>
        <p className="mt-3 text-[13px] text-batu">Atau klik langsung di peta untuk memilih titik rumah Anda.</p>
        {catatanWilayah ? <div className="mt-3 rounded-[12px] bg-embun p-3 text-[13px] leading-5 text-tinta-2">{catatanWilayah}</div> : null}
        {ikut ? <div className="mt-3"><IkutiTempat sorot lat={ikut.lat} lon={ikut.lon} nama={ikut.nama} kabupaten={ikut.kabupaten} /></div> : null}
        <details className="mt-3 text-[13px]">
          <summary className="cursor-pointer py-2.5 text-batu">Punya koordinat? Masukkan manual</summary>
          <form className="mt-3 space-y-3" onSubmit={(e) => { e.preventDefault(); setZoomTitik(0); setCatatanWilayah(null); run(Number(lat), Number(lon)); }}>
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-[14px] font-medium text-batu">Lintang
                <input type="text" inputMode="decimal" className="mt-1 w-full" value={lat} onChange={(e) => setLat(e.target.value)} placeholder={center[0].toFixed(2)} />
              </label>
              <label className="block text-[14px] font-medium text-batu">Bujur
                <input type="text" inputMode="decimal" className="mt-1 w-full" value={lon} onChange={(e) => setLon(e.target.value)} placeholder={center[1].toFixed(2)} />
              </label>
            </div>
            <button type="submit" className="btn-kedua w-full" disabled={mut.isPending}><Crosshair className="h-4 w-4" />{mut.isPending ? "Memeriksa…" : "Cek koordinat ini"}</button>
          </form>
        </details>
        {note ? <div className="mt-3 text-[14px] text-hutan">{note}</div> : null}

        {mut.isError ? <div className="mt-4 rounded-[12px] border border-garis bg-krem p-3 text-[14px] text-hutan">Kami belum bisa memeriksa titik ini di MAGMA. Coba lagi dalam beberapa menit.</div> : null}

        {data ? (
          <div className="mt-5 space-y-3">
            <div className="space-y-3 lg:hidden">{zona.map((z) => kartuZona(z))}</div>
            {extra ? extra(data) : null}
            <p className="text-[14px] leading-[22px] text-hutan">{resultHint}</p>
            {meta ? <p className="text-[12px] text-batu">Sumber: {meta.sumber || meta.source}. {meta.disclaimer}</p> : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}
