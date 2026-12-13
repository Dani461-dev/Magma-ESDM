export type Meta = {
  source: string;
  disclaimer: string;
  fetchedAt: string;
  publishedAt: string | null;
  isStale: boolean;
  derived: boolean;
  derivedLabel?: string | null;
  snapshot?: boolean;
  snapshotLabel?: string;
};

export type Envelope<T> = {
  data: T;
  meta: Meta;
};

export type Volcano = {
  code: string;
  smithsonianId?: number;
  name: string;
  province?: string;
  kabupaten?: string;
  koter?: string;
  elevation?: number;
  lon?: number;
  lat?: number;
  levelNumeric?: number;
  level?: number | null;
  statusText?: string | null;
  statusDate?: string | null;
  hasVona?: boolean;
  url?: string;
};

export type StatusGroup = {
  level: number;
  status: string;
  jumlah: number;
  daftar_gunungapi: Array<string | { name: string; date: string }>;
};

export type StatusPayload = {
  summary: StatusGroup[];
  volcanoes: Volcano[];
};

export type Statistics = { var: number; ven: number; vona: number };

export type Highlights = {
  gunung_api?: StatusGroup[];
  gerakan_tanah?: { lokasi: string; date: string; url: string; zone: string };
  gempa_bumi?: { lokasi: string; date: string; url: string; zone: string };
};

export type RektekItem = { date: string; context: string; url: string };
export type Rektek = {
  lapsus?: RektekItem[];
  "gerakan-tanah"?: RektekItem[];
  "analisis-geologi"?: RektekItem[];
};

export type VarReport = {
  noticenumber: string;
  tanggal: string;
  dibuat_oleh?: string;
  visual?: { deskripsi?: string; lainnya?: string; foto?: string };
  klimatologi?: { deskripsi?: string };
  gempa?: { deskripsi?: string[] | string; grafik?: string };
  rekomendasi?: string;
};

export type VarItem = {
  gunung_api?: {
    code: string;
    nama: string;
    status?: number;
    koordinat?: { latitude: number; longitude: number };
    elevation?: number;
  };
  laporan_terakhir?: VarReport;
  url?: string;
  share?: Record<string, unknown>;
};

export type Paginated<T> = {
  data: T[];
  links?: Record<string, string | null>;
  meta?: {
    current_page: number;
    last_page: number;
    per_page: number;
    total: number;
    from?: number;
    to?: number;
  };
};

export type ParsedGempa = {
  count: number;
  type: string;
  amplitudeMm: [number | null, number | null];
  dominantMm: number | null;
  durationSeconds: [number | null, number | null];
  raw: string;
};

export type VarDetail = {
  volcano?: VarItem["gunung_api"];
  report: VarReport;
  url?: string;
  share?: Record<string, unknown>;
  derived: {
    gempaParsed: ParsedGempa[];
    rekomendasiLength: number;
    label: string;
  };
};

export type RecommendationVersion = {
  noticenumber: string;
  tanggal: string;
  volcanoCode?: string;
  volcanoName?: string;
  rekomendasi: string;
  isCurrent: boolean;
  fields: {
    charLength: number;
    sentences: number;
    radiiKm: number[];
    distancesKm: number[];
    mentions: Record<string, number>;
  };
  diff: {
    changed: boolean;
    similarity: number;
    addedSentences: string[];
    removedSentences: string[];
  };
};

export type JejakPayload = {
  versions: RecommendationVersion[];
  summary: {
    total: number;
    changedVersions: number;
    latestNoticenumber: string | null;
    latestTanggal: string | null;
  };
  range: { code: string; startDate: string; endDate: string };
  label: string;
};

export type GroundItem = {
  id: string;
  judul: string;
  pelapor?: string;
  local_datetime?: string;
  updated_at?: string;
  time_zone?: string;
  iso_datetime?: string;
  latitude?: number;
  longitude?: number;
  provinsi?: string;
  kabupaten_kota?: string;
  kecamatan?: string;
  kelurahan?: string;
  deskripsi?: string;
  kerentanan?: string;
  tingkat_kerentanan?: string;
  rekomendasi?: string;
  url?: string;
  thumbnail?: string;
  share?: Record<string, unknown>;
};

export type GroundDetail = {
  laporan?: GroundItem & { foto_kejadian?: string[]; foto_sosialisasi?: string };
  rekomendasi?: string[];
  share?: Record<string, unknown>;
};

export type QuakeItem = {
  id: string;
  judul: string;
  deskripsi?: string;
  rekomendasi?: string;
  date?: string;
  local_datetime?: string;
  time_zone?: string;
  magnitude?: number;
  kedalaman?: string | number;
  latitude?: number;
  longitude?: number;
  lokasi?: string;
  kota_terdekat?: string;
  zone?: string;
  intensitas?: string;
  berpotensi_tsunami?: boolean | string;
  url?: string;
  thumbnail?: string;
  share?: Record<string, unknown>;
};

export type QuakeDetail = QuakeItem;

export type AreaItem = { id: string; name: string };

export type CapEntry = {
  id: string;
  kind: "VEN" | "VONA" | null;
  ref: string | null;
  title: string;
  updated?: string;
  published?: string;
  summary?: string;
  link?: string;
};

export type CapArea = {
  areaDesc?: string;
  polygons: number[][][];
  circles: Array<{ center: number[]; radius: number | null; radiusUnit: string }>;
  note?: string;
};

export type CapInfo = {
  event?: string;
  headline?: string;
  description?: string;
  instruction?: string;
  severity?: string;
  urgency?: string;
  certainty?: string;
  effective?: string;
  expires?: string;
  senderName?: string;
  areas: CapArea[];
};

export type CapDetail = {
  identifier?: string;
  sender?: string;
  sent?: string;
  status?: string;
  msgType?: string;
  infos: CapInfo[];
  note?: string;
};

export type MyLocation = {
  provinsi?: string;
  kab_kota?: string;
  volcano?: Record<string, unknown> | null;
  volcano_advisory?: Record<string, unknown> | null;
  ground_movement?: {
    unsur?: string;
    keterangan?: string;
    wilayah?: string;
    zona?: string;
  } | null;
  earthquake?: {
    kelas?: string;
    namobj?: string;
    lcode?: string;
  } | null;
  tsunami?: Record<string, unknown> | null;
};
