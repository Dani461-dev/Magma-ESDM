import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Crosshair, Info, RefreshCw, Layers, Hospital, AlertTriangle, ExternalLink, MapPinned, Navigation, X } from "lucide-react";
import { api, WMS_LAYERS, wmsUrl, fotoProxy } from "../lib/api";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { RiskMap, type FacilityVisibility, type MapPoint, type TargetTerbang } from "../components/RiskMap";
import { ErrorBox, Loading, PageHeader, Card, CardBody , SectionTitle } from "../components/ui";
import { levelColor, levelColorPeta, levelName } from "../lib/format";
import { FACILITY_META, toFacilityPoints, type FacilityCategory } from "../lib/facilities";

function errText(err: unknown): string {
  if (err instanceof Error) return err.message;
  return String(err || "Permintaan gagal");
}

function haversineKm(aLat: number, aLon: number, bLat: number, bLon: number) {
  const R = 6371;
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(bLat - aLat);
  const dLon = toRad(bLon - aLon);
  const s1 = Math.sin(dLat / 2);
  const s2 = Math.sin(dLon / 2);
  const h = s1 * s1 + Math.cos(toRad(aLat)) * Math.cos(toRad(bLat)) * s2 * s2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

type HospitalItem = { id: string; name: string; lat: number; lon: number; distanceKm: number; kind: string };

const ATTR_LABEL: Record<string, string> = {
  namobj: "Nama objek",
  rekom: "Rekomendasi pada peta",
  radum: "Radius (m)",
  thnrek: "Tahun rekomendasi",
  remark: "Keterangan",
  thterbit: "Tahun terbit",
  clapi: "Kelas",
  stsapi: "Status",
  kelas: "Kelas",
};
const ATTR_HIDE = /^(objectid|fid|gid|shape_|srs|koord|path|metadata|fcode|lcode|layer|tim|vic|dur|vei|veea|tek|mon|matga|lav|eru|depmag|indga)/i;

function readableAttrs(attrs: any[]): Array<{ label: string; value: string }> {
  const picked: Array<{ label: string; value: string }> = [];
  for (const attr of attrs || []) {
    for (const [key, raw] of Object.entries(attr || {})) {
      const k = key.toLowerCase();
      if (ATTR_HIDE.test(k)) continue;
      if (raw === null || raw === "" || raw === undefined) continue;
      const label = ATTR_LABEL[k];
      if (!label) continue;
      let value = String(raw);
      if (k === "radum" && Number.isFinite(Number(raw))) value = `${(Number(raw) / 1000).toLocaleString("id-ID")} km`;
      if (!picked.some((p) => p.label === label && p.value === value)) picked.push({ label, value });
    }
  }
  return picked.slice(0, 8);
}

function splitRekomendasi(text?: string | null): string[] {
  if (!text) return [];
  return String(text)
    .split(/\r?\n/)
    .map((line) => line.replace(/^\s*\d+[.)]\s*/, "").trim())
    .filter(Boolean);
}

