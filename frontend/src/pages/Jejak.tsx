import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { GitCompareArrows, History, FileText, Activity } from "lucide-react";
import { api } from "../lib/api";
import { formatWib, isoDateDaysAgo, isoDateToday, levelName } from "../lib/format";
import { DataMeta, DerivedNote, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, PageHeader, Card, CardBody, SectionTitle, LevelPill, Badge } from "../components/ui";

type Tab = "ringkasan" | "linimasa" | "verbatim";

export function Jejak() {
  const [params, setParams] = useSearchParams();
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });

  const [code, setCode] = useState(params.get("code") || "");
  const [startDate, setStartDate] = useState(isoDateDaysAgo(30));
  const [endDate, setEndDate] = useState(isoDateDaysAgo(1));
  const [maxPages, setMaxPages] = useState(3);
  const [tab, setTab] = useState<Tab>("ringkasan");

  const volcanoes: any[] = (status.data?.data as any)?.volcanoes ?? (status.data?.data as any)?.gunung ?? [];

  useEffect(() => {
    if (code || volcanoes.length === 0) return;
    const fromQuery = params.get("code");
    const byQuery = fromQuery ? volcanoes.find((v: any) => v.code === fromQuery) : null;
    const picked = byQuery || volcanoes.find((v: any) => Number(v.level ?? v.level_numerik ?? 0) >= 2) || volcanoes[0];
    if (picked?.code) {
      setCode(picked.code);
      setParams((p) => { const n = new URLSearchParams(p); n.set("code", picked.code); return n; }, { replace: true });
    }
  }, [code, volcanoes, params, setParams]);

  const jejak = useQuery({
    queryKey: ["jejak", code, startDate, endDate, maxPages],
    queryFn: () => api.jejak(code, startDate, endDate, maxPages),
    enabled: Boolean(code),
  });

  const selected = volcanoes.find((v: any) => v.code === code);
  const payload: any = (jejak.data as any)?.data ?? {};
  const versions: any[] = Array.isArray(payload.versions) ? payload.versions : [];
  const summary: any = payload.summary ?? {};
  const range: any = payload.range ?? {};
  const changed = versions.filter((v) => v?.diff?.changed);

  const topMentions = useMemo(() => {
    const counts = new Map<string, number>();
    for (const v of versions) {
      const m = v?.fields?.mentions || {};
      for (const [k, val] of Object.entries(m)) {
        const n = Number(val || 0);
        if (n > 0) counts.set(k, (counts.get(k) || 0) + n);
      }
    }
    return Array.from(counts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 6);
  }, [versions]);

  const onPickCode = (next: string) => {
    setCode(next);
    setParams((p) => { const n = new URLSearchParams(p); if (next) n.set("code", next); else n.delete("code"); return n; }, { replace: true });
  };

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Informasi turunan Lensa"
        title="Jejak Rekomendasi"
        description="Lacak perubahan teks rekomendasi VAR antarwaktu. Versi, ekstraksi, dan diff adalah informasi turunan Lensa Tidak tersedia bukan informasi resmi PVMBG."
      />

      <Card>
        <CardBody className="space-y-4">
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
            <label className="block xl:col-span-2">
              <div className="mb-1 text-xs font-semibold text-muted">Gunung api</div>
              <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => onPickCode(e.target.value)}>
                <option value="">{status.isLoading ? "Memuat daftar gunung…" : "Pilih gunung api…"}</option>
                {volcanoes.map((v: any) => (
                  <option key={v.code} value={v.code}>{v.name || v.nama || v.code} Tidak tersedia {v.statusText || v.status || levelName(v.level ?? v.level_numerik)}</option>
                ))}
              </select>
            </label>
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Dari tanggal</div>
              <input type="date" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={startDate} max={endDate} onChange={(e) => setStartDate(e.target.value)} />
            </label>
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Sampai tanggal</div>
              <input type="date" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={endDate} min={startDate} max={isoDateToday()} onChange={(e) => setEndDate(e.target.value)} />
            </label>
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Halaman laporan</div>
              <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={maxPages} onChange={(e) => setMaxPages(Number(e.target.value))}>
                {[1, 2, 3, 4, 5].map((v) => <option key={v} value={v}>{v} × 15 laporan</option>)}
              </select>
            </label>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            {selected ? <><LevelPill level={selected.level ?? selected.level_numerik} text={selected.statusText || selected.status} /><span className="text-muted">Status saat ini (verbatim): <span className="font-semibold text-ink">{selected.statusText || selected.status || "Tidak tersedia"}</span></span></> : <span className="text-muted">Pilih gunung untuk melihat jejak rekomendasi.</span>}
            {status.isError ? <span className="text-awas">Gagal memuat daftar gunung: {(status.error as Error)?.message}</span> : null}
          </div>
        </CardBody>
      </Card>

      {!code ? (
        <Empty>Pilih gunung api untuk melihat jejak rekomendasi.</Empty>
      ) : jejak.isLoading ? (
        <Loading label="Mengambil laporan dan menyusun jejak…" />
      ) : jejak.isError ? (
        <ErrorBox error={jejak.error} />
      ) : jejak.data ? (
        <div className="space-y-4">
          {(jejak.data as any).meta ? <StaleBanner meta={(jejak.data as any).meta} /> : null}
          {(jejak.data as any).meta ? <DataMeta meta={(jejak.data as any).meta} /> : null}

          <div className="flex flex-wrap items-center gap-2">
            <DerivedNote label={payload.label || "Informasi turunan Lensa"} />
            <Badge tone="neutral">{summary.total ?? versions.length} versi</Badge>
            <Badge tone={Number(summary.changedVersions ?? changed.length) > 0 ? "amber" : "green"}>{summary.changedVersions ?? changed.length} perubahan</Badge>
            <Badge tone="neutral">{range.startDate || startDate} → {range.endDate || endDate}</Badge>
          </div>

          <div className="flex flex-wrap gap-2 rounded-2xl border border-line bg-white p-2 shadow-[0_1px_2px_rgba(31,26,23,.04)]">
            {([
              ["ringkasan", "Ringkasan", Activity],
              ["linimasa", "Linimasa Perubahan", History],
              ["verbatim", "Teks Verbatim", FileText],
            ] as const).map(([id, label, Icon]) => (
              <button key={id} onClick={() => setTab(id)} className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab === id ? "bg-primary text-white shadow-[0_6px_16px_rgba(216,58,47,.2)]" : "text-muted hover:bg-[#FFF7F6] hover:text-ink"}`}>
                <Icon className="h-4 w-4" />{label}
              </button>
            ))}
          </div>

          {versions.length === 0 ? (
            <Empty>Tidak ada laporan dengan rekomendasi pada rentang ini. Coba perpanjang rentang tanggal atau tambah jumlah halaman.</Empty>
          ) : tab === "ringkasan" ? (
            <div className="grid gap-5 xl:grid-cols-3">
              <Card className="xl:col-span-2">
                <CardBody>
                  <SectionTitle title="Ringkasan jejak" sub={`Gunung ${selected?.name || selected?.nama || code} · ${range.startDate || startDate} s.d. ${range.endDate || endDate}`} />
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <Metric label="Total versi" value={summary.total ?? versions.length} />
                    <Metric label="Versi berubah" value={summary.changedVersions ?? changed.length} tone={Number(summary.changedVersions ?? changed.length) > 0 ? "text-waspada" : "text-normal"} />
                    <Metric label="Noticenumber terbaru" value={summary.latestNoticenumber || versions[0]?.noticenumber || "Tidak tersedia"} mono />
                    <Metric label="Tanggal terbaru" value={formatWib(summary.latestTanggal || versions[0]?.tanggal)} />
                  </div>
                  <div className="mt-5 rounded-xl border border-[#F0DEDB] bg-[#FFF9F8] p-4">
                    <div className="flex items-center gap-2 text-sm font-semibold text-primary"><GitCompareArrows className="h-4 w-4" />Intisari perubahan</div>
                    <p className="mt-2 text-sm leading-6 text-muted">
                      {Number(summary.changedVersions ?? changed.length) > 0
                        ? `Ditemukan ${summary.changedVersions ?? changed.length} perubahan teks rekomendasi pada rentang ini. Buka tab Linimasa untuk melihat kalimat yang ditambah/dihapus (turunan Lensa).`
                        : "Tidak ada perubahan teks rekomendasi terdeteksi pada rentang ini (teks konsisten antar versi)."}
                    </p>
                  </div>
                </CardBody>
              </Card>
              <Card>
                <CardBody>
                  <SectionTitle title="Ekstraksi kata kunci" sub="Turunan dari teks rekomendasi" />
                  {topMentions.length > 0 ? (
                    <div className="space-y-2">
                      {topMentions.map(([k, n]) => (
                        <div key={k} className="flex items-center justify-between rounded-lg bg-surface-dim px-3 py-2 text-sm">
                          <span className="text-muted capitalize">{k}</span>
                          <span className="font-semibold text-ink">{n}x sebut</span>
                        </div>
                      ))}
                    </div>
                  ) : <div className="text-sm text-muted">Tidak ada kata kunci terdeteksi.</div>}
                  <div className="mt-4 border-t border-line pt-4 text-xs leading-5 text-muted">
                    Radius terdeteksi (contoh terbaru): {versions[0]?.fields?.radiiKm?.length ? versions[0].fields.radiiKm.join(", ") + " km" : "Tidak tersedia"}
                  </div>
                </CardBody>
              </Card>
            </div>
          ) : tab === "linimasa" ? (
            <div className="space-y-3">
              {versions.map((version: any) => (
                <Card key={`${version.noticenumber}-${version.tanggal}`} className={version.isCurrent ? "border-primary/30" : ""}>
                  <CardBody className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-md bg-surface-dim px-2 py-1 font-mono text-xs font-semibold text-ink">{version.noticenumber}</span>
                        <span className="text-sm text-muted">{formatWib(version.tanggal)}</span>
                        {version.isCurrent ? <Badge tone="red">Terbaru</Badge> : null}
                        {version.diff?.changed ? <Badge tone="amber">Berubah</Badge> : <Badge tone="green">Tidak berubah</Badge>}
                      </div>
                      <div className="text-xs font-medium text-muted">Kemiripan {Math.round((version.diff?.similarity ?? 1) * 100)}%</div>
                    </div>
                    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
                      <span>{version.fields?.charLength ?? 0} karakter</span>
                      <span>{version.fields?.sentences ?? 0} kalimat</span>
                      {version.fields?.radiiKm?.length ? <span>Radius: {version.fields.radiiKm.join(", ")} km</span> : null}
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-[#F0EAE8]">
                      <div className="h-full rounded-full bg-primary/70" style={{ width: `${Math.round((version.diff?.similarity ?? 1) * 100)}%` }} />
                    </div>
                    {version.diff?.changed ? (
                      <div className="space-y-2">
                        {(version.diff.addedSentences || []).map((s: string, i: number) => (
                          <div key={`a-${i}`} className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900"><span className="mr-2 font-mono font-bold">+</span>{s}</div>
                        ))}
                        {(version.diff.removedSentences || []).map((s: string, i: number) => (
                          <div key={`r-${i}`} className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-900"><span className="mr-2 font-mono font-bold">−</span>{s}</div>
                        ))}
                      </div>
                    ) : (
                      <div className="text-sm text-muted">Tidak ada perubahan teks dibanding versi sebelumnya.</div>
                    )}
                    <details className="rounded-xl border border-line bg-[#FCFCFA]">
                      <summary className="cursor-pointer px-4 py-3 text-sm font-semibold text-ink">Lihat teks rekomendasi (verbatim)</summary>
                      <div className="border-t border-line px-4 py-4 text-sm leading-7 text-[#3F3A37] whitespace-pre-wrap">{version.rekomendasi || "Tidak tersedia"}</div>
                    </details>
                  </CardBody>
                </Card>
              ))}
            </div>
          ) : (
            <div className="space-y-3">
              {versions.map((version: any) => (
                <Card key={`v-${version.noticenumber}-${version.tanggal}`}>
                  <CardBody className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-surface-dim px-2 py-1 font-mono text-xs font-semibold text-ink">{version.noticenumber}</span>
                      <span className="text-sm text-muted">{formatWib(version.tanggal)}</span>
                      {version.isCurrent ? <Badge tone="red">Terbaru</Badge> : null}
                    </div>
                    <div className="rounded-xl border border-[#F0DEDB] bg-[#FFFCFB] px-4 py-4 text-[15px] leading-8 text-[#2A2523] whitespace-pre-wrap">
                      {version.rekomendasi || "Rekomendasi tidak tersedia."}
                    </div>
                    <div className="text-xs text-muted">Teks ditampilkan apa adanya (verbatim) dari laporan MAGMA/PVMBG.</div>
                  </CardBody>
                </Card>
              ))}
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
}

function Metric({ label, value, tone, mono }: { label: string; value: any; tone?: string; mono?: boolean }) {
  return (
    <div className="rounded-xl border border-line bg-[#FCFCFA] p-4">
      <div className="text-[11px] font-semibold uppercase tracking-[.08em] text-muted">{label}</div>
      <div className={`mt-2 text-lg font-bold text-ink ${tone || ""} ${mono ? "font-mono text-base" : ""}`}>{value ?? "Tidak tersedia"}</div>
    </div>
  );
}
