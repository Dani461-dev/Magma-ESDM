import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, MapPinned, History, FileText } from "lucide-react";
import { api } from "../lib/api";
import { formatDate, formatWib, numberOrDash, levelName } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { FotoLanskap, FotoPengamatan } from "../components/FotoGunung";
import { fotoGunung } from "../lib/fotoGunung";
import { Empty, ErrorBox, LevelBadge, Loading, Card, CardBody, SectionTitle, Badge } from "../components/ui";

type Tab = "ringkasan" | "var" | "tindakan";

export function VolcanoDetail() {
  const { code = "" } = useParams();
  const [tab, setTab] = useState<Tab>("ringkasan");
  const status = useQuery({ queryKey: ["volcano-status"], queryFn: api.volcanoStatus });
  const varQuery = useQuery({ queryKey: ["var", code], queryFn: () => api.varByVolcano(code, 1), enabled: Boolean(code) });

  const volcanoes: any[] = (status.data?.data as any)?.volcanoes ?? (status.data?.data as any)?.gunung ?? [];
  const volcano: any = volcanoes.find((item: any) => item.code === code);
  const latest: any = (varQuery.data?.data as any)?.data?.[0] ?? (varQuery.data?.data as any)?.[0];
  const latestReport = latest?.laporan_terakhir || latest?.laporanTerakhir || latest;
  const latestNotice = latestReport?.noticenumber || latestReport?.notice_number;

  const infoRows = useMemo(() => {
    if (!volcano) return [];
    const v = volcano;
    return [
      ["Status", v.statusText || v.status || "Tidak tercantum"],
      ["Provinsi", v.province || v.provinsi || "Tidak tersedia"],
      ["Kabupaten", v.kabupaten || "Tidak tersedia"],
      ["Ketinggian", `${numberOrDash(v.elevation || v.elevasi)} mdpl`],
      ["Koordinat", (v.lat != null && v.lon != null) ? `${v.lat}, ${v.lon}` : "Tidak tersedia"],
    ];
  }, [volcano]);

  if (status.isLoading) return <Loading />;
  if (status.isError) return <ErrorBox error={status.error} />;
  if (!volcano) return <Empty>Gunung api tidak ditemukan. <Link to="/app/gunung" className="font-semibold text-primary">Kembali ke daftar</Link>.</Empty>;

  const v = { ...volcano, level: volcano.level ?? volcano.level_numerik, levelNumeric: volcano.levelNumeric ?? volcano.level_numerik, statusText: volcano.statusText || volcano.status || levelName(volcano.level ?? volcano.level_numerik) };

  return (
    <div className="space-y-5">
      <Link to="/app/gunung" className="inline-flex items-center gap-2 text-sm font-semibold text-muted hover:text-primary"><ArrowLeft className="h-4 w-4" />Daftar gunung api</Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-4">
          <div className="relative h-24 w-32 shrink-0 overflow-hidden rounded-2xl border border-line bg-[#F1F5F9]">
            <FotoLanskap kode={code} kredit="tidak" />
          </div>
          <div>
            <span className="inline-flex items-center gap-2 text-[11px] font-bold tracking-normal text-primary">GUNUNG API · {v.code}</span>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-ink">{v.name || v.nama || v.code}</h1>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <LevelBadge volcano={v} />
              {(v.statusDate || v.status_tanggal || v.tanggal) ? <Badge tone="neutral">Berlaku {formatDate(String(v.statusDate || v.status_tanggal || v.tanggal))}</Badge> : null}
              {v.hasVona ? <Badge tone="blue">VONA aktif</Badge> : null}
            </div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark" to={`/app/jejak?code=${encodeURIComponent(code)}`}><History className="h-4 w-4" />Jejak Rekomendasi</Link>
          <Link className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#EFF6FF]" to="/app/peta"><MapPinned className="h-4 w-4 text-primary" />Lihat di peta</Link>
        </div>
      </div>

      {status.data?.meta ? <StaleBanner meta={status.data.meta as any} /> : null}
      {status.data?.meta ? <DataMeta meta={status.data.meta as any} /> : null}

      <div className="flex flex-wrap gap-2 rounded-2xl border border-line bg-white p-2 shadow-[0_1px_2px_rgba(15,23,42,.04)]">
        {([
          ["ringkasan", "Ringkasan", FileText],
          ["var", "Laporan Harian", ActivityIcon],
          ["tindakan", "Tindakan", History],
        ] as const).map(([id, label, Icon]) => (
          <button key={id} onClick={() => setTab(id)} className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${tab === id ? "bg-primary text-white shadow-[0_6px_16px_rgba(15,23,42,.2)]" : "text-muted hover:bg-[#EFF6FF] hover:text-ink"}`}>
            <Icon className="h-4 w-4" />{label}
          </button>
        ))}
      </div>

      {tab === "ringkasan" ? (
        <div className="grid gap-5 xl:grid-cols-2">
          <div className="space-y-5">
          <FotoPengamatan kode={code} judul="Foto pengamatan terakhir" />
          <Card>
            <CardBody>
              <SectionTitle title="Informasi gunung api" sub="Data dari MAGMA, tidak diubah" />
              <dl className="grid grid-cols-[160px_1fr] gap-x-4 gap-y-3 text-sm">
                {infoRows.map(([k, val]) => (
                  <div key={k} className="contents">
                    <dt className="text-muted">{k}</dt>
                    <dd className={`font-medium text-ink ${k.includes("Koordinat") ? "font-mono text-xs" : ""}`}>{val}</dd>
                  </div>
                ))}
              </dl>
            </CardBody>
          </Card>
          {fotoGunung(code) ? <p className="text-[12px] leading-5 text-batu">Foto kecil di atas adalah foto ilustrasi dari Wikimedia Commons ({fotoGunung(code)!.pembuat}, {fotoGunung(code)!.lisensi}), bukan kondisi terkini.</p> : null}
          </div>
          <Card>
            <CardBody className="space-y-4">
              <SectionTitle title="Laporan aktivitas terbaru" sub="Dikutip langsung dari laporan harian PVMBG" right={latestNotice ? <Link className="text-sm font-semibold text-primary hover:underline" to={`/app/laporan/${code}/${latestNotice}`}>Buka laporan</Link> : null} />
              {varQuery.isLoading ? <Loading /> : varQuery.isError ? <ErrorBox error={varQuery.error} /> : !latestReport ? <Empty>Belum ada laporan harian untuk gunung ini.</Empty> : (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone="amber">Laporan harian</Badge>
                    <span className="font-mono text-xs text-muted">{latestNotice || "Tidak tersedia"}</span>
                    <span className="text-xs text-muted">{formatWib(latestReport.tanggal || latestReport.issued_at)}</span>
                  </div>
                  <div className="kutipan-resmi kutipan-teks !max-w-none whitespace-pre-wrap" data-verbatim="true">
                    {latestReport.rekomendasi || "Rekomendasi tidak tersedia."}
                  </div>
                  <p className="text-xs text-muted">Rekomendasi tampil apa adanya dari laporan PVMBG.</p>
                </div>
              )}
            </CardBody>
          </Card>
        </div>
      ) : tab === "var" ? (
        <Card>
          <CardBody className="space-y-4">
            <SectionTitle title="Laporan aktivitas terbaru" sub="Ringkasan laporan harian terbaru" right={<Link className="text-sm font-semibold text-primary hover:underline" to="/app/laporan">Semua laporan</Link>} />
            {varQuery.isLoading ? <Loading /> : varQuery.isError ? <ErrorBox error={varQuery.error} /> : !latestReport ? <Empty>Belum ada laporan harian untuk gunung ini.</Empty> : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="amber">Laporan harian</Badge>
                  <span className="font-mono text-xs text-muted">{latestNotice || "Tidak tersedia"}</span>
                  <span className="text-xs text-muted">{formatWib(latestReport.tanggal || latestReport.issued_at)}</span>
                  {latestNotice ? <Link className="ml-auto text-sm font-semibold text-primary hover:underline" to={`/app/laporan/${code}/${latestNotice}`}>Buka detail laporan →</Link> : null}
                </div>
                <div className="kutipan-resmi kutipan-teks !max-w-none whitespace-pre-wrap" data-verbatim="true">
                  {latestReport.rekomendasi || "Rekomendasi tidak tersedia."}
                </div>
                <div className="text-xs text-muted">Teks rekomendasi asli, tidak diubah. Untuk melihat perubahannya, buka halaman Apa yang Berubah.</div>
              </div>
            )}
          </CardBody>
        </Card>
      ) : (
        <div className="grid gap-5 md:grid-cols-3">
          <ActionCard icon={<History className="h-5 w-5" />} title="Jejak Rekomendasi" desc="Lihat bagaimana rekomendasi PVMBG berubah dari waktu ke waktu." to={`/app/jejak?code=${encodeURIComponent(code)}`} cta="Buka jejak" />
          <ActionCard icon={<MapPinned className="h-5 w-5" />} title="Cek Lokasi/Peta" desc="Cek titik terhadap zona resmi dan lihat konteks peta." to="/app/peta" cta="Buka peta" />
          <ActionCard icon={<FileText className="h-5 w-5" />} title="Lembar Desa" desc="Ringkasan siap cetak untuk perangkat desa/destana." to="/app/lembar-desa" cta="Buka lembar" />
        </div>
      )}
    </div>
  );
}

function ActivityIcon(props: any) { return <FileText {...props} />; }
function ActionCard({ icon, title, desc, to, cta }: { icon: any; title: string; desc: string; to: string; cta: string }) {
  return (
    <Card>
      <CardBody className="space-y-3">
        <div className="grid h-10 w-10 place-items-center rounded-xl bg-primary-soft text-primary">{icon}</div>
        <div className="text-base font-bold text-ink">{title}</div>
        <p className="text-sm leading-6 text-muted">{desc}</p>
        <Link to={to} className="inline-flex text-sm font-semibold text-primary hover:underline">{cta} →</Link>
      </CardBody>
    </Card>
  );
}
