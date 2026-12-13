import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, Search, SlidersHorizontal, TriangleAlert } from "lucide-react";
import { api } from "../lib/api";
import { formatWib, htmlToText, isoDateDaysAgo, isoDateToday, snippet } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Badge, Card, CardBody, Empty, ErrorBox, Loading, PageHeader } from "../components/ui";

export function Ground() {
  const [provinceId, setProvinceId] = useState("");
  const [cityId, setCityId] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [startDate, setStartDate] = useState(isoDateDaysAgo(120));
  const [endDate, setEndDate] = useState(isoDateToday());
  const [page, setPage] = useState(1);

  useEffect(() => {
    const t = setTimeout(() => { setSearch(searchInput.trim()); setPage(1); }, 400);
    return () => clearTimeout(t);
  }, [searchInput]);

  const provinces = useQuery({ queryKey: ["provinces"], queryFn: api.provinces });
  const cities = useQuery({
    queryKey: ["cities", provinceId],
    queryFn: () => api.cities(provinceId),
    enabled: Boolean(provinceId),
  });

  const ground = useQuery({
    queryKey: ["ground-filter", provinceId, cityId, search, startDate, endDate, page],
    queryFn: () =>
      api.groundFilter({
        province_id: provinceId || undefined,
        city_id: cityId || undefined,
        search: search || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        page,
      }),
  });

  const list = ground.data?.data.data ?? [];
  const meta = ground.data?.data.meta;
  const provinsiList = provinces.data?.data.data ?? [];
  const kotaList = cities.data?.data.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Gerakan tanah" title="Kajian Gerakan Tanah" />

      <Card>
        <CardBody className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 text-xs font-bold tracking-normal text-muted">
            <SlidersHorizontal className="h-4 w-4" />FILTER KAJIAN
          </div>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Provinsi</div>
              <select
                className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm"
                value={provinceId}
                onChange={(e) => { setProvinceId(e.target.value); setCityId(""); setPage(1); }}
              >
                <option value="">Semua provinsi</option>
                {provinsiList.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Kabupaten/Kota</div>
              <select
                className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm"
                value={cityId}
                disabled={!provinceId}
                onChange={(e) => { setCityId(e.target.value); setPage(1); }}
              >
                <option value="">Semua kabupaten/kota</option>
                {kotaList.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Dari tanggal</div>
              <input type="date" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={startDate} max={endDate} onChange={(e) => { setStartDate(e.target.value); setPage(1); }} />
            </label>
            <label className="block">
              <div className="mb-1 text-xs font-semibold text-muted">Sampai tanggal</div>
              <input type="date" className="w-full rounded-xl border border-line bg-white px-3 py-2.5 text-sm" value={endDate} min={startDate} max={isoDateToday()} onChange={(e) => { setEndDate(e.target.value); setPage(1); }} />
            </label>
          </div>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
            <input className="w-full rounded-xl border border-line bg-white py-2.5 pl-10 pr-3 text-sm" placeholder="Cari judul, wilayah, atau isi kajian…" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} />
          </div>
        </CardBody>
      </Card>

      {ground.data ? <StaleBanner meta={ground.data.meta as any} /> : null}
      {ground.data ? <DataMeta meta={ground.data.meta as any} /> : null}

      {ground.isLoading ? <Loading /> : ground.isError ? <ErrorBox error={ground.error} /> : list.length === 0 ? (
        <Empty>Tidak ada kajian pada filter ini.</Empty>
      ) : (
        <div className="grid gap-3">
          {list.map((item) => {
            const deskripsi = htmlToText(item.deskripsi);
            const tingkat = item.tingkat_kerentanan || item.kerentanan;
            return (
              <Link key={item.id} to={`/app/gerakan-tanah/${item.id}`} className="group flex gap-4 rounded-2xl border border-line bg-white p-4 shadow-[0_1px_2px_rgba(15,23,42,.04)] transition hover:border-[#BFDBFE] hover:bg-[#F8FAFC]">
                <div className="hidden h-24 w-32 shrink-0 overflow-hidden rounded-xl border border-line bg-[#F1F5F9] sm:grid sm:place-items-center">
                  {item.thumbnail ? (
                    <img src={item.thumbnail} alt={item.judul} className="h-full w-full object-cover" loading="lazy" onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = "none"; }} />
                  ) : <TriangleAlert className="h-6 w-6 text-amber-600" />}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-base font-bold leading-6 text-ink group-hover:text-primary">{item.judul}</div>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                        <span>{formatWib(item.local_datetime || item.iso_datetime)}</span>
                        <span>·</span>
                        <span>{[item.kecamatan, item.kabupaten_kota, item.provinsi].filter(Boolean).join(", ") || "Wilayah tidak tersedia"}</span>
                      </div>
                    </div>
                    {tingkat ? <Badge tone="amber">{tingkat}</Badge> : null}
                  </div>
                  {deskripsi ? <p className="mt-2 text-sm leading-7 text-muted">{snippet(deskripsi, 260)}</p> : null}
                  <div className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-primary">Buka kajian <ArrowRight className="h-3.5 w-3.5" /></div>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {meta ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-white px-4 py-3 text-xs text-muted">
          <span>Halaman {meta.current_page} dari {meta.last_page} · {meta.total} kajian</span>
          <div className="flex gap-2">
            <button className="rounded-lg border border-line px-3 py-1.5 font-semibold disabled:opacity-40" disabled={meta.current_page <= 1} onClick={() => setPage((v) => Math.max(1, v - 1))}>Sebelumnya</button>
            <button className="rounded-lg border border-line px-3 py-1.5 font-semibold disabled:opacity-40" disabled={meta.current_page >= meta.last_page} onClick={() => setPage((v) => v + 1)}>Berikutnya</button>
          </div>
        </div>
      ) : null}
    </div>
  );
}