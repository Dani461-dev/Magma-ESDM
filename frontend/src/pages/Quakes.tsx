import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { formatWib, isoDateDaysAgo, isoDateToday, snippet } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading, PageHeader } from "../components/ui";

export function Quakes() {
  const [search, setSearch] = useState("");
  const [startDate, setStartDate] = useState(isoDateDaysAgo(180));
  const [endDate, setEndDate] = useState(isoDateToday());
  const [page, setPage] = useState(1);

  const quakes = useQuery({
    queryKey: ["earthquakes", search, startDate, endDate, page],
    queryFn: () =>
      api.earthquakeFilter({
        search: search || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        page,
      }),
  });

  const list = quakes.data?.data.data ?? [];
  const meta = quakes.data?.data.meta;

  return (
    <div className="stack">
      <PageHeader
        eyebrow="Gempa bumi & tsunami"
        title="Kajian gempa bumi dan tsunami"
        description="Analisis geologi kejadian gempa bumi dan potensi tsunami dari MAGMA/PVMBG."
      />

      <div className="card stack">
        <div className="toolbar">
          <div className="field">
            <label htmlFor="quake-start">Dari</label>
            <input
              id="quake-start"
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
            <label htmlFor="quake-end">Sampai</label>
            <input
              id="quake-end"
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
            <label htmlFor="quake-search">Cari</label>
            <input
              id="quake-search"
              className="input"
              placeholder="lokasi atau kata kunci"
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setPage(1);
              }}
            />
          </div>
        </div>
      </div>

      {quakes.data ? <StaleBanner meta={quakes.data.meta} /> : null}
      {quakes.data ? <DataMeta meta={quakes.data.meta} /> : null}

      {quakes.isLoading ? (
        <Loading />
      ) : quakes.isError ? (
        <ErrorBox error={quakes.error} />
      ) : list.length === 0 ? (
        <Empty>Tidak ada kajian pada filter ini.</Empty>
      ) : (
        <div className="list">
          {list.map((item) => (
            <Link key={item.id} to={`/gempa-tsunami/${item.id}`} className="card flat tight stack" style={{ gap: 6 }}>
              <div className="between">
                <strong style={{ maxWidth: "70ch" }}>{item.judul}</strong>
                {item.magnitude != null ? (
                  <span className="badge danger">M {item.magnitude}</span>
                ) : null}
              </div>
              <div className="row small muted">
                <span>{formatWib(item.local_datetime || item.date)}</span>
                {item.lokasi ? (
                  <>
                    <span>·</span>
                    <span>{item.lokasi}</span>
                  </>
                ) : null}
              </div>
              <p className="small muted" style={{ lineHeight: 1.7 }}>
                {snippet(item.deskripsi?.replace(/<[^>]+>/g, " "), 220)}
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
