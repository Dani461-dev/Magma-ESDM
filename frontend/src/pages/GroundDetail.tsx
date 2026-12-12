import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { formatWib, htmlToText } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Empty, ErrorBox, Loading } from "../components/ui";

export function GroundDetail() {
  const { id = "" } = useParams();
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["ground-detail", id],
    queryFn: () => api.groundDetail(id),
    enabled: Boolean(id),
  });

  if (isLoading) return <Loading />;
  if (isError) return <ErrorBox error={error} />;
  if (!data) return <Empty>Kajian tidak ditemukan.</Empty>;

  const detail = data.data.data;
  const report = detail.laporan;
  const description = htmlToText(report?.deskripsi);
  const photos = report?.foto_kejadian ?? [];

  return (
    <div className="stack">
      <Link to="/gerakan-tanah" className="small muted">
        ← Daftar gerakan tanah
      </Link>

      <div className="between" style={{ alignItems: "flex-start" }}>
        <div className="stack" style={{ gap: 6 }}>
          <span className="eyebrow">Kajian gerakan tanah</span>
          <h1 className="h1" style={{ maxWidth: "26ch" }}>
            {report?.judul || "Kajian gerakan tanah"}
          </h1>
          <div className="row">
            <span className="badge gold">{formatWib(report?.local_datetime)}</span>
            {report?.pelapor ? <span className="badge">Pelapor: {report.pelapor}</span> : null}
          </div>
        </div>
        {report?.url ? (
          <a className="btn sm" href={report.url} target="_blank" rel="noreferrer">
            Sumber MAGMA
          </a>
        ) : null}
      </div>

      <StaleBanner meta={data.meta} />
      <DataMeta meta={data.meta} publishedAt={report?.local_datetime} />

      <div className="two-col">
        <div className="stack">
          <div className="card stack">
            <h2 className="h2">Deskripsi</h2>
            <p className="report-text">{description || "—"}</p>
          </div>
          {photos.length > 0 ? (
            <div className="card stack">
              <h2 className="h2">Foto kejadian</h2>
              <div className="gallery">
                {photos.map((photo, index) => (
                  <a key={index} href={photo} target="_blank" rel="noreferrer">
                    <img src={photo} alt={`Foto kejadian ${index + 1}`} loading="lazy" />
                  </a>
                ))}
              </div>
            </div>
          ) : null}
          {report?.foto_sosialisasi ? (
            <div className="card stack">
              <h2 className="h2">Foto sosialisasi</h2>
              <img
                src={report.foto_sosialisasi}
                alt="Foto sosialisasi"
                style={{ borderRadius: 14, border: "1px solid var(--line)" }}
              />
            </div>
          ) : null}
        </div>

        <div className="stack">
          <div className="card stack">
            <h2 className="h2">Lokasi</h2>
            <dl className="kv">
              <dt>Provinsi</dt>
              <dd>{report?.provinsi || "—"}</dd>
              <dt>Kabupaten/Kota</dt>
              <dd>{report?.kabupaten_kota || "—"}</dd>
              <dt>Kecamatan</dt>
              <dd>{report?.kecamatan || "—"}</dd>
              <dt>Kelurahan</dt>
              <dd>{report?.kelurahan || "—"}</dd>
              <dt>Koordinat</dt>
              <dd className="mono">
                {report?.latitude ?? "—"}, {report?.longitude ?? "—"}
              </dd>
            </dl>
          </div>

          <div className="card stack">
            <h2 className="h2">Rekomendasi (verbatim)</h2>
            {detail.rekomendasi && detail.rekomendasi.length > 0 ? (
              <ol className="stack" style={{ gap: 8, paddingLeft: 18 }}>
                {detail.rekomendasi.map((item, index) => (
                  <li key={index} className="report-text">
                    {item}
                  </li>
                ))}
              </ol>
            ) : (
              <span className="muted small">Rekomendasi tidak tersedia.</span>
            )}
          </div>

          {report?.kerentanan ? (
            <div className="card stack">
              <h2 className="h2">Kerentanan (verbatim)</h2>
              <p className="report-text">{htmlToText(report.kerentanan)}</p>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
