import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { GitCompareArrows, History, FileText, Activity, ArrowUpRight, ArrowRight, Printer, Rss } from "lucide-react";
import { api, API_BASE } from "../lib/api";
import { ZonaTitik } from "../components/ZonaTitik";
import { formatDate, formatWib, isoDateDaysAgo, isoDateToday } from "../lib/format";
import { DataMeta, DerivedNote, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, PageHeader, Card, CardBody, SectionTitle, LevelPill, Badge, Kutipan, LabelTurunan } from "../components/ui";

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
        eyebrow={`Apa yang berubah${selected ? ` / ${selected.name}` : ""}`}
        title={selected ? `Gunung ${selected.name}.` : "Apa yang Berubah?"}
        lensa={code || undefined}
        description={selected
          ? <>Status dari MAGMA{selected.statusDate ? `, berlaku sejak ${formatDate(selected.statusDate)}` : ""}. Di bawah ini: teks rekomendasi PVMBG yang berlaku, kalimat yang berubah dari versi sebelumnya, dan zona resmi di sekitar gunung.</>
          : "Riwayat teks rekomendasi PVMBG untuk satu gunung api: versi, kalimat yang berubah, dan zona resmi."}
        actions={selected ? <>
          <span className="rounded-full bg-kartu p-1 shadow-[var(--shadow-lembut)]"><LevelPill level={selected.level} text={selected.statusText} /></span>
          <a href="https://magma.esdm.go.id" target="_blank" rel="noreferrer" className="btn-kedua !pr-2">Lihat di MAGMA <span className="btn-panah !h-9 !w-9"><ArrowUpRight className="h-4 w-4" /></span></a>
        </> : null}
      />

      <Card>
        <CardBody className="space-y-4">
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
            <label className="block xl:col-span-2">
              <div className="mb-1 text-xs font-semibold text-muted">Gunung api</div>
              <select className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={code} onChange={(e) => onPickCode(e.target.value)}>
                <option value="">{status.isLoading ? "Memuat daftar gunung…" : "Pilih gunung api…"}</option>
                {volcanoes.map((v: any) => (
                  <option key={v.code} value={v.code}>{v.name || v.nama || v.code}{v.statusText ? ` · ${v.statusText}` : ""}</option>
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
            {selected ? null : <span className="text-muted">Pilih gunung untuk melihat jejak rekomendasi.</span>}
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

          {versions[0] ? (
            <section className="panel">
              <span className="eyebrow">Rekomendasi yang berlaku</span>
              <h2 className="judul-panel mt-2">Yang Diminta PVMBG Saat Ini.</h2>
              <div className="mt-6 grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
                <Kutipan besar atribut={`Teks asli PVMBG · Laporan ${formatWib(versions[0].tanggal)} WIB · ${versions[0].noticenumber}`}>
                  {versions[0].rekomendasi || "Rekomendasi tidak tersedia."}
                </Kutipan>
                <div className="kartu h-fit p-6">
                  <LabelTurunan />
                  <h3 className="mt-4 text-[18px] font-bold text-tinta">Ringkasan Isi</h3>
                  <dl className="mt-3 space-y-2 text-[14px]">
                    {versions[0]?.fields?.radiiKm?.length ? <div className="flex justify-between gap-3"><dt className="text-batu">Radius yang terbaca</dt><dd className="text-right font-semibold">{versions[0].fields.radiiKm.join(", ")} km</dd></div> : null}
                    {Object.entries(versions[0]?.fields?.mentions || {}).filter(([, n]) => Number(n) > 0).map(([k, n]) => (
                      <div key={k} className="flex justify-between gap-3"><dt className="capitalize text-batu">Menyebut “{k}”</dt><dd className="font-semibold">{String(n)}×</dd></div>
                    ))}
                  </dl>
                  <p className="mt-4 text-[13px] leading-[20px] text-batu">Dibaca otomatis dari teks di sebelahnya, hanya untuk versi yang berlaku. Ini bukan daftar lengkap jarak dan arah. Selalu rujuk teks asli.</p>
                  <Link to={`/app/laporan/${code}/${versions[0].noticenumber}`} className="btn-semua mt-5">Baca Laporan Lengkap <ArrowRight className="h-4 w-4" /></Link>
                </div>
              </div>
            </section>
          ) : null}

          <section className="panel space-y-5">
          <div>
            <span className="eyebrow">Riwayat versi</span>
            <h2 className="judul-panel mt-2">Apa yang Berubah?</h2>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <DerivedNote label={payload.label || "Informasi turunan Lensa"} />
            <Badge tone="neutral">{summary.total ?? versions.length} versi</Badge>
            <Badge tone={Number(summary.changedVersions ?? changed.length) > 0 ? "amber" : "green"}>{summary.changedVersions ?? changed.length} perubahan</Badge>
            <Badge tone="neutral">{range.startDate || startDate} → {range.endDate || endDate}</Badge>
          </div>

          <div role="tablist" className="inline-flex flex-wrap gap-1 rounded-full bg-kartu p-1.5 shadow-[var(--shadow-lembut)]">
            {([
              ["ringkasan", "Ringkasan", Activity],
              ["linimasa", "Linimasa Perubahan", History],
              ["verbatim", "Teks Verbatim", FileText],
            ] as const).map(([id, label, Icon]) => (
              <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)} className={`inline-flex min-h-[44px] items-center gap-2 rounded-full px-5 text-sm font-semibold transition ${tab === id ? "bg-hijau-tua text-white" : "text-tinta-2 hover:bg-hijau-muda hover:text-tinta"}`}>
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
                  <div className="mt-5 rounded-xl border border-[#D5DDD3] bg-[#F7F9F4] p-4">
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
                    <div className="h-1.5 overflow-hidden rounded-full bg-[#D5DDD3]">
                      <div className="h-full rounded-full bg-primary/70" style={{ width: `${Math.round((version.diff?.similarity ?? 1) * 100)}%` }} />
                    </div>
                    {version.diff?.changed ? (
                      <div className="space-y-2">
                        {(version.diff.addedSentences || []).map((s: string, i: number) => (
                          <div key={`a-${i}`} className="rounded-lg border border-[#B7D0E6] bg-beda-tambah px-3 py-2 text-sm font-bold text-hutan resmi-teks"><span className="mr-2 font-mono font-bold">+</span>{s}</div>
                        ))}
                        {(version.diff.removedSentences || []).map((s: string, i: number) => (
                          <div key={`r-${i}`} className="rounded-lg border border-[#EBC79A] bg-beda-hapus px-3 py-2 text-sm text-hutan line-through resmi-teks"><span className="mr-2 font-mono font-bold">−</span>{s}</div>
                        ))}
                      </div>
                    ) : (
                      <div className="text-sm text-muted">Tidak ada perubahan teks dibanding versi sebelumnya.</div>
                    )}
                    <details className="rounded-xl border border-line bg-[#F7F9F4]">
                      <summary className="cursor-pointer px-4 py-3 text-sm font-semibold text-ink">Lihat teks rekomendasi (verbatim)</summary>
                      <div className="border-t border-line px-4 py-4 kutipan-teks whitespace-pre-wrap" data-verbatim="true">{version.rekomendasi || "Tidak tersedia"}</div>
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
                    <div className="kutipan-resmi kutipan-teks !max-w-none whitespace-pre-wrap" data-verbatim="true">
                      {version.rekomendasi || "Rekomendasi tidak tersedia."}
                    </div>
                    <div className="text-xs text-muted">Teks ditampilkan apa adanya (verbatim) dari laporan MAGMA/PVMBG.</div>
                  </CardBody>
                </Card>
              ))}
            </div>
          )}
          </section>
        </div>
      ) : null}

      {selected && Number.isFinite(Number(selected.lat)) ? (
        <section className="panel space-y-4">
          <span className="eyebrow">Cek titik</span>
          <h2 className="judul-panel">Apakah Titik Kami Masuk Zona Resmi?</h2>
          <p className="max-w-[72ch] text-[16px] leading-[26px] text-tinta-2">Masukkan koordinat basecamp, pos jalur, atau lokasi kegiatan. Lensa mengutip atribut zona dari peta resmi PVMBG apa adanya.</p>
          <ZonaTitik
            key={code}
            center={[Number(selected.lat), Number(selected.lon)]}
            zoom={11}
            layers={[{ id: "pmbgi:ga_rek", label: "Zona rekomendasi gunung api" }, { id: "pmbgi:KRB_GA_2023_KSP", label: "Kawasan rawan bencana gunung api" }]}
            fetcher={(la, lo) => api.cekTitik(la, lo)}
            resultHint="Bandingkan dengan teks rekomendasi di atas. Lensa tidak menyimpulkan aman atau tidak aman."
            extra={(d) => d?.gunung_terdekat ? (
              <div className="text-[14px] text-batu">Gunung api terdekat dari titik: <Link className="font-semibold text-tautan underline" to={`/app/jejak?code=${d.gunung_terdekat.kode}`}>{d.gunung_terdekat.nama}</Link>{d.gunung_terdekat.jarak_km != null ? `, ${Number(d.gunung_terdekat.jarak_km).toFixed(1)} km` : ""}.</div>
            ) : null}
          />
        </section>
      ) : null}

      {code ? (
        <section className="panel">
          <div className="flex flex-wrap items-center justify-between gap-5">
            <div>
              <span className="eyebrow">Untuk SOP &amp; sistem</span>
              <h2 className="judul-panel mt-2">Pakai di SOP atau Sistem Anda.</h2>
              <p className="mt-2 max-w-[60ch] text-[16px] leading-[26px] text-tinta-2">Cetak Lembar Perubahan untuk pemegang SOP, atau baca versi terkini lewat feed terbuka Lensa.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link to={`/app/cek-sop?code=${code}`} className="btn-utama !pr-2">Cek SOP Anda <span className="panah-cta"><ArrowRight className="h-4 w-4" /></span></Link>
              <Link to={`/app/lembar-desa?tab=perubahan&code=${code}`} className="btn-kedua"><Printer className="h-4 w-4 text-hijau" />Cetak Lembar Perubahan</Link>
              <a href={`${API_BASE}/api/rekomendasi/${code}/terkini.json`} target="_blank" rel="noreferrer" className="pill-btn kedua"><FileText className="h-4 w-4 text-hijau" />Feed JSON</a>
              <a href={`${API_BASE}/feed/perubahan-rekomendasi.atom?kode=${code}`} target="_blank" rel="noreferrer" className="pill-btn kedua"><Rss className="h-4 w-4 text-hijau" />Feed Atom</a>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}

function Metric({ label, value, tone, mono }: { label: string; value: any; tone?: string; mono?: boolean }) {
  return (
    <div className="rounded-xl border border-line bg-[#F7F9F4] p-4">
      <div className="text-[11px] font-semibold tracking-normal text-muted">{label}</div>
      <div className={`mt-2 text-lg font-bold text-ink ${tone || ""} ${mono ? "font-mono text-base" : ""}`}>{value ?? "Tidak tersedia"}</div>
    </div>
  );
}
