import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { MapPinned, Crosshair, Info, RefreshCw, Layers, Navigation, Hospital, AlertTriangle, ExternalLink } from "lucide-react";
import { api, WMS_LAYERS, wmsUrl } from "../lib/api";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { RiskMap, type FacilityVisibility, type MapPoint } from "../components/RiskMap";
import { ErrorBox, Loading, PageHeader, Card, CardBody, SectionTitle, Badge } from "../components/ui";
import { levelColor, levelName } from "../lib/format";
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

async function fetchNearbyHospitals(point: MapPoint): Promise<HospitalItem[]> {
  const radius = 15000;
  const query = `[out:json][timeout:20];(node["amenity"~"hospital|clinic"](around:${radius},${point.lat},${point.lng});way["amenity"~"hospital|clinic"](around:${radius},${point.lat},${point.lng});relation["amenity"~"hospital|clinic"](around:${radius},${point.lat},${point.lng}););out center tags 30;`;
  const res = await fetch("https://overpass-api.de/api/interpreter", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8" },
    body: `data=${encodeURIComponent(query)}`,
  });
  if (!res.ok) throw new Error(`Layanan fasilitas kesehatan tidak tersedia (${res.status})`);
  const json = await res.json();
  const items: HospitalItem[] = (json?.elements || []).map((el: any) => {
    const lat = typeof el.lat === "number" ? el.lat : el.center?.lat;
    const lon = typeof el.lon === "number" ? el.lon : el.center?.lon;
    if (typeof lat !== "number" || typeof lon !== "number") return null;
    const name = el.tags?.name || (el.tags?.amenity === "clinic" ? "Klinik/Puskesmas (tanpa nama)" : "Rumah sakit (tanpa nama)");
    return {
      id: String(el.id),
      name,
      lat,
      lon,
      distanceKm: haversineKm(point.lat, point.lng, lat, lon),
      kind: el.tags?.amenity === "clinic" ? "Klinik" : "RS",
    };
  }).filter(Boolean);
  items.sort((a, b) => a.distanceKm - b.distanceKm);
  return items.slice(0, 5);
}

