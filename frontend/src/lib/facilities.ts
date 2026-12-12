export type FacilityCategory = "rumah_sakit" | "puskesmas_klinik" | "pos" | "kantor_desa" | "titik_kumpul";

export type FacilityPoint = {
  id: string;
  nama: string;
  jenis: string;
  kategori: FacilityCategory;
  lat: number;
  lon: number;
  alamat?: string | null;
  osmId?: string | null;
};

export const FACILITY_META: Record<FacilityCategory, { label: string; color: string }> = {
  rumah_sakit: { label: "Rumah Sakit", color: "#DC2626" },
  puskesmas_klinik: { label: "Puskesmas/Klinik", color: "#DB2777" },
  pos: { label: "Pos (Posyandu/Poskesdes)", color: "#EA580C" },
  kantor_desa: { label: "Kantor Desa", color: "#2563EB" },
  titik_kumpul: { label: "Titik Kumpul/Evakuasi", color: "#059669" },
};

const POS_RE = /\b(posyandu|poskesdes|pos\s*siaga|pos\s*pelayanan|pos\s*kesehatan|pustu)\b/i;

export function classifyFacility(jenis?: string | null, nama?: string | null): FacilityCategory | null {
  const kind = String(jenis || "").toLowerCase();
  const name = String(nama || "");
  if (kind === "rumah_sakit" || kind === "puskesmas_klinik") {
    return POS_RE.test(name) ? "pos" : (kind as FacilityCategory);
  }
  if (kind === "kantor_desa" || kind === "titik_kumpul") return kind;
  return null;
}

export function toFacilityPoints(raw: any[]): FacilityPoint[] {
  const out: FacilityPoint[] = [];
  for (const item of raw || []) {
    const lat = typeof item?.lat === "number" ? item.lat : Number(item?.lat);
    const lon = typeof item?.lon === "number" ? item.lon : Number(item?.lon);
    const kategori = classifyFacility(item?.jenis, item?.nama);
    if (!kategori || !Number.isFinite(lat) || !Number.isFinite(lon)) continue;
    out.push({
      id: String(item?.id ?? `${lat},${lon}`),
      nama: item?.nama || FACILITY_META[kategori].label,
      jenis: String(item?.jenis || kategori),
      kategori,
      lat,
      lon,
      alamat: item?.alamat ?? null,
      osmId: item?.osm_id ?? null,
    });
  }
  return out;
}