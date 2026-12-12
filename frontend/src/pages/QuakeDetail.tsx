import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { formatWib, htmlToText, numberOrDash } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading } from "../components/ui";

export function QuakeDetail() {
  const { id = "" } = useParams();
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["quake-detail", id],
    queryFn: () => api.earthquakeDetail(id),
    enabled: Boolean(id),
  });

  if (isLoading) return <Loading />;
  if (isError) return <ErrorBox error={error} />;
  if (!data) return <Empty>Kajian tidak ditemukan.</Empty>;

  const quake = data.data.data;
  const description = htmlToText(quake.deskripsi);
  const recommendation = htmlToText(quake.rekomendasi);
  const tsunami =
    typeof quake.berpotensi_tsunami === "boolean"
      ? quake.berpotensi_tsunami
        ? "Berpotensi tsunami (nilai API: true)"
        : "Tidak berpotensi tsunami (nilai API: false)"
      : quake.berpotensi_tsunami || "—";

  return (
    <div className="stack">
      <Link to="/gempa-tsunami" className="small muted">
        ← Daftar gempa & tsunami
      </Link>

      <div className="between" style={{ alignItems: "flex-start" }}>
        <div className="stack" style={{ gap: 6 }}>
          <span className="eyebrow">Kajian gempa bumi</span>
          <h1 className="h1" style={{ maxWidth: "28ch" }}>
            {quake.judul}
          </h1>
          <div className="row">
            <span className="badge gold">{formatWib(quake.local_datetime || quake.date)}</span>
            {quake.magnitude != null ? <span className="badge danger">M {quake.magnitude}</span> : null}
            <span className="badge">Kedalaman: {quake.kedalaman ?? "—"}</span>
          </div>
        </div>
        {quake.url ? (
          <a className="btn sm" href={quake.url} target="_blank" rel="noreferrer">
            Sumber MAGMA
          </a>
        ) : null}
      </div>

      <StaleBanner meta={data.meta} />
      <DataMeta meta={data.meta} publishedAt={quake.local_datetime || quake.date} />

      <div className="two-col">
        <div className="stack">
          <div className="card stack">
            <h2 className="h2">Analisis</h2>
            <p className="report-text">{description || "—"}</p>
          </div>
          <div className="card stack">
            <h2 className="h2">Rekomendasi (verbatim)</h2>
            <p className="report-text">{recommendation || "—"}</p>
          </div>
        </div>

        <div className="card stack">
          <h2 className="h2">Parameter</h2>
          <dl className="kv">
            <dt>Magnitudo</dt>
            <dd>{numberOrDash(quake.magnitude)}</dd>
            <dt>Kedalaman</dt>
            <dd>{quake.kedalaman ?? "—"}</dd>
            <dt>Lokasi</dt>
            <dd>{quake.lokasi || "—"}</dd>
            <dt>Kota terdekat</dt>
            <dd>{quake.kota_terdekat || "—"}</dd>
            <dt>Zona</dt>
            <dd>{quake.zone || "—"}</dd>
            <dt>Intensitas</dt>
            <dd>{quake.intensitas || "—"}</dd>
            <dt>Koordinat</dt>
            <dd className="mono">
              {quake.latitude ?? "—"}, {quake.longitude ?? "—"}
            </dd>
            <dt>Tsunami</dt>
            <dd>{tsunami}</dd>
          </dl>
        </div>
      </div>
    </div>
  );
}
