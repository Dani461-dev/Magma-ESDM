import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, ExternalLink, Radio, Search } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Badge, Card, CardBody, Empty, ErrorBox, Loading, PageHeader, SectionTitle } from "../components/ui";
import type { CapEntry } from "../types";

type KindFilter = "all" | "VONA" | "VEN";

export function Cap() {
  const { data, isLoading, isError, error } = useQuery({ queryKey: ["cap-feed"], queryFn: api.capFeed });
  const [kind, setKind] = useState<KindFilter>("all");
  const [search, setSearch] = useState("");

  const entries: CapEntry[] = data?.data ?? [];
  const counts = useMemo(() => ({
    all: entries.length,
    VONA: entries.filter((e) => e.kind === "VONA").length,
    VEN: entries.filter((e) => e.kind === "VEN").length,
  }), [entries]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return entries.filter((entry) => {
      if (kind !== "all" && entry.kind !== kind) return false;
      if (!term) return true;
      const hay = `${entry.title || ""} ${entry.summary || ""} ${entry.kind || ""}`.toLowerCase();
      return hay.includes(term);
    });
  }, [entries, kind, search]);

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Feed / CAP"
        title="Feed peringatan VONA & VEN"
        description="Lensa hanya membaca feed CAP publik MAGMA/PVMBG. Lensa tidak menerbitkan ulang atau mengubah peringatan. Teks ditampilkan apa adanya."
        actions={<a className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#FFF7F6]" href="https://magma.esdm.go.id" target="_blank" rel="noreferrer"><ExternalLink className="h-4 w-4 text-primary" />Sumber MAGMA</a>}
      />

      {data ? <StaleBanner meta={data.meta as any} /> : null}
      {data ? <DataMeta meta={data.meta as any} /> : null}

      <Card>
        <CardBody className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 inline-flex items-center gap-2 text-xs font-bold tracking-[.1em] text-muted"><Radio className="h-3.5 w-3.5" />FILTER</span>
            {([["all", "Semua"], ["VONA", "VONA"], ["VEN", "VEN"]] as const).map(([id, label]) => (
              <button key={id} onClick={() => setKind(id)} className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${kind === id ? "border-primary bg-primary text-white" : "border-line bg-white text-muted hover:border-[#E6D6D3]"}`}>
                {label} ({counts[id]})
              </button>
            ))}
            <div className="relative ml-auto w-full sm:w-72">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Cari peringatan…" className="w-full rounded-xl border border-line bg-white py-2.5 pl-9 pr-3 text-sm outline-none focus:border-[#E6B9B3] focus:ring-4 focus:ring-primary-soft" />
            </div>
          </div>
          <div className="text-xs text-muted">Menampilkan {filtered.length} dari {entries.length} peringatan CAP.</div>
        </CardBody>
      </Card>

      {isLoading ? <Loading label="Memuat feed CAP…" /> : isError ? <ErrorBox error={error} /> : filtered.length === 0 ? (
        <Empty>Tidak ada peringatan CAP yang cocok.</Empty>
      ) : (
        <div className="grid gap-3">
          {filtered.map((entry) => {
            const isVona = entry.kind === "VONA";
            const detailTo = entry.kind && entry.ref ? `/app/feed/${entry.kind.toLowerCase()}/${encodeURIComponent(entry.ref)}` : null;
            return (
              <Card key={entry.id} className="transition hover:border-[#E6D6D3]">
                <CardBody className="space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex min-w-0 items-start gap-3">
                      <span className={`mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${isVona ? "bg-info-bg text-info" : "bg-primary-soft text-primary"}`}>
                        <Radio className="h-4 w-4" />
                      </span>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge tone={isVona ? "blue" : "red"}>{entry.kind || "CAP"}</Badge>
                          <span className="text-[11px] text-muted">{formatWib(entry.updated || entry.published)}</span>
                        </div>
                        <div className="mt-1 text-base font-bold leading-6 text-ink">{entry.title}</div>
                      </div>
                    </div>
                    {detailTo ? (
                      <Link to={detailTo} className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-primary px-3 py-2 text-xs font-semibold text-white hover:bg-primary-dark">Buka detail <ArrowRight className="h-3.5 w-3.5" /></Link>
                    ) : entry.link ? (
                      <a className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-line px-3 py-2 text-xs font-semibold text-primary hover:bg-primary-soft" href={entry.link} target="_blank" rel="noreferrer">Buka sumber <ExternalLink className="h-3.5 w-3.5" /></a>
                    ) : null}
                  </div>
                  {entry.summary ? <p className="text-sm leading-7 text-[#3F3A37]">{entry.summary}</p> : null}
                </CardBody>
              </Card>
            );
          })}
        </div>
      )}

      <Card>
        <CardBody>
          <SectionTitle title="Catatan" sub="Kepatuhan" />
          <p className="text-sm leading-6 text-muted">Lensa hanya membaca feed CAP; tidak menerbitkan ulang, tidak mengubah, dan tidak menjadi kanal peringatan resmi. Untuk informasi resmi, cek MAGMA/PVMBG dan arahan BPBD setempat.</p>
        </CardBody>
      </Card>
    </div>
  );
}