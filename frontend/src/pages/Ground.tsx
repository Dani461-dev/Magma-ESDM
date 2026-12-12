import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { formatWib, isoDateDaysAgo, isoDateToday, snippet } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, PageHeader } from "../components/ui";

export function Ground() {
  const [provinceId, setProvinceId] = useState("");
  const [cityId, setCityId] = useState("");
  const [search, setSearch] = useState("");
  const [startDate, setStartDate] = useState(isoDateDaysAgo(120));
  const [endDate, setEndDate] = useState(isoDateToday());
  const [page, setPage] = useState(1);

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

  return (
    <div className="stack">
      <PageHeader
        eyebrow="Gerakan tanah"
        title="Kajian gerakan tanah"
        description="Tanggapan dan kajian gerakan tanah dari MAGMA/PVMBG. Teks lengkap tersedia di halaman detail."
      />

      <div className="card stack">
        <div className="toolbar">
          <div className="field">
            <label htmlFor="ground-province">Provinsi</label>
            <select
              id="ground-province"
              className="select"
              value={provinceId}
              onChange={(event) => {
                setProvinceId(event.target.value);
                setCityId("");
                setPage(1);
              }}
            >
              <option value="">Semua provinsi</option>
              {(provinces.data?.data.data ?? []).map((province) => (
                <option key={province.id} value={province.id}>
                  {province.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="ground-city">Kabupaten/Kota</label>
            <select
              id="ground-city"
              className="select"
              value={cityId}
              disabled={!provinceId}
              onChange={(event) => {
                setCityId(event.target.value);
                setPage(1);
              }}
            >
              <option value="">Semua kabupaten/kota</option>
              {(cities.data?.data.data ?? []).map((city) => (
                <option key={city.id} value={city.id}>
                  {city.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="ground-start">Dari</label>
            <input
              id="ground-start"
              type="date"
              className="input"
              value={startDate}
              onChange={(event) => {
                setStartDate(event.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="ground-end">Sampai</label>
            <input
              id="ground-end"
              type="date"
              className="input"
              value={endDate}
              onChange={(event) => {
                setEndDate(event.target.value);
                setPage(1);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="ground-search">Cari</label>
            <input
              id="ground-search"
              className="input"
              placeholder="kata kunci"
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setPage(1);
              }}
            />
          </div>
        </div>
      </div>

      {ground.data ? <StaleBanner meta={ground.data.meta} /> : null}
      {ground.data ? <DataMeta meta={ground.data.meta} /> : null}

      {ground.isLoading ? (
        <Loading />
      ) : ground.isError ? (
        <ErrorBox error={ground.error} />
      ) : list.length === 0 ? (
        <Empty>Tidak ada kajian pada filter ini.</Empty>
      ) : (
        <div className="list">
          {list.map((item) => (
            <Link key={item.id} to={`/gerakan-tanah/${item.id}`} className="card flat tight stack" style={{ gap: 6 }}>
              <strong>{item.judul}</strong>
              <div className="row small muted">
                <span>{formatWib(item.local_datetime)}</span>
                <span>·</span>
                <span>{[item.provinsi, item.kabupaten_kota].filter(Boolean).join(" · ")}</span>
              </div>
              <p className="small muted" style={{ lineHeight: 1.7 }}>
                {snippet(item.deskripsi, 240)}
              </p>
            </Link>
          ))}
        </div>
      )}

      {meta ? (
        <div className="between">
          <span className="small muted">
            Halaman {meta.current_page} dari {meta.last_page} · {meta.total} kajian
          </span>
          <div className="row">
            <button
              className="btn sm"
              disabled={meta.current_page <= 1}
              onClick={() => setPage((value) => Math.max(1, value - 1))}
            >
              ← Sebelumnya
            </button>
            <button
              className="btn sm"
              disabled={meta.current_page >= meta.last_page}
              onClick={() => setPage((value) => value + 1)}
            >
              Berikutnya →
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
