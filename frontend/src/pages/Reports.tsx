import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, FileText, Search } from "lucide-react";
import { api, fotoProxy } from "../lib/api";
import { formatWib, levelName, snippet } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Badge, Card, CardBody, Empty, ErrorBox, LevelPill, Loading, PageHeader } from "../components/ui";
import type { VarItem } from "../types";

type LevelFilter = "all" | 4 | 3 | 2 | 1;

export function Reports() {
  const { data, isLoading, isError, error } = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest });
  const [search, setSearch] = useState("");
  const [level, setLevel] = useState<LevelFilter>("all");

  const reports = useMemo(() => {
    const raw: any = data?.data;
    const list: VarItem[] = (Array.isArray(raw) ? raw : (raw?.data ?? [])).filter((item: any) => item?.laporan_terakhir?.noticenumber || item?.laporanTerakhir?.noticenumber);
    const term = search.trim().toLowerCase();
    const filtered = list.filter((item: any) => {
      const status = Number(item.gunung_api?.status ?? 0);
      if (level !== "all" && status !== level) return false;
      if (!term) return true;
      return [item.gunung_api?.nama, item.gunung_api?.name, item.laporan_terakhir?.rekomendasi, item.laporan_terakhir?.noticenumber]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(term));
    });
    return filtered.sort((a: any, b: any) => {
      const dateA = String(a.laporan_terakhir?.tanggal || "");
      const dateB = String(b.laporan_terakhir?.tanggal || "");
      const noticeA = String(a.laporan_terakhir?.noticenumber || "");
      const noticeB = String(b.laporan_terakhir?.noticenumber || "");
      return `${dateB}${noticeB}`.localeCompare(`${dateA}${noticeA}`);
    });
  }, [data, search, level]);

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Laporan harian" title="Laporan Aktivitas Terbaru" description="Laporan harian terakhir tiap gunung api dari PVMBG. Teks rekomendasi tampil apa adanya." />
      {data ? <StaleBanner meta={data.meta as any} /> : null}
      {data ? <DataMeta meta={data.meta as any} /> : null}

      <Card>
        <CardBody className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 text-xs font-bold tracking-normal text-muted">Filter level</span>
            {(["all", 4, 3, 2, 1] as const).map((lvl) => (
              <button key={String(lvl)} onClick={() => setLevel(lvl)} className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${level === lvl ? "border-primary bg-primary text-white" : "border-line bg-white text-muted hover:border-[#C4CFDC]"}`}>
                {lvl === "all" ? "Semua" : levelName(lvl)}
              </button>
            ))}
            <div className="relative ml-auto w-full sm:w-80">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
              <input className="w-full rounded-xl border border-line bg-white py-2.5 pl-10 pr-3 text-sm" placeholder="Cari gunung atau isi rekomendasi…" value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
          </div>
          <div className="text-xs text-muted">Menampilkan {reports.length} laporan terbaru{level === "all" ? "" : ` level ${levelName(level)}`}.</div>
        </CardBody>
      </Card>

      {isLoading ? <Loading /> : isError ? <ErrorBox error={error} /> : reports.length === 0 ? (
        <Empty>Tidak ada laporan yang cocok.</Empty>
      ) : (
        <div className="grid gap-3">
          {reports.map((item: any) => {
            const report = item.laporan_terakhir || item.laporanTerakhir || {};
            const volcano = item.gunung_api || item.gunungApi || {};
            const code = volcano.code || volcano.kode;
            const notice = report.noticenumber || report.notice_number;
            const foto = fotoProxy(report.visual?.foto);
            const status = Number(volcano.status ?? volcano.level ?? 0) || null;
            return (
              <Link key={`${code}-${notice}`} to={`/app/laporan/${code}/${notice}`} className="group flex gap-4 rounded-2xl border border-line bg-white p-4 shadow-[0_1px_2px_rgba(16,38,62,.04)] transition hover:border-[#C4CFDC] hover:bg-[#F5F8FB]">
                <div className="hidden h-24 w-32 shrink-0 overflow-hidden rounded-xl border border-line bg-[#ECF0F5] sm:block">
                  <img src={foto || `${import.meta.env.BASE_URL}volcano-fallback.svg`} alt={`Gunung ${volcano.nama || volcano.name || code}`} className="h-full w-full object-cover" loading="lazy" onError={(e) => { const img = e.currentTarget as HTMLImageElement; const fb = `${import.meta.env.BASE_URL}volcano-fallback.svg`; if (img.src !== fb) img.src = fb; }} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-base font-bold text-ink group-hover:text-primary">{volcano.nama || volcano.name || code}</span>
                        <Badge tone="amber">Laporan harian</Badge>
                        {status ? <LevelPill level={status} text={levelName(status)} /> : null}
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                        <span className="font-mono">{notice}</span>
                        <span>·</span>
                        <span>{formatWib(report.tanggal)}</span>
                        {report.dibuat_oleh ? <><span>·</span><span>{report.dibuat_oleh}</span></> : null}
                      </div>
                    </div>
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-primary">Buka detail <ArrowRight className="h-3.5 w-3.5" /></span>
                  </div>
                  <p className="mt-2 text-sm leading-7 text-muted">{snippet(report.rekomendasi, 300) || "Rekomendasi tidak tersedia pada laporan ini."}</p>
                  <div className="mt-2 inline-flex items-center gap-1.5 text-[11px] text-muted"><FileText className="h-3.5 w-3.5" />Teks rekomendasi asli dari PVMBG</div>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}