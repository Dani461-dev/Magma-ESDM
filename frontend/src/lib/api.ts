import type {
  AreaItem, CapDetail, CapEntry, Envelope, GroundDetail, GroundItem, Highlights,
  JejakPayload, Meta, MyLocation, Paginated, QuakeDetail, QuakeItem, Rektek,
  Statistics, StatusPayload, VarDetail, VarItem,
} from "../types";

const configured = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
export const API_BASE = (configured || "http://localhost:8787").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { headers: { Accept: "application/json", "Content-Type": "application/json" }, ...init });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const message = (body && (body.message || body.error || body.detail)) || `Permintaan gagal (HTTP ${response.status})`;
    throw new Error(String(message));
  }
  return body as T;
}
const get = <T,>(path: string) => request<T>(path);
const post = <T,>(path: string, data: unknown) => request<T>(path, { method: "POST", body: JSON.stringify(data) });
function qs(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

/**
 * Satu sumber kebenaran status (Panduan §6.1–6.3): selalu lewat /api/status yang
 * Status lebih tua dari 15 menit / API tidak terjangkau (mode "cache") tetap tampil sebagai
 * data lama dengan peringatan jam terakhir diperbarui. Bila tidak ada data sama sekali
 * (mode "error"), level dan teks status dikosongkan.
 */
async function volcanoStatusFailClosed(): Promise<Envelope<StatusPayload & { mode?: string; terverifikasi?: boolean; pesan?: string | null; snapshotLabel?: string | null; ambilTerakhir?: string | null }>> {
  const res = await get<Envelope<any>>("/api/status");
  const d: any = res.data ?? {};
  const mode: string = d.mode || "";
  const shown = d.terverifikasi === true || mode === "beku" || mode === "cache";
  const volcanoes = (d.gunung ?? []).map((g: any) => {
    const closed = !shown || g.status_ditutup;
    return {
      code: g.code ?? g.kode,
      smithsonianId: g.smithsonian_id,
      name: g.name ?? g.nama,
      province: g.provinsi,
      kabupaten: g.kabupaten,
      elevation: g.elevasi,
      lat: g.lat,
      lon: g.lon,
      level: closed ? null : g.level,
      levelNumeric: closed ? null : g.level_numerik,
      statusText: closed ? null : (g.statusText ?? g.status_teks),
      statusDate: g.statusDate ?? g.status_tanggal,
      hasVona: g.has_vona,
      url: g.url,
      statusClosed: closed,
      statusStale: !closed && mode === "cache",
    };
  });
  return {
    ...res,
    data: {
      summary: shown ? (d.ringkasan ?? []) : [],
      volcanoes,
      mode,
      terverifikasi: d.terverifikasi,
      pesan: d.pesan,
      snapshotLabel: d.snapshot_label,
      ambilTerakhir: d.ambil_terakhir,
    },
  };
}

export const api = {
  health: () => get<any>("/api/health"),
  meta: () => get<Meta>("/api/meta"),
  // v3.3 Lensa
  status: () => get<Envelope<StatusPayload>>("/api/status"),
  statusByCode: (code: string) => get<Envelope<any>>(`/api/status/${code}`),
  rekomendasi: (code: string) => get<Envelope<any>>(`/api/rekomendasi/${code}`),
  arsipVersi: () => get<Envelope<{ kode: string; mulai: string; sampai: string; jumlah_versi: number }[]>>("/api/rekomendasi/arsip"),
  cekSop: (code: string, tanggal: string) => get<Envelope<any>>(`/api/rekomendasi/${code}/sejak${qs({ tanggal })}`),
  cekTitik: (lat: number, lon: number) => post<Envelope<any>>("/api/cek-titik", { lat, lon }),
  zonaResmi: (lat: number, lon: number) => post<Envelope<any>>("/api/zona-resmi", { lat, lon }),
  lembarDesa: (payload: { lat: number; lon: number; nama?: string; kabupaten?: string; radius_kajian_km?: number; radius_fasilitas_km?: number }) =>
    post<Envelope<any>>("/api/lembar-desa/titik", payload),
  lembarPerubahan: (code: string, start?: string, end?: string, maxPages = 3) =>
    get<Envelope<any>>(`/api/lembar-perubahan/${code}${qs({ start_date: start, end_date: end, max_pages: maxPages })}`),
  fasilitasPeta: (params: { jenis?: string; min_lat?: number; max_lat?: number; min_lon?: number; max_lon?: number; limit?: number } = {}) =>
    get<Envelope<any>>(`/api/fasilitas/peta${qs(params)}`),
  /** Daftar Fasilitas untuk BPBD (CSV). POST supaya koordinat tidak masuk URL. */
  fasilitasCsv: async (lat: number, lon: number, radiusKm: number): Promise<Blob> => {
    const res = await fetch(`${API_BASE}/api/fasilitas/daftar.csv`, {
      method: "POST",
      headers: { Accept: "text/csv", "Content-Type": "application/json" },
      body: JSON.stringify({ lat, lon, radius_km: radiusKm }),
    });
    if (!res.ok) throw new Error(`Daftar fasilitas gagal diunduh (HTTP ${res.status})`);
    return res.blob();
  },
  fotoPengamatanInfo: (code: string) => get<Envelope<any>>(`/api/foto-pengamatan/${encodeURIComponent(code)}/info`),
  kajianSekitar: (lat: number | null, lon: number | null, radiusKm = 10, kabupaten?: string) => post<Envelope<any>>("/api/kajian-sekitar", { lat, lon, radius_km: radiusKm, kabupaten: kabupaten || null }),
  kajianKabupaten: () => get<Envelope<any>>("/api/kajian/kabupaten"),
  kasusMirip: (id: string) => get<Envelope<any>>(`/api/kasus-mirip/${id}`),
  desa: (q: string) => get<Envelope<any[]>>(`/api/desa${qs({ q })}`),
  kesesuaian: () => get<Envelope<any>>("/api/kesesuaian"),
  kataTerlarang: () => get<Envelope<any>>("/api/kata-terlarang"),
  // existing
  volcanoStatus: volcanoStatusFailClosed,
  volcanoList: () => get<Envelope<VarItem[]>>("/api/volcanoes"),
  varLatest: () => get<Envelope<VarItem[]>>("/api/volcanoes/var/latest"),
  varByVolcano: (code: string, page = 1) => get<Envelope<Paginated<VarItem>>>(`/api/volcanoes/${code}/var${qs({ page })}`),
  varReport: (code: string, noticenumber: string) => get<Envelope<VarDetail>>(`/api/volcanoes/${code}/var/${noticenumber}`),
  wilayah: (p: { tingkat: string; provinsi?: string; kabupaten?: string; kecamatan?: string }) => get<Envelope<any>>(`/api/wilayah${qs(p)}`),
  wilayahTitik: (kode: string) => get<Envelope<any>>(`/api/wilayah/titik${qs({ kode })}`),
  jejak: (code: string, start?: string, end?: string, maxPages = 3) => get<Envelope<JejakPayload>>(`/api/volcanoes/${code}/jejak${qs({ start_date: start, end_date: end, max_pages: maxPages })}`),
  ground: (page = 1) => get<Envelope<Paginated<GroundItem>>>(`/api/ground-movements${qs({ page })}`),
  groundFilter: (params: { start_date?: string; end_date?: string; search?: string; province_id?: string; city_id?: string; page?: number; }) => get<Envelope<Paginated<GroundItem>>>(`/api/ground-movements/filter${qs(params as Record<string, string | number>)}`),
  groundDetail: (id: string) => get<Envelope<{ success: boolean; data: GroundDetail }>>(`/api/ground-movements/${id}`),
  earthquakes: (page = 1) => get<Envelope<Paginated<QuakeItem>>>(`/api/earthquakes${qs({ page })}`),
  earthquakeFilter: (params: { start_date?: string; end_date?: string; search?: string; page?: number; }) => get<Envelope<Paginated<QuakeItem>>>(`/api/earthquakes/filter${qs(params as Record<string, string | number>)}`),
  earthquakeDetail: (id: string) => get<Envelope<{ success: boolean; data: QuakeDetail }>>(`/api/earthquakes/${id}`),
  provinces: () => get<Envelope<{ success: boolean; data: AreaItem[] }>>("/api/areas/provinces"),
  cities: (provinceId: string) => get<Envelope<{ success: boolean; data: AreaItem[] }>>(`/api/areas/provinces/${provinceId}/cities`),
  statistics: () => get<Envelope<Statistics>>("/api/dashboard/statistics"),
  rektek: () => get<Envelope<Rektek>>("/api/dashboard/rektek"),
  highlights: () => get<Envelope<Highlights>>("/api/highlights"),
  pressReleases: (page = 1) => get<Envelope<Paginated<Record<string, unknown>>>>(`/api/press-releases${qs({ page })}`),
  pressRelease: (route: string) => get<Envelope<Record<string, unknown>>>(`/api/press-releases/${route}`),
  capFeed: () => get<Envelope<CapEntry[]>>("/api/cap/feed"),
  capVen: (uuid: string) => get<Envelope<CapDetail>>(`/api/cap/ven/${uuid}`),
  capVona: (notice: string) => get<Envelope<CapDetail>>(`/api/cap/vona/${notice}`),
  capVonaLatest: (smithsonianId: number | string) => get<Envelope<CapDetail>>(`/api/cap/vona/latest/${smithsonianId}`),
  myLocation: (lat: number, lng: number) => post<Envelope<{ success: boolean; data: MyLocation }>>("/api/geo/my-location", { lat, lng }),
  layers: () => get<Envelope<unknown>>("/api/geo/layers"),
};

/**
 * Foto pengamatan dari laporan VAR selalu lewat proxy Lensa: browser tidak memanggil server ESDM
 * langsung (Panduan §8). Alamat lain dikembalikan null supaya halaman memakai gambar cadangan.
 */
export function fotoProxy(url?: string | null): string | null {
  const u = (url || "").trim();
  if (!/^https:\/\/(magma\.vsi\.esdm\.go\.id\/img\/ga\/|vsi\.esdm\.go\.id\/data\/api\/files\/)/.test(u)) return null;
  return `${API_BASE}/api/foto-pengamatan/berkas${qs({ url: u })}`;
}

export function wmsUrl(params: Record<string, string>): string { return `${API_BASE}/api/geo/wms${qs(params as Record<string, string>)}`; }
export const WMS_LAYERS: Array<{ id: string; label: string }> = [
  { id: "pmbgi:KRB_GA_2023_KSP", label: "KRB Gunung Api" },
  { id: "pmbgi:ga_rek", label: "Zona Rekomendasi Gunungapi" },
  { id: "pmbgi:zkgt_indonesia", label: "Zona Kerentanan Gerakan Tanah" },
  { id: "pmbgi:krb_gempa_bumi_indonesia", label: "KRB Gempa Bumi" },
  { id: "pmbgi:krb_tsunami_indonesia", label: "KRB Tsunami" },
  { id: "pmbgi:peta_potensi_tsunami_indonesia", label: "Peta Potensi Tsunami" },
];
