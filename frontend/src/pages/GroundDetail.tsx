import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, MapPinned, TriangleAlert } from "lucide-react";
import { api } from "../lib/api";
import { formatWib, htmlToText } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Badge, Card, CardBody, Empty, ErrorBox, Loading, SectionTitle } from "../components/ui";

export function GroundDetail() {
  const { id = "" } = useParams();
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["ground-detail", id],
    queryFn: () => api.groundDetail(id),
    enabled: Boolean(id),
  });

  if (isLoading) return <Loading label="Memuat kajian…" />;
  if (isError) return <ErrorBox error={error} />;
  if (!data) return <Empty>Kajian tidak ditemukan.</Empty>;

  const detail = data.data.data;
  const report = detail.laporan;
  const description = htmlToText(report?.deskripsi);
  const photos = (report?.foto_kejadian ?? []).filter(Boolean);
  const rekomendasi = (detail.rekomendasi ?? []).map((r) => htmlToText(r)).filter(Boolean);
  const tingkat = report?.tingkat_kerentanan || report?.kerentanan;
  const lat = report?.latitude;
  const lon = report?.longitude;

  return (
    <div className="space-y-5">
      <Link to="/app/gerakan-tanah" className="inline-flex items-center gap-2 text-sm font-semibold text-muted hover:text-primary"><ArrowLeft className="h-4 w-4" />Daftar gerakan tanah</Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-2 text-[11px] font-bold tracking-[.16em] text-primary">KAJIAN GERAKAN TANAH</span>
          <h1 className="mt-2 max-w-[30ch] text-3xl font-extrabold tracking-tight text-ink">{report?.judul || "Kajian gerakan tanah"}</h1>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge tone="neutral">{formatWib(report?.local_datetime) || "Tanggal tidak tersedia"}</Badge>
            {tingkat ? <Badge tone="amber">{tingkat}</Badge> : null}
            {report?.pelapor ? <Badge tone="neutral">Pelapor: {report.pelapor}</Badge> : null}
          </div>
        </div>
        {report?.url ? (
          <a className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#EFF6FF]" href={report.url} target="_blank" rel="noreferrer"><ExternalLink className="h-4 w-4 text-primary" />Sumber MAGMA</a>
        ) : null}
      </div>

      <StaleBanner meta={data.meta} />
      <DataMeta meta={data.meta} publishedAt={report?.local_datetime} />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_360px]">
        <div className="space-y-5">
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Deskripsi" />
              <p className="whitespace-pre-wrap text-sm leading-7 text-[#3F3A37]">{description || "Deskripsi tidak tersedia."}</p>
            </CardBody>
          </Card>

          {rekomendasi.length > 0 ? (
            <Card>
              <CardBody className="space-y-3">
                <SectionTitle title="Kesimpulan & rekomendasi" sub="Dikutip dari laporan, teks apa adanya" />
                <ol className="space-y-2">
                  {rekomendasi.map((item, index) => (
                    <li key={index} className="flex gap-2 rounded-xl border border-line bg-[#F8FAFC] px-3 py-2 text-sm leading-7 text-[#2A2523]">
                      <span className="mt-1 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary text-[10px] font-bold text-white">{index + 1}</span>
                      <span className="whitespace-pre-wrap">{item}</span>
                    </li>
                  ))}
                </ol>
              </CardBody>
            </Card>
          ) : null}

          {photos.length > 0 ? (
            <Card>
              <CardBody className="space-y-3">
                <SectionTitle title="Foto kejadian" sub={`${photos.length} foto`} />
                <div className="grid gap-3 sm:grid-cols-2">
                  {photos.map((photo, index) => (
                    <a key={index} href={photo} target="_blank" rel="noreferrer" className="overflow-hidden rounded-xl border border-line bg-[#F1F5F9]">
                      <img src={photo} alt={`Foto kejadian ${index + 1}`} className="h-48 w-full object-cover" loading="lazy" onError={(e) => { const el = e.currentTarget as HTMLImageElement; el.style.display = "none"; }} />
                    </a>
                  ))}
                </div>
              </CardBody>
            </Card>
          ) : null}

          {report?.foto_sosialisasi ? (
            <Card>
              <CardBody className="space-y-3">
                <SectionTitle title="Foto sosialisasi" />
                <img src={report.foto_sosialisasi} alt="Foto sosialisasi" className="max-h-[420px] w-full rounded-xl border border-line object-contain bg-[#F1F5F9]" loading="lazy" onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = "none"; }} />
              </CardBody>
            </Card>
          ) : null}
        </div>

        <div className="space-y-5">
          <Card>
            <CardBody className="space-y-3">
              <SectionTitle title="Lokasi" />
              <dl className="grid grid-cols-[130px_1fr] gap-x-3 gap-y-2 text-sm">
                <dt className="text-muted">Provinsi</dt><dd className="font-medium text-ink">{report?.provinsi || "Tidak tersedia"}</dd>
                <dt className="text-muted">Kabupaten/Kota</dt><dd className="font-medium text-ink">{report?.kabupaten_kota || "Tidak tersedia"}</dd>
                <dt className="text-muted">Kecamatan</dt><dd className="font-medium text-ink">{report?.kecamatan || "Tidak tersedia"}</dd>
                <dt className="text-muted">Kelurahan</dt><dd className="font-medium text-ink">{report?.kelurahan || "Tidak tersedia"}</dd>
                <dt className="text-muted">Koordinat</dt><dd className="font-mono text-xs text-ink">{lat != null && lon != null ? `${lat}, ${lon}` : "Tidak tersedia"}</dd>
              </dl>
              {lat != null && lon != null ? (
                <a className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline" href={`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=15/${lat}/${lon}`} target="_blank" rel="noreferrer"><MapPinned className="h-4 w-4" />Buka lokasi di peta</a>
              ) : null}
            </CardBody>
          </Card>

          {report?.kerentanan ? (
            <Card>
              <CardBody className="space-y-3">
                <SectionTitle title="Kerentanan" />
                <p className="whitespace-pre-wrap text-sm leading-7 text-[#3F3A37]">{htmlToText(report.kerentanan)}</p>
              </CardBody>
            </Card>
          ) : null}

          <Card>
            <CardBody className="space-y-2 text-xs text-muted">
              <div className="flex items-center gap-2 font-semibold text-ink"><TriangleAlert className="h-4 w-4 text-amber-600" />Catatan</div>
              <p>Kajian ini berasal dari MAGMA/PVMBG. Ketiadaan kajian di suatu wilayah tidak berarti tidak ada bahaya.</p>
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
}