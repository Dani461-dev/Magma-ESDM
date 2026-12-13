import { useEffect, useState } from "react";
import { Circle, CircleMarker, MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from "react-leaflet";
import L, { type LatLngExpression } from "leaflet";
import "leaflet/dist/leaflet.css";
import type { GroundItem, QuakeItem, Volcano } from "../types";
import { levelColor, levelName } from "../lib/format";
import { FACILITY_META, type FacilityCategory, type FacilityPoint } from "../lib/facilities";

const BASEMAPS = [
  {
    name: "OSM",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  },
  {
    name: "CARTO Light",
    url: "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/">CARTO</a>',
  },
];

export type MapPoint = { lat: number; lng: number };

function ClickHandler({ onPick }: { onPick: (point: MapPoint) => void }) {
  useMapEvents({ click(event) { onPick({ lat: event.latlng.lat, lng: event.latlng.lng }); } });
  return null;
}

export type TargetTerbang = { lat: number; lng: number; zoom?: number; nonce: number };

/** Menerbangkan peta ke target setiap kali nonce berubah (mis. setelah tombol Cek Lokasi). */
function TerbangKe({ target }: { target: TargetTerbang | null }) {
  const map = useMap();
  const nonce = target?.nonce;
  useEffect(() => {
    if (target) map.flyTo([target.lat, target.lng], target.zoom ?? 11, { duration: 1.2 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nonce, map]);
  return null;
}

function pinIcon(color: string, glyph: string, size = 34) {
  const w = size;
  const h = Math.round(size * 1.35);
  return L.divIcon({
    className: "",
    iconSize: [w, h],
    iconAnchor: [w / 2, h - 2],
    popupAnchor: [0, -h + 10],
    html: `<div style="position:relative;width:${w}px;height:${h}px;filter:drop-shadow(0 6px 10px rgba(16,38,62,.24))">
      <svg viewBox="0 0 40 52" width="${w}" height="${h}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <path d="M20 49C20 49 5 34.8 5 22.2C5 12.8 11.9 5.5 20 5.5C28.1 5.5 35 12.8 35 22.2C35 34.8 20 49 20 49Z" fill="${color}" stroke="#FFFFFF" stroke-width="2.2"/>
        <circle cx="20" cy="21" r="11.5" fill="rgba(255,255,255,.18)" stroke="rgba(255,255,255,.28)" stroke-width="1"/>
        ${glyph}
      </svg>
    </div>`,
  });
}

function volcanoIcon(level?: number | null) {
  const color = levelColor(level);
  const awas = level === 4;
  const w = awas ? 42 : 36;
  const h = awas ? 52 : 46;
  const pulse = awas
    ? `<span style="position:absolute;left:50%;top:18px;width:${w + 10}px;height:${w + 10}px;transform:translate(-50%,-50%);border-radius:999px;background:${color};opacity:.22;animation:pulse-ring 1.8s ease-out infinite"></span>`
    : "";
  return L.divIcon({
    className: "",
    iconSize: [w, h],
    iconAnchor: [w / 2, h - 2],
    popupAnchor: [0, -h + 10],
    html: `<div style="position:relative;width:${w}px;height:${h}px;filter:drop-shadow(0 8px 14px rgba(16,38,62,.28))">
      ${pulse}
      <svg viewBox="0 0 40 52" width="${w}" height="${h}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <path d="M20 49C20 49 5 34.8 5 22.2C5 12.8 11.9 5.5 20 5.5C28.1 5.5 35 12.8 35 22.2C35 34.8 20 49 20 49Z" fill="${color}" stroke="#FFFFFF" stroke-width="2.2"/>
        <circle cx="20" cy="21" r="11.5" fill="rgba(255,255,255,.18)" stroke="rgba(255,255,255,.28)" stroke-width="1"/>
        <path d="M20 11.8 11.4 28.2h17.2L20 11.8Z" fill="#FFFFFF" fill-opacity=".96"/>
        <path d="M16.4 19.9 20 15.8l3.6 4.1-1.9-.35L20 21.8l-1.7-2.25-1.9.35Z" fill="${color}"/>
        <path d="M14.2 28.2h11.6" stroke="rgba(255,255,255,.7)" stroke-width="1.2" stroke-linecap="round"/>
        ${awas ? '<circle cx="28.5" cy="12.5" r="3.2" fill="#FFFFFF"/><circle cx="28.5" cy="12.5" r="2" fill="#D7261E"/>' : ""}
      </svg>
    </div>`,
  });
}

function groundIcon() {
  // amber pin with landslide/crack glyph
  const glyph = `
    <path d="M11 29h18" stroke="rgba(255,255,255,.75)" stroke-width="1.4" stroke-linecap="round"/>
    <path d="M13 26l4-8 3 4 2-2 5 6" fill="none" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M23 13l2 3-1.5 2 2 4" fill="none" stroke="#FFF7D6" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M16 18l-2 4" fill="none" stroke="#FFF7D6" stroke-width="1.4" stroke-linecap="round"/>`;
  return pinIcon("#D97706", glyph, 34);
}

function quakeIcon() {
  // red pin with seismic wave glyph
  const glyph = `
    <path d="M10 22h3l2-7 3 14 3-16 2 9h4" fill="none" stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="20" cy="21" r="10.5" fill="none" stroke="rgba(255,255,255,.18)" stroke-width="1"/>`;
  return pinIcon("#DC2626", glyph, 34);
}

function postIcon() {
  // slate pin with monitoring/radio tower glyph
  const glyph = `
    <path d="M20 12v18M15 30h10M16 30l4-11 4 11M12 22c2-5 5-7 8-7s6 2 8 7" fill="none" stroke="#FFFFFF" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="20" cy="14" r="2.2" fill="#FFFFFF"/>`;
  return pinIcon("#334155", glyph, 34);
}

function facilityIcon(kategori: FacilityCategory) {
  const color = FACILITY_META[kategori].color;
  const glyph = {
    rumah_sakit: `<rect x="13.5" y="14.5" width="13" height="13" rx="2.5" fill="#FFFFFF"/><path d="M20 17.2v7.6M16.2 21h7.6" stroke="#DC2626" stroke-width="2.2" stroke-linecap="round"/>`,
    puskesmas_klinik: `<circle cx="20" cy="21" r="7.6" fill="#FFFFFF"/><path d="M20 17.2v7.6M16.2 21h7.6" stroke="#DB2777" stroke-width="2" stroke-linecap="round"/>`,
    pos: `<path d="M13.5 22.4 20 17l6.5 5.4V29h-13z" fill="none" stroke="#FFFFFF" stroke-width="1.7" stroke-linejoin="round"/><path d="M20 26.4c-1.3-1.2-2.6-2.1-2.6-3.5a1.6 1.6 0 0 1 2.6-.9 1.6 1.6 0 0 1 2.6.9c0 1.4-1.3 2.3-2.6 3.5z" fill="#FFFFFF"/>`,
    kantor_desa: `<path d="M14 29V15h12v14M17 18h2M21 18h2M17 22h2M21 22h2M17 26h2M21 26h2" fill="none" stroke="#FFFFFF" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/><path d="M12 15h16" stroke="#FFFFFF" stroke-width="1.7" stroke-linecap="round"/>`,
    titik_kumpul: `<path d="M16 29V14M16 14h9l-1.7 3.2L25 20h-9" fill="none" stroke="#FFFFFF" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M13 29h8" stroke="rgba(255,255,255,.7)" stroke-width="1.5" stroke-linecap="round"/>`,
  }[kategori];
  return pinIcon(color, glyph, 32);
}

function MarkerFacility({ facility }: { facility: FacilityPoint }) {
  const meta = FACILITY_META[facility.kategori];
  const osmUrl = facility.osmId
    ? `https://www.openstreetmap.org/${facility.osmId}`
    : `https://www.openstreetmap.org/?mlat=${facility.lat}&mlon=${facility.lon}#map=17/${facility.lat}/${facility.lon}`;
  return (
    <Marker position={[facility.lat, facility.lon]} icon={facilityIcon(facility.kategori)}>
      <Popup>
        <div className="min-w-[200px]">
          <div className="text-[10px] font-bold tracking-normal text-[#66727F]">{meta.label.toUpperCase()}</div>
          <div className="mt-1 text-sm font-semibold text-[#10263E]">{facility.nama}</div>
          {facility.alamat ? <div className="mt-1 text-[11px] text-[#5B6878]">{facility.alamat}</div> : null}
          <div className="mt-1 text-[11px] text-[#5B6878]">{facility.kategori === "titik_kumpul" ? "Titik kumpul tercatat di OpenStreetMap, belum tentu ditetapkan BPBD. Ikuti arahan BPBD dan petugas setempat." : "Data OpenStreetMap, mungkin tidak lengkap."}</div>
          <a className="mt-3 inline-flex w-full items-center justify-center rounded-lg px-3 py-2 text-xs font-semibold text-white" style={{ background: meta.color }} href={osmUrl} target="_blank" rel="noreferrer">Lihat di OpenStreetMap</a>
        </div>
      </Popup>
    </Marker>
  );
}

function MarkerMonitoringPost({ volcano: v }: { volcano: Volcano }) {
  return (
    <Marker position={[v.lat!, v.lon!]} icon={postIcon()}>
      <Popup>
        <div className="min-w-[210px]">
          <div className="text-[10px] font-bold tracking-normal text-[#66727F]">POS PANTAU</div>
          <div className="mt-1 text-sm font-bold text-[#10263E]">Pos Pantau {v.name}</div>
          <div className="mt-1 text-[11px] text-[#5B6878]">{v.province || "Wilayah tidak tersedia"}{v.kabupaten ? ` · ${v.kabupaten}` : ""}</div>
          <div className="mt-1 text-[11px] text-[#5B6878]">Status: {v.statusText || levelName(v.level)} · {v.statusDate || "Tanggal tidak tersedia"}</div>
          <div className="mt-1 font-mono text-[10px] text-[#66727F]">{v.lat?.toFixed(4)}, {v.lon?.toFixed(4)}</div>
          <a className="mt-3 inline-flex w-full items-center justify-center rounded-lg bg-[#334155] px-3 py-2 text-xs font-semibold text-white hover:bg-[#1E293B]" href={`#/app/gunung/${v.code}`}>Buka detail gunung</a>
        </div>
      </Popup>
    </Marker>
  );
}

function MarkerVolcano({ volcano: v, photo }: { volcano: Volcano; photo?: string | null }) {
  if (typeof v.lat !== "number" || typeof v.lon !== "number") return null;
  const color = levelColor(v.level);
  return (
    <Marker position={[v.lat, v.lon]} icon={volcanoIcon(v.level)}>
      <Popup>
        <div className="min-w-[220px] overflow-hidden">
          {photo ? <img src={photo} alt={`Gunung ${v.name}`} className="mb-2 h-24 w-full rounded-lg object-cover bg-[#ECF0F5]" loading="lazy" onError={(e)=>{ (e.currentTarget as HTMLImageElement).style.display='none'; }} /> : null}
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="text-[10px] font-bold tracking-normal text-[#66727F]">{v.code}</div>
              <div className="mt-0.5 text-base font-bold text-[#10263E]">{v.name}</div>
            </div>
            <span className="mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full" style={{ background: `${color}18`, color }}>
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true"><path d="M12 3 3 20h18L12 3Zm-2.2 9.1L12 9.3l2.2 2.8-1.2-.2L12 13.2l-1-1.3-1.2.2Z"/></svg>
            </span>
          </div>
          <div className="mt-2 inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold" style={{ background: `${color}14`, color, border: `1px solid ${color}30` }}>
            <span style={{ width: 6, height: 6, borderRadius: 99, background: color, display: "inline-block" }} />
            {v.statusText || levelName(v.level)}
          </div>
          <div className="mt-2 text-[11px] text-[#5B6878]">Pembaruan: {v.statusDate || "Belum ada"}</div>
          <a className="mt-3 inline-flex w-full items-center justify-center rounded-lg bg-[#10263E] px-3 py-2 text-xs font-semibold text-white hover:bg-[#1B3F66]" href={`#/app/gunung/${v.code}`}>Buka detail gunung</a>
        </div>
      </Popup>
    </Marker>
  );
}

export type FacilityVisibility = Partial<Record<FacilityCategory, boolean>>;

export function RiskMap({
  volcanoes, ground, quakes, point, onPick, showVolcanoes, showGround, showQuakes,
  center = [-2.2, 118], zoom = 5, photoByCode,
  monitoringPosts = [], showMonitoring = false, facilities = [], facilityVisibility = {},
  akurasi, labelTitik = "Titik diperiksa", terbangKe = null, zoomSnap = 1,
}: {
  volcanoes: Volcano[]; ground: GroundItem[]; quakes: QuakeItem[]; point: MapPoint | null;
  onPick: (point: MapPoint) => void; showVolcanoes: boolean; showGround: boolean; showQuakes: boolean;
  center?: LatLngExpression; zoom?: number; photoByCode?: Record<string, string | null | undefined>;
  monitoringPosts?: Volcano[]; showMonitoring?: boolean;
  facilities?: FacilityPoint[]; facilityVisibility?: FacilityVisibility;
  /** Radius akurasi GPS (meter). Kosong untuk titik hasil klik. */
  akurasi?: number; labelTitik?: string; terbangKe?: TargetTerbang | null; zoomSnap?: number;
}) {
  // StrictMode-safe: force fresh MapContainer per mount
  const [mapKey, setMapKey] = useState(0);
  const [basemap, setBasemap] = useState(0);
  const [tileError, setTileError] = useState<string | null>(null);
  useEffect(() => { setMapKey((k) => (k === 0 ? 1 : k)); }, []);

  const active = BASEMAPS[basemap] || BASEMAPS[0];
  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-[#ECF0F5] shadow-[0_1px_2px_rgba(16,38,62,.04)]">
      {tileError ? (
        <div className="flex items-center justify-between gap-3 border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">
          <span>Basemap gagal dimuat ({tileError}). Marker/data MAGMA tetap ditampilkan.</span>
          <button className="shrink-0 rounded-lg border border-amber-300 bg-white px-2.5 py-1 font-semibold hover:bg-amber-100" onClick={() => { setTileError(null); setBasemap((i) => (i + 1) % BASEMAPS.length); setMapKey((k) => k + 1); }}>
            Ganti basemap
          </button>
        </div>
      ) : null}
      <MapContainer key={mapKey} center={center} zoom={zoom} zoomSnap={zoomSnap} className="h-[620px] w-full" scrollWheelZoom>
        <TileLayer
          attribution={active.attribution}
          url={active.url}
          maxZoom={19}
          crossOrigin="anonymous"
          eventHandlers={{
            tileerror: (e: any) => {
              const src = String(e?.tile?.src || e?.coords || active.url);
              let host = active.name;
              try { host = new URL(src).host; } catch { /* keep name */ }
              setTileError(host);
              // auto-fallback sekali ke basemap berikutnya (publik, tanpa API key)
              setBasemap((i) => {
                if (i < BASEMAPS.length - 1) {
                  setTimeout(() => { setTileError(null); setMapKey((k) => k + 1); }, 0);
                  return i + 1;
                }
                return i;
              });
            },
          }}
        />
        <ClickHandler onPick={onPick} />
        <TerbangKe target={terbangKe} />

        {showVolcanoes ? volcanoes.map((v) =>
          typeof v.lat === "number" && typeof v.lon === "number" ? <MarkerVolcano key={`mv-${v.code}`} volcano={v} photo={photoByCode?.[v.code]} /> : null
        ) : null}

        {showMonitoring ? monitoringPosts.map((v) =>
          typeof v.lat === "number" && typeof v.lon === "number" ? <MarkerMonitoringPost key={`mp-${v.code}`} volcano={v} /> : null
        ) : null}

        {facilities.map((f) =>
          facilityVisibility[f.kategori] ? <MarkerFacility key={`f-${f.kategori}-${f.id}`} facility={f} /> : null
        )}

        {showGround ? ground.map((item) =>
          typeof item.latitude === "number" && typeof item.longitude === "number" ? (
            <Marker key={`g-${item.id}`} position={[item.latitude, item.longitude]} icon={groundIcon()}>
              <Popup>
                <div className="min-w-[200px]">
                  <div className="text-[10px] font-bold tracking-normal text-[#66727F]">GERAKAN TANAH</div>
                  <div className="mt-1 text-sm font-semibold text-[#10263E]">{item.judul}</div>
                  <div className="mt-1 text-[11px] text-[#5B6878]">{[item.kecamatan, item.kabupaten_kota, item.provinsi].filter(Boolean).join(", ") || "Lokasi tidak tersedia"}</div>
                  <a className="mt-3 inline-flex w-full items-center justify-center rounded-lg bg-[#D97706] px-3 py-2 text-xs font-semibold text-white hover:bg-[#B45309]" href={`#/app/gerakan-tanah/${item.id}`}>Buka kajian</a>
                </div>
              </Popup>
            </Marker>
          ) : null) : null}

        {showQuakes ? quakes.map((item) =>
          typeof item.latitude === "number" && typeof item.longitude === "number" ? (
            <Marker key={`q-${item.id}`} position={[item.latitude, item.longitude]} icon={quakeIcon()}>
              <Popup>
                <div className="min-w-[200px]">
                  <div className="text-[10px] font-bold tracking-normal text-[#66727F]">GEMPA BUMI</div>
                  <div className="mt-1 text-sm font-semibold text-[#10263E]">M {item.magnitude ?? "Tidak diketahui"}</div>
                  <div className="mt-1 text-[11px] text-[#5B6878]">{item.lokasi || item.judul || "Lokasi tidak tersedia"}</div>
                  {item.kedalaman != null ? <div className="mt-1 text-[11px] text-[#5B6878]">Kedalaman: {item.kedalaman} km</div> : null}
                  <a className="mt-3 inline-flex w-full items-center justify-center rounded-lg bg-[#10263E] px-3 py-2 text-xs font-semibold text-white hover:bg-[#1B3F66]" href={`#/app/gempa-tsunami/${item.id}`}>Buka kajian</a>
                </div>
              </Popup>
            </Marker>
          ) : null) : null}

        {point ? (
          <>
            <Circle center={[point.lat, point.lng]} radius={akurasi ? Math.max(akurasi, 30) : 1200} pathOptions={{ color: "#2563EB", weight: 1.5, fillColor: "#2563EB", fillOpacity: 0.08, dashArray: "4 6" }} />
            <CircleMarker center={[point.lat, point.lng]} radius={9} pathOptions={{ color: "#fff", weight: 3, fillColor: "#2563EB", fillOpacity: 1 }}>
              <Popup><div className="text-sm"><div className="font-semibold">{labelTitik}</div><div className="font-mono text-xs text-[#5B6878]">{point.lat.toFixed(5)}, {point.lng.toFixed(5)}</div></div></Popup>
            </CircleMarker>
          </>
        ) : null}
      </MapContainer>
    </div>
  );
}
