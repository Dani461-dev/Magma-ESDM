import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ExternalLink, MapPinned, ShieldAlert } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { DataMeta, StaleBanner } from "../components/Compliance";
import { Badge, Card, CardBody, Empty, ErrorBox, Loading, SectionTitle } from "../components/ui";
import type { CapInfo } from "../types";

function severityTone(severity?: string): "red" | "amber" | "blue" | "neutral" {
  switch ((severity || "").toLowerCase()) {
    case "extreme":
    case "severe":
      return "red";
    case "moderate":
      return "amber";
    case "minor":
      return "blue";
    default:
      return "neutral";
  }
}

export function CapDetail() {
  const { kind = "", ref = "" } = useParams();
  const isVona = kind.toLowerCase() === "vona";

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["cap-detail", kind, ref],
    queryFn: () => (isVona ? api.capVona(ref) : api.capVen(ref)),
    enabled: Boolean(kind && ref),
    retry: 0,
  });

  if (isLoading) return <Loading label="Memuat detail CAP…" />;
  if (isError) return <ErrorBox error={error} />;
  if (!data) return <Empty>Detail CAP tidak ditemukan.</Empty>;

  const cap = data.data;
  const infos: CapInfo[] = cap.infos || [];

  return (
    <div className="space-y-5">
      <Link to="/app/feed" className="inline-flex items-center gap-2 text-sm font-semibold text-muted hover:text-primary"><ArrowLeft className="h-4 w-4" />Feed / CAP</Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-2 text-[11px] font-bold tracking-normal text-primary">CAP 1.2 · {isVona ? "VONA" : "VEN"}</span>
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-ink">Detail peringatan</h1>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge tone={isVona ? "blue" : "red"}>{cap.msgType || kind.toUpperCase()}</Badge>
            <Badge tone="neutral">{cap.status || "Status tidak tersedia"}</Badge>
            <Badge tone="neutral">{formatWib(cap.sent)}</Badge>
            {cap.sender ? <Badge tone="neutral">Dari {cap.sender}</Badge> : null}
          </div>
        </div>
        <a className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold text-ink hover:bg-[#F2F5EE]" href={isVona ? `https://vsi.esdm.go.id/data/api/public/cap/vona/${ref}` : `https://vsi.esdm.go.id/data/api/public/cap/ven/${ref}`} target="_blank" rel="noreferrer"><ExternalLink className="h-4 w-4 text-primary" />Sumber CAP</a>
      </div>

      <StaleBanner meta={data.meta} />
      <DataMeta meta={data.meta} publishedAt={cap.sent} />

      {infos.length === 0 ? <Empty>Tidak ada info peringatan pada dokumen CAP ini.</Empty> : infos.map((info, index) => (
        <Card key={index}>
          <CardBody className="space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <SectionTitle title={info.headline || info.event || "Peringatan"} sub={info.event || undefined} />
              <div className="flex flex-wrap gap-2">
                <Badge tone={severityTone(info.severity)}>{info.severity || "Severity tidak tersedia"}</Badge>
                {info.urgency ? <Badge tone="blue">{info.urgency}</Badge> : null}
                {info.certainty ? <Badge tone="neutral">{info.certainty}</Badge> : null}
              </div>
            </div>

            {info.description ? <p className="kutipan-teks !text-[16px] !leading-7" data-verbatim="true">{info.description}</p> : null}

            {info.instruction ? (
              <div className="rounded-xl border border-[#D5DDD3] bg-[#F7F9F4] p-4">
                <div className="flex items-center gap-2 text-sm font-bold text-primary"><ShieldAlert className="h-4 w-4" />Instruksi (verbatim)</div>
                <p className="mt-2 kutipan-teks !text-[16px] !leading-7" data-verbatim="true">{info.instruction}</p>
              </div>
            ) : null}

            <dl className="grid grid-cols-[150px_1fr] gap-x-4 gap-y-2 text-sm">
              <dt className="text-muted">Efektif</dt><dd className="font-medium text-ink">{formatWib(info.effective)}</dd>
              <dt className="text-muted">Berakhir</dt><dd className="font-medium text-ink">{formatWib(info.expires)}</dd>
              <dt className="text-muted">Sumber area</dt><dd className="font-medium text-ink">{info.senderName || "Tidak tersedia"}</dd>
            </dl>

            {(info.areas || []).length > 0 ? (
              <div className="space-y-2">
                <div className="text-[10px] font-bold tracking-normal text-muted">AREA</div>
                {(info.areas || []).map((area, areaIndex) => (
                  <div key={areaIndex} className="rounded-xl border border-line bg-[#F7F9F4] p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="inline-flex items-center gap-2 text-sm font-semibold text-ink"><MapPinned className="h-4 w-4 text-primary" />{area.areaDesc || "Area tidak dinamai"}</div>
                      <span className="text-[11px] text-muted">Polygon: {area.polygons?.length ?? 0} · Lingkaran: {area.circles?.length ?? 0}</span>
                    </div>
                    {(area.circles || []).map((circle, circleIndex) => (
                      <div key={circleIndex} className="mt-1 font-mono text-[11px] text-muted">pusat [lon, lat] {circle.center?.[0]?.toFixed?.(4)}, {circle.center?.[1]?.toFixed?.(4)} · radius {circle.radius ?? "Tidak tersedia"} {circle.radiusUnit || ""}</div>
                    ))}
                    {area.note ? <div className="mt-1 text-[11px] text-muted">{area.note}</div> : null}
                  </div>
                ))}
              </div>
            ) : null}
          </CardBody>
        </Card>
      ))}

      <Card>
        <CardBody>
          <SectionTitle title="Catatan kepatuhan" sub="Lensa hanya membaca CAP" />
          <p className="text-sm leading-6 text-muted">{cap.note || "Lensa hanya membaca CAP; tidak menerbitkan ulang peringatan."}</p>
          <p className="mt-2 text-xs text-[#1F5A44]">Aplikasi ini bukan kanal peringatan resmi PVMBG.</p>
        </CardBody>
      </Card>
    </div>
  );
}