export function RiskMapPage() {
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const ground = useQuery({ queryKey: ["ground-map"], queryFn: () => api.ground(1) });
  const quakes = useQuery({ queryKey: ["quake-map"], queryFn: () => api.earthquakes(1) });
  const varLatest = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest, staleTime: 300_000 });
  const facilitiesQ = useQuery({ queryKey: ["fasilitas-peta"], queryFn: () => api.fasilitasPeta({ limit: 3000 }), staleTime: 600_000 });
  const [point, setPoint] = useState<MapPoint | null>(null);
  const [showVolcanoes, setShowVolcanoes] = useState(true);
  const [showGround, setShowGround] = useState(false);
  const [showQuakes, setShowQuakes] = useState(false);
  const [layer, setLayer] = useState(WMS_LAYERS[2].id);
  const [geoNote, setGeoNote] = useState<string | null>(null);
  const [facilityVisibility, setFacilityVisibility] = useState<FacilityVisibility>({
    rumah_sakit: true,
    puskesmas_klinik: false,
    pos: false,
    kantor_desa: true,
    titik_kumpul: false,
  });

  const risk = useQuery({ queryKey: ["my-location", point?.lat, point?.lng], queryFn: () => api.myLocation(point!.lat, point!.lng), enabled: Boolean(point) });
  const hospitals = useQuery({
    queryKey: ["hospitals", point?.lat, point?.lng],
    queryFn: () => fetchNearbyHospitals(point!),
    enabled: Boolean(point),
    staleTime: 300_000,
    retry: false,
  });

  const locate = () => {
    setGeoNote(null);
    if (!navigator.geolocation) { setGeoNote("Perangkat/browser tidak mendukung geolokasi."); return; }
    navigator.geolocation.getCurrentPosition(
      (pos) => setPoint({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      () => setGeoNote("Izin lokasi ditolak atau lokasi tidak tersedia."),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  };

  const volcanoes = (status.data?.data as any)?.volcanoes ?? (status.data?.data as any)?.gunung ?? [];
  const groundItems = (ground.data?.data as any)?.data ?? [];
  const quakeItems = (quakes.data?.data as any)?.data ?? [];
  const nearestVolcano = useMemo(() => {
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
    queryKey: ["rekomendasi-nearest", nearestVolcano?.code],
    queryFn: () => api.rekomendasi(nearestVolcano.code),
    enabled: Boolean(nearestVolcano?.code),
    staleTime: 120_000,
  });
  const photoByCode = useMemo(() => {
    const raw: any = varLatest.data?.data;
    const list: any[] = Array.isArray(raw) ? raw : (raw?.data ?? []);
    const map: Record<string, string> = {};
    for (const it of list) {
      const code = it?.gunung_api?.code || it?.gunung_api?.kode;
      const foto = it?.laporan_terakhir?.visual?.foto || it?.laporanTerakhir?.visual?.foto;
      if (code && typeof foto === "string" && foto.trim() && !map[code]) map[code] = foto.trim();
    }
    return map;
  }, [varLatest.data]);
  const facilityPoints = useMemo(() => {
    const base = toFacilityPoints(((facilitiesQ.data?.data as any)?.fasilitas as any[]) ?? []);
    const extra = (hospitals.data || []).map((h) => ({
      id: `overpass-${h.id}`,
      nama: h.name,
      jenis: h.kind === "RS" ? "rumah_sakit" : "puskesmas_klinik",
      kategori: (h.kind === "RS" ? "rumah_sakit" : "puskesmas_klinik") as FacilityCategory,
      lat: h.lat,
      lon: h.lon,
      alamat: null,
      osmId: null,
      distanceKm: h.distanceKm,
    }));
    return [...base, ...extra];
  }, [facilitiesQ.data, hospitals.data]);
  const facilityCounts = useMemo(() => {
    const out: Record<FacilityCategory, number> = { rumah_sakit: 0, puskesmas_klinik: 0, pos: 0, kantor_desa: 0, titik_kumpul: 0 };
    for (const item of facilityPoints) out[item.kategori] += 1;
    return out;
  }, [facilityPoints]);
  const locPayload: any = (risk.data as any)?.data ?? {};
  const location = locPayload.data ?? locPayload; // supports {data:{success,data:{...}}} and {data:{...}}
  const locObj = location?.provinsi !== undefined || location?.ground_movement !== undefined ? location : (locPayload.data ?? null);
  const loadErrors = [
    status.isError ? `Gunung: ${errText(status.error)}` : null,
    ground.isError ? `Gerakan tanah: ${errText(ground.error)}` : null,
    quakes.isError ? `Gempa: ${errText(quakes.error)}` : null,
  ].filter(Boolean) as string[];

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Peta & Cek Titik" title="Peta Risiko & Zona Resmi" description="Klik peta atau gunakan lokasi Anda untuk cek atribut zona resmi. Marker gunung memakai warna level resmi (MAGMA PVMBG). Basemap OSM publik (tanpa API key)." actions={<button className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark" onClick={locate}><Crosshair className="h-4 w-4" />Gunakan lokasi saya</button>} />

      {geoNote ? <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">{geoNote}</div> : null}
      {loadErrors.length > 0 ? (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
          <div className="font-semibold">Sebagian data gagal dimuat (peta tetap bisa dipakai untuk cek titik):</div>
          <ul className="mt-1 list-disc pl-5">{loadErrors.map((m) => <li key={m}>{m}</li>)}</ul>
        </div>
      ) : null}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_390px]">
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-white px-4 py-3 shadow-[0_1px_2px_rgba(31,26,23,.04)]">
            <span className="mr-1 inline-flex items-center gap-2 text-xs font-bold tracking-[.1em] text-muted"><Layers className="h-3.5 w-3.5" />LAYER</span>
            <ToggleChip active={showVolcanoes} color="#D83A2F" label={`Gunung api (${volcanoes.length})`} onClick={()=>setShowVolcanoes(v=>!v)} />
            <ToggleChip active={showGround} color="#D97706" label={`Gerakan tanah (${groundItems.length})`} onClick={()=>setShowGround(v=>!v)} />
            <ToggleChip active={showQuakes} color="#2563EB" label={`Gempa (${quakeItems.length})`} onClick={()=>setShowQuakes(v=>!v)} />
            {(Object.keys(FACILITY_META) as FacilityCategory[]).map((category) => (
              <ToggleChip
                key={category}
                active={Boolean(facilityVisibility[category])}
                color={FACILITY_META[category].color}
                label={`${FACILITY_META[category].label} (${facilityCounts[category]})`}
                onClick={() => setFacilityVisibility((prev) => ({ ...prev, [category]: !prev[category] }))}
              />
            ))}
            <button className="ml-auto inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-semibold text-primary hover:bg-primary-soft" onClick={()=>{status.refetch(); ground.refetch(); quakes.refetch(); facilitiesQ.refetch();}}><RefreshCw className="h-3.5 w-3.5" />Muat ulang</button>
          </div>

          <RiskMap volcanoes={volcanoes} ground={groundItems} quakes={quakeItems} point={point} onPick={setPoint} showVolcanoes={showVolcanoes} showGround={showGround} showQuakes={showQuakes} photoByCode={photoByCode} facilities={facilityPoints} facilityVisibility={facilityVisibility} />

          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl border border-line bg-white px-4 py-3 text-xs text-muted">
            <span className="font-semibold text-ink">Legenda:</span>
            {[{l:"Awas",v:4},{l:"Siaga",v:3},{l:"Waspada",v:2},{l:"Normal",v:1}].map(x => (
              <span key={x.l} className="inline-flex items-center gap-1.5">
                <svg viewBox="0 0 24 24" className="h-4 w-4" style={{ color: levelColor(x.v) }} fill="currentColor" aria-hidden="true"><path d="M12 2.5 3.2 20.5h17.6L12 2.5Z" opacity=".18"/><path d="M12 2.5 3.2 20.5h17.6L12 2.5Zm-2.2 9.4L12 9.1l2.2 2.8-1.2-.2L12 13l-1-1.3-1.2.2Z"/></svg>
                {x.l}
              </span>
            ))}
            <span className="inline-flex items-center gap-1.5">
              <svg viewBox="0 0 24 24" className="h-4 w-4 text-amber-600" fill="currentColor" aria-hidden="true"><path d="M12 2.5 3.2 20.5h17.6L12 2.5Z" opacity=".18"/><path d="M12 2.5 3.2 20.5h17.6L12 2.5Z" fill="none" stroke="currentColor" strokeWidth="1.5"/><path d="M8 15.5l2.2-4.5 1.8 2.2 1.2-1.2 2.8 3.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/></svg>
              Gerakan tanah
            </span>
            <span className="inline-flex items-center gap-1.5">
              <svg viewBox="0 0 24 24" className="h-4 w-4 text-red-600" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><circle cx="12" cy="12" r="8" opacity=".18" fill="currentColor" stroke="none"/><path d="M5.5 12h2l1.5-4 2.2 8 2.2-9 1.6 5H18" strokeLinecap="round" strokeLinejoin="round"/></svg>
              Gempa
            </span>
            {(Object.keys(FACILITY_META) as FacilityCategory[]).map((category) => (
              <span key={category} className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full" style={{ background: FACILITY_META[category].color }} />{FACILITY_META[category].label}</span>
            ))}
            <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-info" />Titik cek</span>
            <span className="ml-auto text-[11px]">Basemap © OpenStreetMap/CARTO · Data MAGMA PVMBG · Fasilitas OSM (ODbL)</span>
          </div>
        </div>

        <div className="space-y-4">
          <Card>
            <CardBody className="space-y-4">
              <SectionTitle title="Hasil Cek Titik" sub={point ? `${point.lat.toFixed(5)}, ${point.lng.toFixed(5)}` : "Belum ada titik dipilih"} />
              {!point ? (
                <div className="rounded-xl border border-dashed border-line bg-surface-dim p-5 text-sm text-muted">
                  <MapPinned className="mb-2 h-5 w-5 text-primary" />
                  Klik peta atau tekan <span className="font-semibold text-ink">Gunakan lokasi saya</span> untuk cek zona resmi di titik tersebut.
                  <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
                    <span className="rounded-full bg-white px-2.5 py-1 border border-line">1. Pilih titik</span>
                    <span className="rounded-full bg-white px-2.5 py-1 border border-line">2. Baca zona resmi</span>
                    <span className="rounded-full bg-white px-2.5 py-1 border border-line">3. Cek RS & evakuasi</span>
                  </div>
                </div>
              ) : risk.isLoading ? <Loading label="Memeriksa titik…" /> : risk.isError ? <ErrorBox error={risk.error} /> : locObj ? (
                <div className="space-y-3">
                  <div className="flex flex-wrap gap-2">
                    <span className="rounded-full bg-primary-soft px-3 py-1 text-xs font-semibold text-primary">{locObj.provinsi || "Provinsi tidak terdeteksi"}</span>
                    <span className="rounded-full bg-surface-dim px-3 py-1 text-xs font-semibold text-muted">{locObj.kab_kota || "Kab/Kota tidak terdeteksi"}</span>
                    <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">Titik diperiksa</span>
                  </div>
                  <ResultCard label="Gerakan tanah" value={locObj.ground_movement ? <><div className="flex items-center justify-between gap-2"><div className="font-semibold text-ink">{locObj.ground_movement.unsur || "Ada data"}</div><Badge tone="amber">Zona {locObj.ground_movement.zona || "Tidak tersedia"}</Badge></div><div className="mt-1 text-xs leading-5 text-muted">{locObj.ground_movement.keterangan || "Keterangan tidak tersedia."}</div><div className="mt-1 text-[11px] text-muted">Wilayah: {locObj.ground_movement.wilayah || "Tidak tersedia"}</div></> : <span className="text-muted">Tidak ada data gerakan tanah pada titik ini.</span>} />
                  <ResultCard label="Gempa bumi" value={locObj.earthquake ? <><div className="font-semibold text-ink">{locObj.earthquake.kelas || "Ada data"}</div><div className="mt-1 text-xs leading-5 text-muted">{locObj.earthquake.namobj || "Keterangan tidak tersedia."}</div></> : <span className="text-muted">Tidak ada data gempa bumi pada titik ini.</span>} />
                  <ResultCard label="Tsunami" value={locObj.tsunami ? <details className="text-xs"><summary className="cursor-pointer font-semibold text-primary">Ada data tsunami (lihat detail)</summary><pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] leading-5 text-muted">{JSON.stringify(locObj.tsunami, null, 2)}</pre></details> : <span className="text-muted">Tidak ada data tsunami pada titik ini.</span>} />
                  {(risk.data as any)?.meta ? <DataMeta meta={(risk.data as any).meta} /> : null}
                </div>
              ) : <div className="text-sm text-muted">Tidak ada hasil untuk titik ini.</div>}
            </CardBody>
          </Card>

          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Fasilitas Kesehatan Terdekat" sub="Perkiraan jarak lurus dari titik (OpenStreetMap)" />
              {!point ? <div className="text-sm text-muted">Pilih titik dulu untuk melihat fasilitas kesehatan terdekat.</div>
                : hospitals.isLoading ? <Loading label="Mencari rumah sakit/klinik terdekat…" />
                : hospitals.isError ? <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">Data fasilitas kesehatan tidak bisa dimuat saat ini. {errText(hospitals.error)}</div>
                : (hospitals.data?.length ? (
                  <div className="space-y-2">
                    {hospitals.data.map((h) => (
                      <div key={h.id} className="rounded-xl border border-line bg-[#FCFCFA] p-3">
                        <div className="flex items-start justify-between gap-3">
                          <div className="min-w-0">
                            <div className="flex items-center gap-2">
                              <span className="inline-flex rounded-md bg-red-50 px-1.5 py-0.5 text-[10px] font-bold text-primary">{h.kind}</span>
                              <div className="truncate text-sm font-semibold text-ink">{h.name}</div>
                            </div>
                            <div className="mt-1 text-[11px] text-muted">Jarak lurus: <span className="font-semibold text-ink">{h.distanceKm.toFixed(2)} km</span></div>
                          </div>
                          <a className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-line px-2 py-1.5 text-[11px] font-semibold text-primary hover:bg-primary-soft" href={`https://www.google.com/maps/dir/?api=1&origin=${point.lat},${point.lng}&destination=${h.lat},${h.lon}&travelmode=driving`} target="_blank" rel="noreferrer"><Navigation className="h-3 w-3" />Rute</a>
                        </div>
                      </div>
                    ))}
                    <div className="flex items-start gap-2 rounded-xl bg-surface-dim p-3 text-[11px] leading-5 text-muted">
                      <Hospital className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                      <span>Jarak adalah perkiraan garis lurus (bukan waktu tempuh/rute). Data dari OpenStreetMap (turunan), bukan data resmi fasilitas kesehatan.</span>
                    </div>
                  </div>
                ) : <div className="text-sm text-muted">Tidak ditemukan rumah sakit/klinik dalam radius 15 km dari titik ini (sumber: OpenStreetMap).</div>)}
            </CardBody>
          </Card>

          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Rekomendasi Evakuasi Terdekat" sub="Rekomendasi resmi PVMBG (verbatim) dari gunung terdekat titik" />
              {!point ? <div className="text-sm text-muted">Pilih titik dulu untuk melihat rekomendasi gunung terdekat.</div>
                : !nearestVolcano ? <div className="text-sm text-muted">Data gunung belum tersedia.</div>
                : (
                  <div className="space-y-3">
                    <div className="rounded-xl border border-line bg-[#FCFCFA] p-3">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="text-[10px] font-bold tracking-[.12em] text-muted">GUNUNG TERDEKAT</div>
                          <div className="mt-1 text-base font-bold text-ink">{nearestVolcano.name}</div>
                          <div className="mt-1 text-[11px] text-muted">Jarak lurus dari titik: <span className="font-semibold text-ink">{nearestVolcano.distanceKm.toFixed(1)} km</span></div>
                        </div>
                        <span className="inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-bold" style={{ background: `${levelColor(nearestVolcano.level)}14`, color: levelColor(nearestVolcano.level), border: `1px solid ${levelColor(nearestVolcano.level)}30` }}>
                          {levelName(nearestVolcano.level)}
                        </span>
                      </div>
                    </div>

                    {rekom.isLoading ? <Loading label="Memuat rekomendasi resmi…" /> : rekom.isError ? <div className="text-xs text-muted">Rekomendasi tidak bisa dimuat. {errText(rekom.error)}</div> : (() => {
                      const d: any = (rekom.data as any)?.data ?? {};
                      const recs: string[] = Array.isArray(d.rekomendasi) ? d.rekomendasi : (Array.isArray(d.recommendation) ? d.recommendation : []);
                      const waktu = d.waktu_laporan || d.waktuLaporan || d.statusDate || "Tidak tersedia";
                      return (
                        <div className="space-y-2">
                          <div className="flex items-start gap-2 rounded-xl bg-amber-50 border border-amber-200 p-3 text-[11px] leading-5 text-amber-900">
                            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                            <span>Ikuti rekomendasi resmi PVMBG/BPBD. Informasi ini ditampilkan apa adanya (verbatim) dari sumber MAGMA.</span>
                          </div>
                          {recs.length ? (
                            <ul className="space-y-2">
                              {recs.map((r: string, i: number) => (
                                <li key={i} className="flex gap-2 rounded-xl border border-[#F0DEDB] bg-[#FFF8F7] px-3 py-2 text-xs leading-5 text-[#5C3B38]">
                                  <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary text-[10px] font-bold text-white">{i + 1}</span>
                                  <span>{r}</span>
                                </li>
                              ))}
                            </ul>
                          ) : <div className="text-sm text-muted">Belum ada teks rekomendasi untuk gunung ini.</div>}
                          <div className="text-[11px] text-muted">Waktu laporan: {String(waktu)} · Sumber: MAGMA PVMBG (resmi)</div>
                          <a className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline" href={`#/app/gunung/${nearestVolcano.code}`}>Buka detail gunung <ExternalLink className="h-3 w-3" /></a>
                        </div>
                      );
                    })()}
                  </div>
                )}
            </CardBody>
          </Card>

          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Layer WMS Resmi" sub="Legenda dari layanan WMS MAGMA/PVMBG" />
              <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={layer} onChange={(e)=>setLayer(e.target.value)}>
                {WMS_LAYERS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
              </select>
              <div className="overflow-auto rounded-xl border border-line bg-[#FCFCFA] p-2">
                <img alt={`Legenda ${layer}`} className="max-w-full" src={wmsUrl({ service:"WMS", version:"1.1.1", request:"GetLegendGraphic", layer, format:"image/png" })} onError={(e)=>{ (e.currentTarget as HTMLImageElement).style.display='none'; }} />
              </div>
              <div className="flex items-start gap-2 rounded-xl bg-[#FFF7F6] p-3 text-[11px] leading-5 text-muted">
                <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                <span>GetMap raster WMS bisa ditolak WAF upstream MAGMA; legend/cek-titik tetap berfungsi. Lensa tidak menarik tile massal. Basemap peta publik (OSM/CARTO) — tanpa API key.</span>
              </div>
            </CardBody>
          </Card>
        </div>
      </div>

      {status.data?.meta ? <div className="space-y-2"><StaleBanner meta={status.data.meta as any} /><DataMeta meta={status.data.meta as any} /></div> : null}
    </div>
  );
}

function ResultCard({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-xl border border-line bg-[#FCFCFA] p-4">
      <div className="mb-1 text-[10px] font-bold tracking-[.14em] text-muted">{label.toUpperCase()}</div>
      <div className="text-sm">{value}</div>
    </div>
  );
}

function ToggleChip({ active, color, label, onClick }: { active: boolean; color: string; label: string; onClick: () => void }) {
  return (
    <button onClick={onClick} className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${active ? "bg-white text-ink" : "bg-surface-dim text-muted opacity-70"}`} style={{ borderColor: active ? color : "#EAE7E5" }}>
      <span className="h-2 w-2 rounded-full" style={{ background: color, opacity: active ? 1 : 0.35 }} />
      {label}
    </button>
  );
}
