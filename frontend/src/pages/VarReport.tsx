import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, History } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { DataMeta, DerivedNote, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, Card, CardBody, SectionTitle, Badge } from "../components/ui";

type Tab = "ringkasan" | "visual" | "gempa";

export function VarReport() {
  const { code = "", noticenumber = "" } = useParams();
  const [tab, setTab] = useState<Tab>("ringkasan");
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["var-report", code, noticenumber],
    queryFn: () => api.varReport(code, noticenumber),
    enabled: Boolean(code && noticenumber),
  });

  if (isLoading) return <Loading />;
  if (isError) return <ErrorBox error={error} />;
  if (!data) return <Empty>Laporan tidak ditemukan.</Empty>;

  const payload: any = (data as any).data || {};
  const report = payload.report || payload.laporan || {};
  const volcano = payload.volcano || payload.gunung_api || {};
  const derived = payload.derived || {};
  const url = payload.url;
  const gempaLines = Array.isArray(report.gempa?.deskripsi) ? report.gempa.deskripsi : (report.gempa?.deskripsi ? [report.gempa.deskripsi] : []);
  const name = volcano?.nama || volcano?.name || code;

  return (
    <div className="space-y-5">
      <Link to={`/app/gunung/${code}`} className="inline-flex items-center gap-2 text-sm font-semibold text-muted hover:text-primary"><ArrowLeft className="h-4 w-4" />{name}</Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-2 text-[11px] font-bold tracking-[.16em] text-primary">LAPORAN AKTIVITAS GUNUNG API (VAR)</span>
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-ink">{name}</h1>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge tone="amber">{report.noticenumber || noticenumber}</Badge>
            <Badge tone="neutral">Terbit {formatWib(report.tanggal)}</Badge>
            {report.dibuat_oleh ? <Badge tone="neutral">Oleh {report.dibuat_oleh}</Badge> : null}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#FFF7F6]" to={`/app/jejak?code=${encodeURIComponent(code)}`}><History className="h-4 w-4 text-primary" />Jejak rekomendasi</Link>
          {url ? <a className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#FFF7F6]" href={url} target="_blank" rel="noreferrer"><ExternalLink className="h-4 w-4 text-primary" />Sumber MAGMA</a> : null}
        </div>
      </div>

      {(data as any).meta ? <StaleBanner meta={(data as any).meta} /> : null}
      {(data as any).meta ? <DataMeta meta={(data as any).meta} /> : null}

      <div className="flex flex-wrap gap-2 rounded-2xl border border-line bg-white p-2 shadow-[0_1px_2px_rgba(31,26,23,.04)]">
        {([["ringkasan","Ringkasan"],["visual","Visual & Iklim"],["gempa","Kegempaan"]] as const).map(([id,label]) => (
          <button key={id} onClick={()=>setTab(id)} className={`rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab===id?"bg-primary text-white shadow-[0_6px_16px_rgba(216,58,47,.2)]":"text-muted hover:bg-[#FFF7F6] hover:text-ink"}`}>{label}</button>
        ))}
      </div>

      {tab === "ringkasan" ? (
        <div className="grid gap-5 xl:grid-cols-2">
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Rekomendasi (verbatim)" sub="Teks apa adanya dari laporan MAGMA/PVMBG" />
              <div className="rounded-xl border border-[#F0DEDB] bg-[#FFFCFB] px-5 py-5 text-[15px] leading-8 text-[#2A2523] whitespace-pre-wrap">
                {report.rekomendasi || "Rekomendasi tidak tersedia pada laporan ini."}
              </div>
            </CardBody>
          </Card>
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Ringkasan laporan" sub="Metadata laporan" />
              <dl className="grid grid-cols-[160px_1fr] gap-x-4 gap-y-3 text-sm">
                {[ ["Gunung", name], ["Kode", code], ["Noticenumber", report.noticenumber || noticenumber], ["Tanggal terbit", formatWib(report.tanggal)], ["Dibuat oleh", report.dibuat_oleh || "Tidak tersedia"] ].map(([k,v]) => (
                  <div key={String(k)} className="contents"><dt className="text-muted">{k}</dt><dd className="font-medium text-ink">{String(v || "Tidak tersedia")}</dd></div>
                ))}
              </dl>
              <div className="mt-4 overflow-hidden rounded-xl border border-line bg-[#F7F3F2]">
                <img src={report.visual?.foto || `${import.meta.env.BASE_URL}volcano-fallback.svg`} alt={`Foto pengamatan ${name}`} className="h-48 w-full object-cover" loading="lazy" onError={(e)=>{ const img=e.currentTarget as HTMLImageElement; const fb=`${import.meta.env.BASE_URL}volcano-fallback.svg`; if(img.src!==fb) img.src=fb; }} />
              </div>
              <div className="mt-1 text-[11px] text-muted">Foto pengamatan terbaru (jika tersedia dari sumber MAGMA).</div>
            </CardBody>
          </Card>
        </div>
      ) : tab === "visual" ? (
        <div className="grid gap-5 xl:grid-cols-2">
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Pengamatan visual" sub="Deskripsi dari laporan sumber" />
              <p className="text-sm leading-7 text-[#3F3A37] whitespace-pre-wrap">{report.visual?.deskripsi || "Tidak tersedia"}</p>
              <div className="text-sm text-muted"><span className="font-semibold text-ink">Lainnya: </span>{report.visual?.lainnya || "Tidak tersedia"}</div>
              {report.visual?.foto ? <img src={report.visual.foto} alt={`Foto pengamatan ${name}`} className="rounded-xl border border-line bg-[#F7F3F2]" loading="lazy" onError={(e)=>{ const img=e.currentTarget as HTMLImageElement; const fb=`${import.meta.env.BASE_URL}volcano-fallback.svg`; if(img.src!==fb) img.src=fb; }} /> : <div className="rounded-xl border border-line bg-[#F7F3F2] p-6 text-sm text-muted">Foto pengamatan tidak tersedia.</div>}
            </CardBody>
          </Card>
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Klimatologi" sub="Deskripsi dari laporan sumber" />
              <p className="text-sm leading-7 text-[#3F3A37] whitespace-pre-wrap">{report.klimatologi?.deskripsi || "Tidak tersedia"}</p>
            </CardBody>
          </Card>
        </div>
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Kegempaan (teks asli)" sub="Verbatim dari laporan" />
              <div className="space-y-2">
                {gempaLines.length === 0 ? <span className="text-sm text-muted">Tidak ada catatan gempa.</span> : gempaLines.map((line: string, index: number) => (
                  <p key={index} className="text-sm leading-7 text-[#3F3A37]">• {line}</p>
                ))}
              </div>
            </CardBody>
          </Card>
          <Card>
            <CardBody className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <SectionTitle title="Ekstraksi gempa" sub="Informasi turunan Lensa" />
                <DerivedNote label={derived.label || "Informasi turunan Lensa"} />
              </div>
              {(derived.gempaParsed || []).length === 0 ? (
                <div className="text-sm text-muted">Tidak ada baris gempa terukur yang bisa diekstrak. Teks asli tetap ditampilkan.</div>
              ) : (
                <div className="space-y-3">
                  {(derived.gempaParsed || []).map((gempa: any, index: number) => (
                    <div key={index} className="rounded-xl border border-line bg-[#FCFCFA] p-4">
                      <div className="flex items-center justify-between gap-2">
                        <div className="font-semibold text-ink">{gempa.type}</div>
                        <Badge tone="neutral">{gempa.count}×</Badge>
                      </div>
                      <div className="mt-2 text-sm text-muted">Amplitudo {gempa.amplitudeMm?.[0] ?? "Tidak tersedia"}–{gempa.amplitudeMm?.[1] ?? "Tidak tersedia"} mm{gempa.dominantMm != null ? ` · dominan ${gempa.dominantMm} mm` : ""}</div>
                      <div className="text-sm text-muted">Durasi {gempa.durationSeconds?.[0] ?? "Tidak tersedia"}–{gempa.durationSeconds?.[1] ?? "Tidak tersedia"} detik</div>
                      <div className="mt-2 text-xs leading-5 text-muted">{gempa.raw}</div>
                    </div>
                  ))}
                </div>
              )}
              <div className="border-t border-line pt-3 text-xs text-muted">Panjang teks rekomendasi: {derived.rekomendasiLength ?? "Tidak tersedia"} karakter. Ekstraksi adalah informasi turunan Lensa, bukan informasi resmi PVMBG.</div>
            </CardBody>
          </Card>
        </div>
      )}
    </div>
  );
}
