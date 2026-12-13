import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import { api, fotoProxy } from "../lib/api";
import { levelColor, levelName, numberOrDash } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, LevelBadge, Loading, PageHeader, Card, CardBody } from "../components/ui";

const TABS = [
  { id: "all", label: "Semua", level: null },
  { id: "4", label: "Awas", level: 4 },
  { id: "3", label: "Siaga", level: 3 },
  { id: "2", label: "Waspada", level: 2 },
  { id: "1", label: "Normal", level: 1 },
] as const;

function volcanoPhoto(item: any): string | null {
  const r = item?.laporan_terakhir || item?.laporanTerakhir || {};
  const foto = r?.visual?.foto || r?.foto || item?.foto;
  if (typeof foto !== "string") return null;
  return fotoProxy(foto);
}

export function Volcanoes() {
  const { data, isLoading, isError, error } = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const varLatest = useQuery({ queryKey: ["var-latest"], queryFn: api.varLatest, staleTime: 300_000 });
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState<string>("all");

  const all: any[] = (data?.data as any)?.volcanoes ?? (data?.data as any)?.gunung ?? [];
  const photoByCode = useMemo(() => {
    const raw: any = varLatest.data?.data;
    const list: any[] = Array.isArray(raw) ? raw : (raw?.data ?? []);
    const map = new Map<string, string>();
    for (const it of list) {
      const code = it?.gunung_api?.code || it?.gunung_api?.kode;
      const foto = volcanoPhoto(it);
      if (code && foto && !map.has(code)) map.set(code, foto);
    }
    return map;
  }, [varLatest.data]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return all.filter((v: any) => {
      const lvl = Number(v.level ?? v.level_numerik ?? 0);
      if (tab !== "all" && lvl !== Number(tab)) return false;
      if (!term) return true;
      return [v.name, v.nama, v.province, v.provinsi, v.kabupaten, v.statusText, v.status, v.code]
        .filter(Boolean).some((x) => String(x).toLowerCase().includes(term));
    })
      // Level tertinggi (Awas, Siaga, Waspada) tampil dulu; dalam satu level urut nama.
      .sort((a: any, b: any) =>
        Number(b.level ?? b.level_numerik ?? 0) - Number(a.level ?? a.level_numerik ?? 0)
        || String(a.name || a.nama || "").localeCompare(String(b.name || b.nama || ""), "id"));
  }, [all, search, tab]);

  const counts = (lvl: number | null) => lvl == null ? all.length : all.filter((v: any) => Number(v.level ?? v.level_numerik ?? 0) === lvl).length;

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Status resmi" title="Gunung Api Terpantau" description="Daftar gunung api aktif beserta tingkat aktivitas, ditampilkan apa adanya dari MAGMA PVMBG." />
      {data ? <StaleBanner meta={data.meta as any} /> : null}
      {data ? <DataMeta meta={data.meta as any} /> : null}

      <Card>
        <CardBody className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {TABS.map((t) => (
              <button key={t.id} onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${tab === t.id ? "bg-primary text-white shadow-[0_6px_16px_rgba(16,38,62,.18)]" : "bg-surface-dim text-muted hover:bg-[#EFF3F8] hover:text-ink border border-transparent"}`}>
                {t.level != null ? <span className="h-2 w-2 rounded-full" style={{ background: tab === t.id ? "#fff" : levelColor(t.level) }} /> : null}
                {t.label}
                <span className={`rounded-full px-1.5 py-0.5 text-[10px] ${tab === t.id ? "bg-white/20 text-white" : "bg-white text-muted"}`}>{counts(t.level)}</span>
              </button>
            ))}
          </div>
          <label className="relative block">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
            <input className="w-full rounded-xl border border-line bg-white py-2.5 pl-10 pr-3 text-sm" placeholder="Cari gunung, provinsi, kabupaten, atau status…" value={search} onChange={(e) => setSearch(e.target.value)} />
          </label>
        </CardBody>
      </Card>

      {isLoading ? <Loading /> : isError ? <ErrorBox error={error} /> : filtered.length === 0 ? (
        <Empty>{all.length === 0 ? "Data gunung belum tersedia. Coba muat ulang." : "Tidak ada gunung api yang cocok dengan filter."}</Empty>
      ) : (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((v: any) => {
            const lvl = v.level ?? v.level_numerik;
            const foto = photoByCode.get(v.code);
            return (
              <Link key={v.code} to={`/app/gunung/${v.code}`} className="group flex items-center gap-4 rounded-2xl border border-line bg-white p-3 shadow-[0_1px_2px_rgba(16,38,62,.04)] transition hover:border-[#C4CFDC] hover:bg-[#F5F8FB]">
                <div className="relative h-20 w-24 shrink-0 overflow-hidden rounded-xl border border-line bg-[#ECF0F5]">
                  <img
                    src={foto || `${import.meta.env.BASE_URL}volcano-fallback.svg`}
                    alt={`Gunung ${v.name || v.nama || v.code}`}
                    className="h-full w-full object-cover"
                    loading="lazy"
                    onError={(e) => { const img = e.currentTarget as HTMLImageElement; const fb = `${import.meta.env.BASE_URL}volcano-fallback.svg`; if (img.src !== fb) img.src = fb; }}
                  />
                  <span className="absolute left-1.5 top-1.5 h-2.5 w-2.5 rounded-full border border-white" style={{ background: levelColor(lvl) }} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <div className="truncate text-base font-bold text-ink">{v.name || v.nama || v.code}</div>
                    <span className="font-mono text-[10px] text-muted">{v.code}</span>
                  </div>
                  <div className="mt-1 text-xs leading-5 text-muted">
                    {[v.province || v.provinsi, v.kabupaten].filter(Boolean).join(" · ") || "Lokasi belum tersedia"}
                    {(v.elevation || v.elevasi) ? ` · ${numberOrDash(v.elevation || v.elevasi)} mdpl` : ""}
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <LevelBadge volcano={{ ...v, level: lvl, levelNumeric: v.levelNumeric ?? v.level_numerik, statusText: v.statusText || v.status || levelName(lvl) }} />
                    <span className="text-[11px] text-muted">{String(v.statusDate || v.status_tanggal || v.tanggal || "").slice(0, 10) || "Tanggal belum ada"}</span>
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      )}
      {!isLoading && !isError ? <div className="text-xs text-muted">Menampilkan {filtered.length} dari {all.length} gunung.</div> : null}
    </div>
  );
}
