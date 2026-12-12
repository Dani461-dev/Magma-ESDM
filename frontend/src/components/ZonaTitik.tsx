import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { CircleMarker, MapContainer, TileLayer, useMapEvents } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { Crosshair } from "lucide-react";
import { wmsUrl } from "../lib/api";
import { formatWib } from "../lib/format";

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
};

function ClickToPick({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({ click: (e) => onPick(Number(e.latlng.lat.toFixed(5)), Number(e.latlng.lng.toFixed(5))) });
  return null;
}

/** Hilangkan field teknis geometri; nilai lain dikutip apa adanya. */
const TECH = /^(shape_|objectid|fid$|gid$|srs_id$)/i;

/**
 * Cek titik terhadap layer zona resmi PVMBG (desain.md §5.8, Panduan §6.9).
 * Gambar layer (GetMap) tidak dimuat: MAGMA menolaknya, dan menarik tile per
 * geser peta melanggar larangan penarikan massal. Yang dipakai hanya
 * GetLegendGraphic (legenda resmi) dan GetFeatureInfo (atribut di titik).
 */
export function ZonaTitik({ center, zoom = 10, layers, fetcher, resultHint, extra, onPoint }: Props) {
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [point, setPoint] = useState<[number, number] | null>(null);
  const mut = useMutation({ mutationFn: ({ la, lo }: { la: number; lo: number }) => fetcher(la, lo) });

  const run = (la: number, lo: number) => {
    if (!Number.isFinite(la) || la < -11 || la > 6) { setNote("Lintang di Indonesia berkisar −11 sampai 6. Cek lagi angkanya."); return; }
    if (!Number.isFinite(lo) || lo < 94 || lo > 142) { setNote("Bujur di Indonesia berkisar 94 sampai 142. Cek lagi angkanya."); return; }
    setNote(null);
    setPoint([la, lo]);
    mut.mutate({ la, lo });
    onPoint?.(la, lo);
  };

  const data: any = mut.data?.data ?? null;
  const meta: any = mut.data?.meta ?? null;
  const zona: any[] = data?.zona_resmi ?? [];

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_420px]">
      <div className="space-y-3">
        <div className="relative overflow-hidden rounded-[32px] border border-garis">
          <MapContainer center={center} zoom={zoom} scrollWheelZoom={false} className="h-[420px] w-full">
            <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' />
            <ClickToPick onPick={(a, b) => { setLat(String(a)); setLon(String(b)); run(a, b); }} />
            {point ? <CircleMarker center={point} radius={9} pathOptions={{ color: "#0E3B2E", weight: 3, fillColor: "#FF7A1A", fillOpacity: 1 }} /> : null}
          </MapContainer>
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {layers.map((l) => (
            <figure key={l.id} className="rounded-[20px] border border-garis bg-kertas p-4">
              <figcaption className="text-[14px] font-semibold text-hutan">Legenda resmi: {l.label}</figcaption>
              <div className="mt-1 font-mono text-[12px] text-batu">{l.id}</div>
              <img
                className="mt-3 max-w-full"
                alt={`Legenda resmi ${l.label}`}
                src={wmsUrl({ service: "WMS", version: "1.1.1", request: "GetLegendGraphic", layer: l.id, format: "image/png" })}
                onError={(e) => { (e.currentTarget as HTMLImageElement).replaceWith(Object.assign(document.createElement("span"), { textContent: "Legenda tidak dapat dimuat dari MAGMA saat ini.", className: "text-[13px] text-batu" })); }}
              />
            </figure>
          ))}
        </div>
        <p className="text-[13px] leading-[20px] text-batu">
          Gambar layer zona tidak ditampilkan di peta: layanan MAGMA menolak permintaan gambarnya, dan Lensa tidak menarik tile secara massal. Atribut zona di titik yang dipilih tetap dikutip langsung dari layer resmi.
        </p>
      </div>

      {/* Kartu Cek titik (desain.md §5.8) */}
      <div className="h-fit rounded-[32px] border border-garis bg-kertas p-6 lg:shadow-melayang">
        <h3 className="text-[22px] font-bold leading-[30px] text-hutan">Cek titik</h3>
        <form className="mt-4 space-y-3" onSubmit={(e) => { e.preventDefault(); run(Number(lat), Number(lon)); }}>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-[14px] font-medium text-batu">Lintang
              <input type="text" inputMode="decimal" className="mt-1 w-full" value={lat} onChange={(e) => setLat(e.target.value)} placeholder={center[0].toFixed(2)} />
            </label>
            <label className="block text-[14px] font-medium text-batu">Bujur
              <input type="text" inputMode="decimal" className="mt-1 w-full" value={lon} onChange={(e) => setLon(e.target.value)} placeholder={center[1].toFixed(2)} />
            </label>
          </div>
          <div className="text-[13px] text-batu">atau klik langsung di peta</div>
          <button type="submit" className="pill-btn terang w-full" disabled={mut.isPending}><Crosshair className="h-4 w-4" />{mut.isPending ? "Memeriksa…" : "Cek titik ini"}</button>
          {note ? <div className="text-[14px] text-hutan">{note}</div> : null}
        </form>

        {mut.isError ? <div className="mt-4 rounded-[12px] border border-garis bg-krem p-3 text-[14px] text-hutan">Kami belum bisa memeriksa titik ini di MAGMA. Coba lagi dalam beberapa menit.</div> : null}

        {data ? (
          <div className="mt-5 space-y-3">
            {zona.map((z) => {
              const label = layers.find((l) => l.id === z.layer)?.label || z.layer;
              const attrs: any[] = z.attributes ?? [];
              return (
                <figure key={z.layer} className="kutipan-resmi !px-4 !py-4" data-verbatim="true">
                  <figcaption className="kutipan-atribut">Atribut peta resmi PVMBG · {label}</figcaption>
                  {z.error ? <div className="mt-2 text-[14px] text-batu">Layer ini tidak dapat diperiksa saat ini. Lihat MAGMA.</div>
                    : attrs.length === 0 ? <div className="mt-2 text-[14px] text-batu">Titik ini tidak berada di dalam poligon layer ini.</div>
                    : attrs.map((a, i) => (
                      <dl key={i} className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-[14px]">
                        {Object.entries(a).filter(([k, v]) => !TECH.test(k) && v !== null && v !== "").map(([k, v]) => (
                          <div key={k} className="contents">
                            <dt className="font-mono text-[12px] leading-[22px] text-batu">{k}</dt>
                            <dd className="font-resmi leading-[22px] text-hutan">{String(v)}</dd>
                          </div>
                        ))}
                      </dl>
                    ))}
                  {z.fetched_at ? <div className="mt-2 text-[12px] text-batu">Diambil {formatWib(new Date(Number(z.fetched_at) * 1000).toISOString())} WIB</div> : null}
                </figure>
              );
            })}
            {extra ? extra(data) : null}
            <p className="text-[14px] leading-[22px] text-hutan">{resultHint}</p>
            {meta ? <p className="text-[12px] text-batu">Sumber: {meta.sumber || meta.source}. {meta.disclaimer}</p> : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}
