import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, Mountain, AlertTriangle, Activity, TrendingUp, Clock, MapPinned, RefreshCw, Search, Radio, ChevronRight, ShieldCheck } from "lucide-react";
import { api } from "../lib/api";
import { formatWib, formatDate, levelColor, levelName } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { ErrorBox, Loading, Card, CardBody, SectionTitle, LevelPill, Badge } from "../components/ui";
import { RiskMap, type FacilityVisibility } from "../components/RiskMap";
import { FACILITY_META, toFacilityPoints, type FacilityCategory } from "../lib/facilities";

export function Dashboard() {
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const stats = useQuery({ queryKey: ["statistics"], queryFn: api.statistics });
  const highlights = useQuery({ queryKey: ["highlights"], queryFn: api.highlights });
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });
  const varLatest = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest, staleTime: 300_000 });
  const facilitiesQ = useQuery({ queryKey: ["fasilitas-peta"], queryFn: () => api.fasilitasPeta({ limit: 2500 }), staleTime: 600_000 });
  const [q, setQ] = useState("");
  const [levelFilter, setLevelFilter] = useState<number | "all">("all");
  const [showMonitoring, setShowMonitoring] = useState(true);
  const [facilityVisibility, setFacilityVisibility] = useState<FacilityVisibility>({
    rumah_sakit: true,
    puskesmas_klinik: false,
    pos: true,
    kantor_desa: true,
    titik_kumpul: false,
  });

  const meta: any = status.data?.meta;
  const payload: any = status.data?.data ?? {};
  const summary: any[] = payload.summary ?? payload.ringkasan ?? [];
  const volcanoes: any[] = payload.volcanoes ?? payload.gunung ?? [];

  const counts = [4, 3, 2, 1].map((lvl) => ({
    level: lvl, name: levelName(lvl),
    count: summary.find((s) => Number(s.level) === lvl)?.jumlah ?? volcanoes.filter((v) => Number(v.level ?? v.level_numerik) === lvl).length,
  }));
  const awas = counts.find(c=>c.level===4)?.count ?? 0;
  const siaga = counts.find(c=>c.level===3)?.count ?? 0;
  const waspada = counts.find(c=>c.level===2)?.count ?? 0;

  const needAttention = volcanoes.filter(v => Number(v.level ?? v.level_numerik ?? 0) >= 2).sort((a,b)=>Number(b.level??b.level_numerik??0)-Number(a.level??a.level_numerik??0));
  const facilityPoints = useMemo(() => toFacilityPoints(((facilitiesQ.data?.data as any)?.fasilitas as any[]) ?? []), [facilitiesQ.data]);
  const facilityCounts = useMemo(() => {
    const counts: Record<FacilityCategory, number> = { rumah_sakit: 0, puskesmas_klinik: 0, pos: 0, kantor_desa: 0, titik_kumpul: 0 };
    for (const item of facilityPoints) counts[item.kategori] += 1;
    return counts;
  }, [facilityPoints]);

  const latestList: any[] = useMemo(() => {
    const raw: any = varLatest.data?.data;
    return Array.isArray(raw) ? raw : (raw?.data ?? []);
  }, [varLatest.data]);
  const photoByCode = useMemo(() => {
    const map: Record<string, string> = {};
    for (const it of latestList) {
      const code = it?.gunung_api?.code || it?.gunung_api?.kode;
      const foto = it?.laporan_terakhir?.visual?.foto || it?.laporanTerakhir?.visual?.foto;
      if (code && typeof foto === "string" && foto.trim() && !map[code]) map[code] = foto.trim();
    }
    return map;
  }, [latestList]);

  const monitoringPosts = useMemo(() => {
    const term = q.trim().toLowerCase();
    return volcanoes.filter((v:any) => {
      const level = Number(v.level ?? v.level_numerik ?? 0);
      if (levelFilter !== "all" && level !== levelFilter) return false;
      if (!term) return true;
      const hay = `${v.name||v.nama||""} ${v.code||v.kode||""} ${v.province||v.provinsi||""} ${v.kabupaten||""}`.toLowerCase();
      return hay.includes(term);
    }).sort((a:any,b:any)=>Number(b.level??b.level_numerik??0)-Number(a.level??a.level_numerik??0) || String(a.name||a.nama||"").localeCompare(String(b.name||b.nama||"")));
  }, [volcanoes, q, levelFilter]);

  const recentReports = latestList.slice(0, 6);
  const h = health.data;
  const lastUpdate = meta?.fetchedAt || meta?.fetched_at || meta?.diambil;

  return (
    <div className="space-y-6">
      <div className="rounded-3xl border border-[#ECD7D4] bg-[linear-gradient(135deg,#FFFFFF_0%,#FFF7F6_45%,#FCEBE8_100%)] p-6 shadow-[0_1px_2px_rgba(31,26,23,.04)]">
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div className="max-w-3xl">
            <span className="inline-flex items-center gap-2 rounded-full bg-white/80 px-3 py-1 text-[11px] font-bold tracking-[.14em] text-primary border border-[#F0DEDB]">DASBOR PEMANTAUAN</span>
            <h1 className="mt-3 text-3xl font-extrabold tracking-tight text-ink sm:text-4xl">Ringkasan Gunung Api & Pos Pemantauan</h1>
            <p className="mt-2 text-sm leading-6 text-muted">Data status/rekomendasi ditampilkan apa adanya dari MAGMA PVMBG. Gunakan sebagai konteks situasi; untuk peringatan resmi ikuti PVMBG/BPBD.</p>
            <div className="mt-4 flex flex-wrap gap-2 text-xs">
              <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1.5 border border-line text-muted"><Clock className="h-3.5 w-3.5 text-primary" />Pembaruan: <span className="font-semibold text-ink">{lastUpdate ? formatWib(String(lastUpdate)) : "Belum tersedia"}</span></span>
              <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1.5 border border-line text-muted"><ShieldCheck className="h-3.5 w-3.5 text-primary" />Sumber: MAGMA PVMBG</span>
              {(() => { const m = String((status.data?.data as any)?.mode || meta?.mode || h?.status?.mode || ""); return m && m !== "live" ? <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1.5 border border-line text-muted"><Radio className="h-3.5 w-3.5 text-primary" />Mode: <span className="font-semibold text-ink uppercase">{m}</span></span> : null; })()}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button onClick={()=>{status.refetch(); stats.refetch(); highlights.refetch(); health.refetch(); varLatest.refetch();}} className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#FFF7F6]"><RefreshCw className="h-4 w-4" />Muat ulang</button>
            <Link to="/app/peta" className="inline-flex items-center gap-2 rounded-xl border border-[#E2CDCA] bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#FFF7F6]"><MapPinned className="h-4 w-4 text-primary" />Cek Lokasi</Link>
            <Link to="/app/jejak" className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark">Jejak Rekomendasi <ArrowRight className="h-4 w-4" /></Link>
          </div>
        </div>
      </div>

      {meta ? <StaleBanner meta={meta} /> : null}
      {meta ? <DataMeta meta={meta} /> : null}
      {status.isError ? <ErrorBox error={status.error} /> : null}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <Kpi icon={<Mountain className="h-5 w-5" />} label="Gunung terpantau" value={status.isLoading ? "…" : (volcanoes.length || 0)} />
        <Kpi icon={<AlertTriangle className="h-5 w-5" />} label="Level IV (Awas)" value={status.isLoading ? "…" : awas} tone="text-awas" bg="bg-awas-bg" />
        <Kpi icon={<Activity className="h-5 w-5" />} label="Level III (Siaga)" value={status.isLoading ? "…" : siaga} tone="text-siaga" bg="bg-siaga-bg" />
        <Kpi icon={<TrendingUp className="h-5 w-5" />} label="Level II (Waspada)" value={status.isLoading ? "…" : waspada} tone="text-waspada" bg="bg-waspada-bg" />
        <Kpi icon={<Clock className="h-5 w-5" />} label="Laporan VAR" value={stats.data?.data?.var ?? (stats.isLoading ? "…" : "Belum ada")} />
      </div>

      {needAttention.length > 0 ? (
        <Card>
          <CardBody>
            <SectionTitle title="Prioritas Pemantauan" sub="Gunung Level II+ yang perlu dipantau (data MAGMA)" right={<Link className="text-sm font-semibold text-primary hover:underline" to="/app/gunung">Lihat semua gunung</Link>} />
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
              {needAttention.slice(0, 4).map((v:any) => {
                const code = v.code || v.kode;
                const photo = photoByCode[code];
                return (
                  <Link key={code} to={`/app/gunung/${code}`} className="group overflow-hidden rounded-2xl border border-line bg-[#FCFCFA] hover:border-[#E6D6D3] hover:shadow-sm transition">
                    <div className="h-36 bg-[#F7F3F2]">
                      <img src={photo || `${import.meta.env.BASE_URL}volcano-fallback.svg`} alt={v.name || v.nama || code} className="h-full w-full object-cover bg-[#F7F3F2]" loading="lazy" onError={(e)=>{ const img=e.currentTarget as HTMLImageElement; const fb=`${import.meta.env.BASE_URL}volcano-fallback.svg`; if(img.src!==fb) img.src=fb; }} />
                    </div>
                    <div className="p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-[10px] font-bold tracking-[.12em] text-muted">{code}</div>
                          <div className="mt-1 font-bold text-ink group-hover:text-primary">{v.name || v.nama}</div>
                        </div>
                        <span className="h-2.5 w-2.5 rounded-full mt-1" style={{ background: levelColor(Number(v.level ?? v.level_numerik)) }} />
                      </div>
                      <div className="mt-2"><LevelPill level={Number(v.level ?? v.level_numerik)} text={v.statusText || v.status_teks} /></div>
                      <div className="mt-2 text-xs text-muted">{v.province || v.provinsi || "Provinsi tidak tersedia"}</div>
                      <div className="mt-1 text-[11px] text-muted">Pembaruan: {formatDate(String(v.statusDate || v.status_tanggal || v.tanggal || "")) || "Belum ada"}</div>
                    </div>
                  </Link>
                );
              })}
            </div>
          </CardBody>
        </Card>
      ) : null}

      <Card>
        <CardBody className="space-y-3">
          <SectionTitle
            title="Peta Pemantauan"
            sub="Pos pantau gunung MAGMA + rumah sakit, puskesmas, pos, kantor desa, dan titik kumpul (OpenStreetMap)."
            right={<Link className="text-sm font-semibold text-primary hover:underline" to="/app/peta">Buka peta</Link>}
          />
          <div className="flex flex-wrap items-center gap-2">
            <button onClick={() => setShowMonitoring((v) => !v)} className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${showMonitoring ? "border-[#334155] bg-white text-ink" : "border-line bg-surface-dim text-muted opacity-70"}`}>
              <span className="h-2 w-2 rounded-full" style={{ background: "#334155", opacity: showMonitoring ? 1 : 0.35 }} />
              Pos Pantau ({volcanoes.length})
            </button>
            {(Object.keys(FACILITY_META) as FacilityCategory[]).map((category) => (
              <button
                key={category}
                onClick={() => setFacilityVisibility((prev) => ({ ...prev, [category]: !prev[category] }))}
                className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold transition ${facilityVisibility[category] ? "bg-white text-ink" : "bg-surface-dim text-muted opacity-70"}`}
                style={{ borderColor: facilityVisibility[category] ? FACILITY_META[category].color : "#EAE7E5" }}
              >
                <span className="h-2 w-2 rounded-full" style={{ background: FACILITY_META[category].color, opacity: facilityVisibility[category] ? 1 : 0.35 }} />
                {FACILITY_META[category].label} ({facilityCounts[category]})
              </button>
            ))}
            {facilitiesQ.isLoading ? <span className="text-[11px] text-muted">Memuat fasilitas…</span> : null}
            {facilitiesQ.isError ? <span className="text-[11px] text-[#9A4A44]">Fasilitas gagal dimuat.</span> : null}
          </div>
          <div className="overflow-hidden rounded-xl border border-line">
            <div className="[&_.leaflet-container]:!h-[560px]">
              <RiskMap
                volcanoes={volcanoes}
                ground={[]}
                quakes={[]}
                point={null}
                onPick={() => {}}
                showVolcanoes={false}
                showMonitoring={showMonitoring}
                monitoringPosts={volcanoes}
                facilities={facilityPoints}
                facilityVisibility={facilityVisibility}
                showGround={false}
                showQuakes={false}
                photoByCode={photoByCode}
                center={[-2.5, 118]}
                zoom={5}
              />
            </div>
          </div>
          <div className="flex flex-wrap gap-3 text-[11px] text-muted">
            <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: "#334155" }} />Pos Pantau</span>
            {(Object.keys(FACILITY_META) as FacilityCategory[]).map((category) => (
              <span key={category} className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: FACILITY_META[category].color }} />{FACILITY_META[category].label}</span>
            ))}
          </div>
        </CardBody>
      </Card>

      <div className="space-y-5">
        <Card>
          <CardBody>
            <SectionTitle title="Pos Pemantauan Gunung Api" sub="Daftar titik pantau berdasarkan gunung terpantau MAGMA (filter & cari)" right={<span className="text-xs text-muted">{monitoringPosts.length} titik</span>} />
            <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-center">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                <input value={q} onChange={(e)=>setQ(e.target.value)} placeholder="Cari gunung / kode / provinsi / kabupaten..." className="w-full rounded-xl border border-line bg-white py-2.5 pl-9 pr-3 text-sm outline-none focus:border-[#E6B9B3] focus:ring-4 focus:ring-primary-soft" />
              </div>
              <div className="flex flex-wrap gap-2">
                {(["all",4,3,2,1] as const).map((lvl) => (
                  <button key={String(lvl)} onClick={()=>setLevelFilter(lvl)} className={`rounded-full px-3 py-1.5 text-xs font-semibold border transition ${levelFilter===lvl ? "bg-primary text-white border-primary" : "bg-white text-muted border-line hover:border-[#E6D6D3]"}`}>
                    {lvl === "all" ? "Semua" : levelName(lvl)}
                  </button>
                ))}
              </div>
            </div>
            {status.isLoading ? <Loading /> : (
              <div className="overflow-auto max-h-[420px]">
                <table className="w-full text-sm">
                  <thead className="sticky top-0 bg-white"><tr className="border-b border-line text-left text-[11px] font-bold uppercase tracking-[.08em] text-muted">
                    <th className="py-3 pr-3">Pos / Gunung</th><th className="py-3 pr-3">Wilayah</th><th className="py-3 pr-3">Level</th><th className="py-3 pr-3">Pembaruan</th><th className="py-3">Aksi</th>
                  </tr></thead>
                  <tbody>
                    {monitoringPosts.slice(0, 60).map((v:any) => {
                      const code = v.code || v.kode;
                      const name = v.name || v.nama || code;
                      return (
                        <tr key={code} className="border-b border-[#F2EFEE] hover:bg-[#FFFAF9]">
                          <td className="py-3 pr-3">
                            <div className="font-semibold text-ink">Pos Pantau {name}</div>
                            <div className="font-mono text-[11px] text-muted">{code}</div>
                          </td>
                          <td className="py-3 pr-3 text-muted">{[v.kabupaten, v.province || v.provinsi].filter(Boolean).join(", ") || "Tidak tersedia"}</td>
                          <td className="py-3 pr-3"><LevelPill level={Number(v.level ?? v.level_numerik)} text={v.statusText || v.status_teks} /></td>
                          <td className="py-3 pr-3 text-muted">{formatWib(v.statusDate || v.status_tanggal) || "Belum ada"}</td>
                          <td className="py-3"><Link className="inline-flex items-center gap-1 font-semibold text-primary hover:underline" to={`/app/gunung/${code}`}>Detail <ChevronRight className="h-3.5 w-3.5" /></Link></td>
                        </tr>
                      );
                    })}
                    {monitoringPosts.length === 0 && <tr><td colSpan={5} className="py-8 text-center text-muted">Tidak ada pos pantau yang cocok.</td></tr>}
                  </tbody>
                </table>
              </div>
            )}
            <p className="mt-3 text-[11px] leading-5 text-muted">Daftar ini diturunkan dari data gunung terpantau MAGMA (kode/nama/wilayah/level/status). Bukan daftar resmi pos PGA/PPGA terpisah kecuali tercantum di sumber.</p>
          </CardBody>
        </Card>

        </div>

      <div className="grid gap-5 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardBody>
            <SectionTitle title="Laporan VAR Terbaru" sub="Laporan aktivitas gunung api terbaru (MAGMA)" right={<Link className="text-sm font-semibold text-primary hover:underline" to="/app/laporan">Lihat semua</Link>} />
            {varLatest.isLoading ? <Loading /> : recentReports.length === 0 ? <div className="text-sm text-muted">Belum ada laporan terbaru.</div> : (
              <div className="grid gap-3 md:grid-cols-2">
                {recentReports.map((it:any, idx:number) => {
                  const code = it?.gunung_api?.code || it?.gunung_api?.kode;
                  const name = it?.gunung_api?.nama || it?.gunung_api?.name || code || "Gunung";
                  const report = it?.laporan_terakhir || it?.laporanTerakhir || {};
                  const notice = report?.noticenumber || report?.notice_number;
                  const foto = report?.visual?.foto;
                  return (
                    <div key={`${code}-${notice || idx}`} className="flex gap-3 rounded-xl border border-line bg-[#FCFCFA] p-3">
                      <div className="h-20 w-24 shrink-0 overflow-hidden rounded-lg bg-[#F7F3F2] border border-line">
                        <img src={foto || `${import.meta.env.BASE_URL}volcano-fallback.svg`} alt={name} className="h-full w-full object-cover bg-[#F7F3F2]" loading="lazy" onError={(e)=>{ const img=e.currentTarget as HTMLImageElement; const fb=`${import.meta.env.BASE_URL}volcano-fallback.svg`; if(img.src!==fb) img.src=fb; }} />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-bold tracking-[.1em] text-muted">{code}</span>
                          <Badge tone="amber">VAR</Badge>
                        </div>
                        <div className="mt-1 truncate font-semibold text-ink">{name}</div>
                        <div className="mt-1 text-[11px] text-muted">{formatWib(report?.tanggal || report?.issued_at)}</div>
                        {code && notice ? <Link className="mt-2 inline-flex text-xs font-semibold text-primary hover:underline" to={`/app/laporan/${code}/${notice}`}>Buka laporan</Link> : null}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </CardBody>
        </Card>

        <div className="space-y-5">
          <Card>
            <CardBody>
              <SectionTitle title="Sorotan resmi" sub="Dari MAGMA (verbatim)" />
              {highlights.isLoading ? <Loading /> : highlights.isError ? <ErrorBox error={highlights.error} /> : (
                <div className="space-y-3">
                  {highlights.data?.data?.gerakan_tanah ? (
                    <a className="block rounded-xl border border-line bg-[#FCFCFA] p-4 hover:border-[#E6D6D3]" href={highlights.data.data.gerakan_tanah.url} target="_blank" rel="noreferrer">
                      <div className="text-[11px] font-bold tracking-[.1em] text-primary">GERAKAN TANAH</div>
                      <div className="mt-1 font-semibold text-ink">{highlights.data.data.gerakan_tanah.lokasi}</div>
                      <div className="mt-1 text-xs text-muted">{formatWib(highlights.data.data.gerakan_tanah.date)} · {highlights.data.data.gerakan_tanah.zone}</div>
                    </a>
                  ) : null}
                  {highlights.data?.data?.gempa_bumi ? (
                    <a className="block rounded-xl border border-line bg-[#FCFCFA] p-4 hover:border-[#E6D6D3]" href={highlights.data.data.gempa_bumi.url} target="_blank" rel="noreferrer">
                      <div className="text-[11px] font-bold tracking-[.1em] text-primary">GEMPA BUMI</div>
                      <div className="mt-1 font-semibold text-ink">{highlights.data.data.gempa_bumi.lokasi}</div>
                      <div className="mt-1 text-xs text-muted">{formatWib(highlights.data.data.gempa_bumi.date)} · {highlights.data.data.gempa_bumi.zone}</div>
                    </a>
                  ) : null}
                  {!highlights.data?.data?.gerakan_tanah && !highlights.data?.data?.gempa_bumi && <div className="text-sm text-muted">Belum ada sorotan.</div>}
                </div>
              )}
            </CardBody>
          </Card>
          <Card>
            <CardBody>
              <SectionTitle title="Status sistem" sub="Gateway backend (read-only)" />
              <div className="space-y-2 text-sm">
                <Row k="API" v={h?.ok ? "Online" : (health.isLoading ? "Memuat…" : "Tidak terjangkau")} ok={!!h?.ok} />
                <Row k="Sumber" v={h?.source || "MAGMA PVMBG"} />
                {(() => { const m = String((status.data?.data as any)?.mode || meta?.mode || ""); return m && m !== "live" ? <Row k="Mode" v={m} /> : null; })()}
                <Row k="Kredensial server" v={h?.auth?.hasCredentials ? "Ada (server-side)" : "Belum ada"} />
              </div>
              <p className="mt-3 text-[11px] leading-5 text-muted">API key MAGMA dipakai di server (`backend/.env`), bukan di browser. Peta basemap OSM tidak butuh API key.</p>
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
}

function Kpi({ icon, label, value, tone, bg }: { icon: any; label: string; value: any; tone?: string; bg?: string }) {
  return (
    <div className="rounded-2xl border border-line bg-white p-5 shadow-[0_1px_2px_rgba(31,26,23,.04)]">
      <div className={`grid h-10 w-10 place-items-center rounded-xl ${bg || "bg-primary-soft"} ${tone || "text-primary"}`}>{icon}</div>
      <div className={`mt-4 text-3xl font-extrabold tracking-tight ${tone || "text-ink"}`}>{value}</div>
      <div className="mt-1 text-sm text-muted">{label}</div>
    </div>
  );
}
function Row({k,v,ok}:{k:string;v:string;ok?:boolean}) {
  return <div className="flex items-center justify-between gap-3 border-b border-[#F2EFEE] py-2 last:border-0"><span className="text-muted">{k}</span><span className={`font-medium ${ok ? "text-normal" : "text-ink"}`}>{v}</span></div>;
}