export function RiskMapPage() {
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const ground = useQuery({ queryKey: ["ground-map"], queryFn: () => api.ground(1) });
  const varLatest = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest, staleTime: 300_000 });
  const facilitiesQ = useQuery({ queryKey: ["fasilitas-peta"], queryFn: () => api.fasilitasPeta({ limit: 3000 }), staleTime: 600_000 });
  const [point, setPoint] = useState<MapPoint | null>(null);
  const [terbang, setTerbang] = useState<TargetTerbang | null>(null);
  const [showVolcanoes, setShowVolcanoes] = useState(true);
  const [showGround, setShowGround] = useState(false);
  const [layer, setLayer] = useState(WMS_LAYERS[2].id);
  const [geoNote, setGeoNote] = useState<string | null>(null);
  const [facilityVisibility, setFacilityVisibility] = useState<FacilityVisibility>({
    rumah_sakit: true,
    puskesmas_klinik: false,
    pos: false,
    kantor_desa: true,
    titik_kumpul: false,
  });

  const risk = useQuery({
    queryKey: ["my-location", point?.lat, point?.lng],
    queryFn: () => api.myLocation(point!.lat, point!.lng),
    enabled: Boolean(point),
  });
  const zonaQ = useQuery({
    queryKey: ["cek-titik", point?.lat, point?.lng],
    queryFn: () => api.cekTitik(point!.lat, point!.lng),
    enabled: Boolean(point),
    retry: false,
  });

  const pick = (p: MapPoint, fromGps = false) => {
    setPoint(p);
    setTerbang({ ...p, zoom: fromGps ? 12 : Math.max(11, 12), nonce: Date.now() });
  };

  const locate = () => {
    setGeoNote(null);
    if (!navigator.geolocation) { setGeoNote("Perangkat/browser tidak mendukung geolokasi."); return; }
    navigator.geolocation.getCurrentPosition(
      (pos) => pick({ lat: pos.coords.latitude, lng: pos.coords.longitude }, true),
      () => setGeoNote("Izin lokasi ditolak atau lokasi tidak tersedia."),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const clearPoint = () => { setPoint(null); setTerbang(null); setGeoNote(null); };

  const volcanoes = (status.data?.data as any)?.volcanoes ?? (status.data?.data as any)?.gunung ?? [];
  const groundItems = (ground.data?.data as any)?.data ?? [];
  const nearestComputed = useMemo(() => {
    if (!point) return null;
    let best: any = null;
    for (const v of volcanoes) {
      if (typeof v?.lat !== "number" || typeof v?.lon !== "number") continue;
      const d = haversineKm(point.lat, point.lng, v.lat, v.lon);
      if (!best || d < best.distanceKm) best = { ...v, distanceKm: d };
    }
    return best;
  }, [point, volcanoes]);
  const rekom = useQuery({
    queryKey: ["rekomendasi-nearest", nearestComputed?.code],
    queryFn: () => api.rekomendasi(nearestComputed.code),
    enabled: Boolean(nearestComputed?.code) && !zonaQ.data,
    staleTime: 120_000,
  });
  const photoByCode = useMemo(() => {
    const raw: any = varLatest.data?.data;
    const list: any[] = Array.isArray(raw) ? raw : (raw?.data ?? []);
    const map: Record<string, string> = {};
    for (const it of list) {
      const code = it?.gunung_api?.code || it?.gunung_api?.kode;
      const foto = it?.laporan_terakhir?.visual?.foto || it?.laporanTerakhir?.visual?.foto;
      const prox = typeof foto === "string" ? fotoProxy(foto) : null;
      if (code && prox && !map[code]) map[code] = prox;
    }
    return map;
  }, [varLatest.data]);
  const facilityPoints = useMemo(() => toFacilityPoints(((facilitiesQ.data?.data as any)?.fasilitas as any[]) ?? []), [facilitiesQ.data]);
  const hospitals = useMemo(() => {
    const data: HospitalItem[] = point
      ? facilityPoints
          .filter((f) => f.kategori === "rumah_sakit" || f.kategori === "puskesmas_klinik")
          .map((f) => ({ id: f.id, name: f.nama, lat: f.lat, lon: f.lon, kind: f.kategori === "rumah_sakit" ? "RS" : "Klinik", distanceKm: haversineKm(point.lat, point.lng, f.lat, f.lon) }))
          .filter((h) => h.distanceKm <= 15)
          .sort((x, y) => x.distanceKm - y.distanceKm)
          .slice(0, 5)
      : [];
    return { isLoading: facilitiesQ.isLoading, isError: facilitiesQ.isError, error: facilitiesQ.error, data };
  }, [point, facilityPoints, facilitiesQ.isLoading, facilitiesQ.isError, facilitiesQ.error]);
  const facilityCounts = useMemo(() => {
    const out: Record<FacilityCategory, number> = { rumah_sakit: 0, puskesmas_klinik: 0, pos: 0, kantor_desa: 0, titik_kumpul: 0 };
    for (const item of facilityPoints) out[item.kategori] += 1;
    return out;
  }, [facilityPoints]);

  const locPayload: any = (risk.data as any)?.data ?? {};
  const location = locPayload.data ?? locPayload;
  const locObj = location?.provinsi !== undefined || location?.ground_movement !== undefined ? location : (locPayload.data ?? null);
  const cekData: any = (zonaQ.data as any)?.data ?? null;
  const zonaLayers: any[] = cekData?.zona_resmi ?? [];
  const nearest: any = cekData?.gunung_terdekat ?? nearestComputed;
  const nearestLevel = nearest?.level ?? volcanoes.find((v: any) => (v.code || v.kode) === (nearest?.kode || nearest?.code))?.level;
  const nearestStatus = nearest?.status_teks || nearest?.statusText || levelName(nearestLevel);
  const rekomLines = useMemo(() => {
    const direct = splitRekomendasi(nearest?.rekomendasi);
    if (direct.length) return direct;
    const fallback = splitRekomendasi((rekom.data as any)?.data?.terkini?.teks);
    return fallback;
  }, [nearest?.rekomendasi, rekom.data]);
  const loadErrors = [
    status.isError ? `Gunung: ${errText(status.error)}` : null,
    ground.isError ? `Gerakan tanah: ${errText(ground.error)}` : null,
    zonaQ.isError ? `Zona resmi: ${errText(zonaQ.error)}` : null,
  ].filter(Boolean) as string[];

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Peta & Cek Titik" title="Peta & Zona Resmi" />

      {geoNote ? <div className="rounded-xl border border-garis bg-krem px-4 py-3 text-sm text-hutan">{geoNote}</div> : null}
      {loadErrors.length > 0 ? (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <div className="font-semibold">Sebagian data gagal dimuat (peta tetap bisa dipakai untuk cek titik):</div>
          <ul className="mt-1 list-disc pl-5">{loadErrors.map((m) => <li key={m}>{m}</li>)}</ul>
        </div>
      ) : null}

      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-white px-4 py-3 shadow-[0_1px_2px_rgba(15,23,42,.04)]">
          <span className="mr-1 inline-flex items-center gap-2 text-xs font-bold tracking-normal text-muted"><Layers className="h-3.5 w-3.5" />LAYER</span>
          <ToggleChip active={showVolcanoes} color="#1E40AF" label={`Gunung api (${volcanoes.length})`} onClick={() => setShowVolcanoes((v) => !v)} />
          <ToggleChip active={showGround} color="#D97706" label={`Gerakan tanah (${groundItems.length})`} onClick={() => setShowGround((v) => !v)} />
          {(Object.keys(FACILITY_META) as FacilityCategory[]).filter((category) => facilityCounts[category] > 0).map((category) => (
            <ToggleChip key={category} active={Boolean(facilityVisibility[category])} color={FACILITY_META[category].color} label={`${FACILITY_META[category].label} (${facilityCounts[category]})`} onClick={() => setFacilityVisibility((prev) => ({ ...prev, [category]: !prev[category] }))} />
          ))}
          <button className="ml-auto inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-semibold text-primary hover:bg-primary-soft" onClick={() => { status.refetch(); ground.refetch(); facilitiesQ.refetch(); zonaQ.refetch(); }}><RefreshCw className="h-3.5 w-3.5" />Muat ulang</button>
        </div>

        <div className="relative overflow-hidden rounded-2xl border border-line bg-white">
          <RiskMap
            volcanoes={volcanoes}
            ground={groundItems}
            quakes={[]}
            point={point}
            onPick={(p) => pick(p)}
            showVolcanoes={showVolcanoes}
            showGround={showGround}
            showQuakes={false}
            photoByCode={photoByCode}
            facilities={facilityPoints}
            facilityVisibility={facilityVisibility}
            terbangKe={terbang}
            labelTitik="Titik diperiksa"
            zoomSnap={0.1}
          />
          <div className="pointer-events-none absolute right-3 top-3 z-[1100] flex flex-wrap justify-end gap-2">
            <button onClick={locate} className="pointer-events-auto inline-flex min-h-[44px] items-center gap-2 rounded-full bg-primary px-4 text-sm font-semibold text-white shadow-[var(--shadow-cta)] hover:bg-primary-dark"><Crosshair className="h-4 w-4" />Gunakan lokasi saya</button>
            {point ? <button onClick={clearPoint} className="pointer-events-auto inline-flex min-h-[44px] items-center gap-2 rounded-full border border-line bg-white px-4 text-sm font-semibold text-ink shadow-[var(--shadow-lembut)] hover:bg-[#EFF6FF]"><X className="h-4 w-4" />Hapus</button> : null}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl border border-line bg-white px-4 py-3 text-xs text-muted">
          <span className="font-semibold text-ink">Legenda:</span>
          {[{ l: "Awas", v: 4 }, { l: "Siaga", v: 3 }, { l: "Waspada", v: 2 }, { l: "Normal", v: 1 }].map((x) => (
            <span key={x.l} className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: levelColorPeta(x.v) }} />{x.l}</span>
          ))}
          <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: "#D97706" }} />Gerakan tanah</span>
          {(Object.keys(FACILITY_META) as FacilityCategory[]).map((category) => (
            <span key={category} className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: FACILITY_META[category].color }} />{FACILITY_META[category].label}</span>
          ))}
          <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-info" />Titik cek</span>
          <span className="ml-auto text-[11px]">Peta dasar © OpenStreetMap · MAGMA PVMBG · Fasilitas OSM (ODbL)</span>
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <Card className="xl:col-span-2">
          <CardBody className="space-y-4">
            <SectionTitle title="Hasil Cek Titik" sub={point ? `${point.lat.toFixed(5)}, ${point.lng.toFixed(5)}` : "Belum ada titik dipilih"} />
            {!point ? (
              <div className="rounded-xl border border-dashed border-line bg-[#F8FAFC] p-5 text-sm text-muted">
                <MapPinned className="mb-2 h-5 w-5 text-primary" />
                Klik peta atau tekan <span className="font-semibold text-ink">Gunakan lokasi saya</span>.
              </div>
            ) : risk.isLoading || zonaQ.isLoading ? <Loading label="Memeriksa titik…" /> : !locObj && !cekData ? <ErrorBox error={risk.error || zonaQ.error} /> : (
              <div className="grid gap-4 md:grid-cols-2">
                <div className="md:col-span-2 flex flex-wrap gap-2">
                  <span className="rounded-full bg-primary-soft px-3 py-1 text-xs font-semibold text-primary">{locObj?.provinsi || "Provinsi tidak terdeteksi"}</span>
                  <span className="rounded-full bg-surface-dim px-3 py-1 text-xs font-semibold text-muted">{locObj?.kab_kota || "Kab/Kota tidak terdeteksi"}</span>
                  <span className="rounded-full bg-hijau-muda px-3 py-1 text-xs font-semibold text-hijau-tua">Titik diperiksa</span>
                </div>

                <div className="rounded-xl border border-line bg-[#F8FAFC] p-4 md:col-span-2">
                  <div className="text-[10px] font-bold tracking-normal text-muted">ZONA RESMI PVMBG</div>
                  {zonaQ.isError ? <div className="mt-2 text-sm text-muted">Zona resmi belum bisa diperiksa saat ini.</div> : zonaLayers.length === 0 ? <div className="mt-2 text-sm text-muted">Tidak ada atribut zona pada titik ini.</div> : (
                    <div className="mt-2 space-y-3">
                      {zonaLayers.map((z: any) => {
                        const label = WMS_LAYERS.find((l) => l.id === z.layer)?.label || z.layer;
                        const attrs = readableAttrs(z.attributes || []);
                        return (
                          <div key={z.layer} className="rounded-lg border border-line bg-white p-3">
                            <div className="text-xs font-bold text-ink">{label}</div>
                            {z.error ? <div className="mt-1 text-xs text-muted">Layer tidak dapat diperiksa saat ini.</div> : attrs.length === 0 ? <div className="mt-1 text-xs text-muted">Titik ini tidak berada di dalam zona pada layer ini.</div> : (
                              <dl className="mt-1 grid grid-cols-[140px_1fr] gap-x-3 gap-y-1 text-xs">
                                {attrs.map((a) => <div key={`${a.label}-${a.value}`} className="contents"><dt className="text-muted">{a.label}</dt><dd className="font-medium text-ink">{a.value}</dd></div>)}
                              </dl>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <ResultCard label="Gerakan tanah" value={locObj?.ground_movement ? <><div className="font-semibold text-ink">{locObj.ground_movement.unsur || "Ada data"}</div><div className="mt-1 text-xs leading-5 text-muted">{locObj.ground_movement.keterangan || "Keterangan tidak tersedia."}</div>{locObj.ground_movement.wilayah ? <div className="mt-1 text-[11px] text-muted">Wilayah: {locObj.ground_movement.wilayah}</div> : null}</> : <span className="text-muted">Tidak ada data gerakan tanah pada titik ini.</span>} />
                <ResultCard label="Gempa bumi" value={locObj?.earthquake ? <><div className="font-semibold text-ink">{locObj.earthquake.kelas || "Ada data"}</div><div className="mt-1 text-xs leading-5 text-muted">{locObj.earthquake.namobj || "Keterangan tidak tersedia."}</div></> : <span className="text-muted">Tidak ada data gempa bumi pada titik ini.</span>} />
                <ResultCard label="Tsunami" value={locObj?.tsunami ? <details className="text-xs"><summary className="cursor-pointer font-semibold text-primary">Ada data tsunami (lihat detail)</summary><dl className="mt-2 grid grid-cols-[120px_1fr] gap-x-3 gap-y-1">{Object.entries(locObj.tsunami).filter(([, v]) => v !== null && v !== "").slice(0, 10).map(([k, v]) => <div key={k} className="contents"><dt className="text-muted">{k}</dt><dd className="text-ink">{String(v)}</dd></div>)}</dl></details> : <span className="text-muted">Tidak ada data tsunami pada titik ini.</span>} />
                {(risk.data as any)?.meta ? <div className="md:col-span-2"><DataMeta meta={(risk.data as any).meta} /></div> : null}
              </div>
            )}
          </CardBody>
        </Card>

        <Card>
          <CardBody className="space-y-3">
            <SectionTitle title="Fasilitas Kesehatan Terdekat" sub="Perkiraan jarak lurus dari titik (OpenStreetMap)" />
            {!point ? <div className="text-sm text-muted">Pilih titik dulu.</div>
              : hospitals.isLoading ? <Loading label="Memuat fasilitas…" />
              : hospitals.isError ? <div className="rounded-xl border border-garis bg-krem px-3 py-2 text-xs text-hutan">Data fasilitas tidak bisa dimuat. {errText(hospitals.error)}</div>
              : hospitals.data.length ? (
                <div className="space-y-2">
                  {hospitals.data.map((h) => (
                    <div key={h.id} className="rounded-xl border border-line bg-[#F8FAFC] p-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex items-center gap-2"><span className="inline-flex rounded-md bg-kutipan px-1.5 py-0.5 text-[10px] font-bold text-primary">{h.kind}</span><div className="truncate text-sm font-semibold text-ink">{h.name}</div></div>
                          <div className="mt-1 text-[11px] text-muted">Jarak lurus: <span className="font-semibold text-ink">{h.distanceKm.toFixed(2)} km</span></div>
                        </div>
                        <a className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-line px-2 py-1.5 text-[11px] font-semibold text-primary hover:bg-primary-soft" href={`https://www.google.com/maps/dir/?api=1&origin=${point.lat},${point.lng}&destination=${h.lat},${h.lon}&travelmode=driving`} target="_blank" rel="noreferrer"><Navigation className="h-3 w-3" />Rute</a>
                      </div>
                    </div>
                  ))}
                  <div className="flex items-start gap-2 rounded-xl bg-surface-dim p-3 text-[11px] leading-5 text-muted"><Hospital className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" /><span>Jarak garis lurus, bukan waktu tempuh. Data OpenStreetMap, mungkin tidak lengkap.</span></div>
                </div>
              ) : <div className="text-sm text-muted">Tidak ada RS/klinik dalam radius 15 km pada data fasilitas Lensa.</div>}
          </CardBody>
        </Card>

        <Card>
          <CardBody className="space-y-3">
            <SectionTitle title="Rekomendasi PVMBG Gunung Terdekat" sub={nearest ? `${nearest.nama || nearest.name || nearest.code} · ${nearest.jarak_km != null ? `${Number(nearest.jarak_km).toFixed(1)} km` : nearest.distanceKm != null ? `${Number(nearest.distanceKm).toFixed(1)} km` : ""}` : "Pilih titik dulu"} />
            {!point ? <div className="text-sm text-muted">Pilih titik dulu.</div> : !nearest ? <div className="text-sm text-muted">Data gunung belum tersedia.</div> : (
              <div className="space-y-3">
                <div className="rounded-xl border border-line bg-[#F8FAFC] p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="text-[10px] font-bold tracking-normal text-muted">GUNUNG TERDEKAT</div>
                      <div className="mt-1 text-base font-bold text-ink">{nearest.nama || nearest.name}</div>
                      <div className="mt-1 text-[11px] text-muted">Jarak lurus: <span className="font-semibold text-ink">{Number(nearest.jarak_km ?? nearest.distanceKm ?? 0).toFixed(1)} km</span></div>
                    </div>
                    <span className="inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-bold" style={{ background: `${levelColor(nearestLevel)}14`, color: levelColor(nearestLevel), border: `1px solid ${levelColor(nearestLevel)}30` }}>{nearestStatus}</span>
                  </div>
                </div>
                <div className="flex items-start gap-2 rounded-xl border border-garis bg-krem p-3 text-[11px] leading-5 text-hutan"><AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" /><span>Ikuti rekomendasi resmi PVMBG/BPBD.</span></div>
                {rekomLines.length ? <ul className="space-y-2">{rekomLines.map((r, i) => <li key={i} className="flex gap-2 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-2 text-xs leading-5 text-[#1E293B]"><span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary text-[10px] font-bold text-white">{i + 1}</span><span>{r}</span></li>)}</ul> : <div className="text-sm text-muted">Belum ada teks rekomendasi.</div>}
                <div className="text-[11px] text-muted">Sumber: MAGMA PVMBG{nearest.status_tanggal ? ` · ${nearest.status_tanggal}` : ""}</div>
                <a className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline" href={`#/app/gunung/${nearest.kode || nearest.code}`}>Buka detail gunung <ExternalLink className="h-3 w-3" /></a>
              </div>
            )}
          </CardBody>
        </Card>

        <Card>
          <CardBody className="space-y-3">
            <SectionTitle title="Legenda Zona Resmi" sub="Keterangan warna dari peta resmi PVMBG" />
            <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={layer} onChange={(e) => setLayer(e.target.value)}>
              {WMS_LAYERS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
            </select>
            <div className="overflow-auto rounded-xl border border-line bg-[#F8FAFC] p-2">
              <img alt={`Legenda ${layer}`} className="max-w-full" src={wmsUrl({ service: "WMS", version: "1.1.1", request: "GetLegendGraphic", layer, format: "image/png" })} onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = "none"; }} />
            </div>
            <div className="flex items-start gap-2 rounded-xl bg-[#EFF6FF] p-3 text-[11px] leading-5 text-muted"><Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" /><span>Gambar zona bisa gagal dimuat dari server PVMBG; legenda dan cek titik tetap berfungsi.</span></div>
          </CardBody>
        </Card>
      </div>

      {status.data?.meta ? <div className="space-y-2"><StaleBanner meta={status.data.meta as any} /><DataMeta meta={status.data.meta as any} /></div> : null}
    </div>
  );
}

function ResultCard({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-xl border border-line bg-[#F8FAFC] p-4">
      <div className="mb-1 text-[10px] font-bold tracking-normal text-muted">{label.toUpperCase()}</div>
      <div className="text-sm">{value}</div>
    </div>
  );
}

function ToggleChip({ active, color, label, onClick }: { active: boolean; color: string; label: string; onClick: () => void }) {
  return (
    <button onClick={onClick} className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${active ? "bg-white text-ink" : "bg-surface-dim text-muted opacity-70"}`} style={{ borderColor: active ? color : "#E2E8F0" }}>
      <span className="h-2 w-2 rounded-full" style={{ background: color, opacity: active ? 1 : 0.35 }} />
      {label}
    </button>
  );
}