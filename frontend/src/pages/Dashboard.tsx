import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, Clock, MapPinned, RefreshCw, Search, Radio, ChevronRight, ShieldCheck } from "lucide-react";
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
      <div className="kontur-bg relative overflow-hidden rounded-[32px] bg-hutan text-krem">
        <div className="grid gap-8 px-6 py-8 sm:px-10 sm:py-10 lg:grid-cols-[minmax(0,1fr)_400px] lg:items-center">
          <div>
            <div className="text-sm font-medium text-krem/70">Ringkasan pemantauan</div>
            <h1 className="mt-3 font-display text-[36px] font-extrabold leading-[1.05] tracking-[-0.02em] text-krem sm:text-[52px]">Gunung api &amp; pos pemantauan hari ini</h1>
            <p className="mt-4 max-w-[60ch] text-[16px] leading-[26px] text-krem/80">Status dan rekomendasi ditampilkan apa adanya dari MAGMA PVMBG. Pakai sebagai konteks situasi; untuk peringatan resmi ikuti PVMBG dan BPBD.</p>
            <div className="mt-4 flex flex-wrap gap-2 text-xs">
              <span className="inline-flex items-center gap-2 rounded-full bg-lumut px-3 py-1.5 text-krem/85"><Clock className="h-3.5 w-3.5 text-pakis" />Pembaruan: <span className="font-semibold text-krem">{lastUpdate ? formatWib(String(lastUpdate)) : "Belum tersedia"}</span></span>
              <span className="inline-flex items-center gap-2 rounded-full bg-lumut px-3 py-1.5 text-krem/85"><ShieldCheck className="h-3.5 w-3.5 text-pakis" />Sumber: MAGMA PVMBG</span>
              {(() => { const m = String((status.data?.data as any)?.mode || meta?.mode || h?.status?.mode || ""); return m && m !== "live" ? <span className="inline-flex items-center gap-2 rounded-full bg-lumut px-3 py-1.5 text-krem/85"><Radio className="h-3.5 w-3.5 text-pakis" />Mode: <span className="font-semibold text-krem">{m}</span></span> : null; })()}
            </div>
            <div className="mt-7 flex flex-wrap items-center gap-2">
              <Link to="/app/jejak" className="pill-btn gelap">Apa yang berubah <ArrowRight className="h-4 w-4" /></Link>
              <Link to="/app/peta" className="pill-btn kedua text-krem"><MapPinned className="h-4 w-4" />Cek lokasi</Link>
              <button onClick={()=>{status.refetch(); stats.refetch(); highlights.refetch(); health.refetch(); varLatest.refetch();}} className="pill-btn kedua text-krem"><RefreshCw className="h-4 w-4" />Muat ulang</button>
            </div>
          </div>

          {/* Kartu status melayang */}
          <div className="rounded-[32px] bg-kertas p-6 text-hutan shadow-melayang">
            <div className="flex items-baseline justify-between gap-3">
              <div className="text-[14px] font-medium text-batu">Status dari MAGMA</div>
              <div className="text-[13px] text-batu">{lastUpdate ? formatWib(String(lastUpdate)) + " WIB" : ""}</div>
            </div>
            <div className="mt-1 flex items-baseline gap-2">
              <span className="font-display text-[48px] font-extrabold leading-none tracking-[-0.02em]">{status.isLoading ? "…" : (volcanoes.length || 0)}</span>
              <span className="text-[15px] text-batu">gunung api terpantau</span>
            </div>
            <ul className="mt-5 space-y-3">
              {counts.map((c) => {
                const total = Math.max(1, volcanoes.length);
                return (
                  <li key={c.level}>
                    <div className="flex items-center justify-between text-[14px]">
                      <LevelPill level={c.level} text={`Level ${["", "I", "II", "III", "IV"][c.level]} (${c.name})`} />
                      <span className="font-display text-[20px] font-bold">{status.isLoading ? "…" : c.count}</span>
                    </div>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-embun">
                      <div className="h-full rounded-full" style={{ width: `${(c.count / total) * 100}%`, background: levelColor(c.level) }} />
                    </div>
                  </li>
                );
              })}
            </ul>
            <div className="mt-5 flex items-center justify-between border-t border-garis pt-4 text-[14px]">
              <span className="text-batu">Laporan VAR tercatat</span>
              <span className="font-semibold">{stats.data?.data?.var ?? (stats.isLoading ? "…" : "Belum ada")}</span>
            </div>
          </div>
        </div>
      </div>

      {meta ? <StaleBanner meta={meta} /> : null}
      {meta ? <DataMeta meta={meta} /> : null}
      {status.isError ? <ErrorBox error={status.error} /> : null}

      {needAttention.length > 0 ? (
        <Card>
          <CardBody>
            <SectionTitle title="Gunung api di atas Level I" sub="Diurutkan dari status resmi tertinggi (data MAGMA)" right={<Link className="text-sm font-semibold text-primary hover:underline" to="/app/gunung">Lihat semua gunung</Link>} />
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
              {needAttention.slice(0, 4).map((v:any) => {
                const code = v.code || v.kode;
                const photo = photoByCode[code];
                return (
                  <Link key={code} to={`/app/gunung/${code}`} className="group overflow-hidden rounded-2xl border border-line bg-[#F7F9F4] hover:border-[#C3CEC0] hover:shadow-sm transition">
                    <div className="h-36 bg-[#EEF2EA]">
                      <img src={photo || `${import.meta.env.BASE_URL}volcano-fallback.svg`} alt={v.name || v.nama || code} className="h-full w-full object-cover bg-[#EEF2EA]" loading="lazy" onError={(e)=>{ const img=e.currentTarget as HTMLImageElement; const fb=`${import.meta.env.BASE_URL}volcano-fallback.svg`; if(img.src!==fb) img.src=fb; }} />
                    </div>
                    <div className="p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-[10px] font-bold tracking-normal text-muted">{code}</div>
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
            sub="Pos pantau gunung MAGMA + rumah sakit, puskesmas, pos, kantor desa, dan titik kumpul. Data fasilitas dari OpenStreetMap, mungkin tidak lengkap; titik kumpul belum tentu ditetapkan BPBD."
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
                style={{ borderColor: facilityVisibility[category] ? FACILITY_META[category].color : "#D5DDD3" }}
              >
                <span className="h-2 w-2 rounded-full" style={{ background: FACILITY_META[category].color, opacity: facilityVisibility[category] ? 1 : 0.35 }} />
                {FACILITY_META[category].label} ({facilityCounts[category]})
              </button>
            ))}
            {facilitiesQ.isLoading ? <span className="text-[11px] text-muted">Memuat fasilitas…</span> : null}
            {facilitiesQ.isError ? <span className="text-[11px] text-[#1F5A44]">Fasilitas gagal dimuat.</span> : null}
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
                <input value={q} onChange={(e)=>setQ(e.target.value)} placeholder="Cari gunung / kode / provinsi / kabupaten..." className="w-full rounded-xl border border-line bg-white py-2.5 pl-9 pr-3 text-sm outline-none focus:border-[#C3CEC0] focus:ring-4 focus:ring-primary-soft" />
              </div>
              <div className="flex flex-wrap gap-2">
                {(["all",4,3,2,1] as const).map((lvl) => (
                  <button key={String(lvl)} onClick={()=>setLevelFilter(lvl)} className={`rounded-full px-3 py-1.5 text-xs font-semibold border transition ${levelFilter===lvl ? "bg-primary text-white border-primary" : "bg-white text-muted border-line hover:border-[#C3CEC0]"}`}>
                    {lvl === "all" ? "Semua" : levelName(lvl)}
                  </button>
                ))}
              </div>
            </div>
            {status.isLoading ? <Loading /> : (
              <div className="overflow-auto max-h-[420px]">
                <table className="w-full text-sm">
                  <thead className="sticky top-0 bg-white"><tr className="border-b border-line text-left text-[11px] font-bold tracking-normal text-muted">
                    <th className="py-3 pr-3">Pos / Gunung</th><th className="py-3 pr-3">Wilayah</th><th className="py-3 pr-3">Level</th><th className="py-3 pr-3">Pembaruan</th><th className="py-3">Aksi</th>
                  </tr></thead>
                  <tbody>
                    {monitoringPosts.slice(0, 60).map((v:any) => {
                      const code = v.code || v.kode;
                      const name = v.name || v.nama || code;
                      return (
                        <tr key={code} className="border-b border-[#EEF2EA] hover:bg-[#F7F9F4]">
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
                    <div key={`${code}-${notice || idx}`} className="flex gap-3 rounded-xl border border-line bg-[#F7F9F4] p-3">
                      <div className="h-20 w-24 shrink-0 overflow-hidden rounded-lg bg-[#EEF2EA] border border-line">
                        <img src={foto || `${import.meta.env.BASE_URL}volcano-fallback.svg`} alt={name} className="h-full w-full object-cover bg-[#EEF2EA]" loading="lazy" onError={(e)=>{ const img=e.currentTarget as HTMLImageElement; const fb=`${import.meta.env.BASE_URL}volcano-fallback.svg`; if(img.src!==fb) img.src=fb; }} />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] font-bold tracking-normal text-muted">{code}</span>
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
                    <a className="block rounded-xl border border-line bg-[#F7F9F4] p-4 hover:border-[#C3CEC0]" href={highlights.data.data.gerakan_tanah.url} target="_blank" rel="noreferrer">
                      <div className="text-[11px] font-bold tracking-normal text-primary">Gerakan tanah</div>
                      <div className="mt-1 font-semibold text-ink">{highlights.data.data.gerakan_tanah.lokasi}</div>
                      <div className="mt-1 text-xs text-muted">{formatWib(highlights.data.data.gerakan_tanah.date)} · {highlights.data.data.gerakan_tanah.zone}</div>
                    </a>
                  ) : null}
                  {highlights.data?.data?.gempa_bumi ? (
                    <a className="block rounded-xl border border-line bg-[#F7F9F4] p-4 hover:border-[#C3CEC0]" href={highlights.data.data.gempa_bumi.url} target="_blank" rel="noreferrer">
                      <div className="text-[11px] font-bold tracking-normal text-primary">Gempa bumi</div>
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

function Row({k,v,ok}:{k:string;v:string;ok?:boolean}) {
  return <div className="flex items-center justify-between gap-3 border-b border-[#EEF2EA] py-2 last:border-0"><span className="text-muted">{k}</span><span className={`font-medium ${ok ? "text-normal" : "text-ink"}`}>{v}</span></div>;
}
