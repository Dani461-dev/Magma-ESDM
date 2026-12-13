import type { Meta } from "../types";
import { formatWib } from "../lib/format";
import { Clock, ExternalLink } from "lucide-react";

export function StaleBanner({ meta }: { meta: Meta & { mode?: string } }) {
  const stale = (meta as any).isStale || (meta as any).snapshot || (meta as any).mode === "beku";
  if (!stale) return null;
  const text = (meta as any).banner || (meta as any).snapshotLabel || (meta as any).mode === "beku"
    ? "Data ini adalah data terakhir yang berhasil diperiksa dan tidak diperbarui lagi. Cek MAGMA untuk informasi terkini."
    : "Data ini diambil dari simpanan sementara, jadi mungkin bukan kondisi terkini. Cek MAGMA untuk informasi terkini.";
  return (
    <div className="flex items-start gap-3 rounded-[20px] border border-garis bg-krem px-5 py-3 text-sm text-hutan">
      <Clock className="mt-0.5 h-4 w-4 shrink-0" />
      <div>{text}</div>
    </div>
  );
}

export function DataMeta({ meta, publishedAt }: { meta: Meta & { mode?: string }; publishedAt?: string | null }) {
  const modeRaw = (meta as any).mode || (meta.isStale ? "cache" : "live");
  const mode = modeRaw === "live" ? "" : modeRaw;
  return (
    <div className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-[20px] border border-garis bg-kertas px-5 py-3 text-[13px] text-batu">
      <span className="font-semibold text-hutan">Sumber: {(meta as any).sumber || meta.source}</span>
      {mode ? <span className="inline-flex rounded-full border border-garis bg-krem px-2.5 py-0.5 font-semibold text-hutan">Data {mode}</span> : null}
      <span>Diambil {formatWib((meta as any).diambil || meta.fetchedAt)} WIB</span>
      {publishedAt || (meta as any).diterbitkan ? <span>Terbit {formatWib(publishedAt || (meta as any).diterbitkan)} WIB</span> : null}
      <span>{(meta as any).disclaimer || meta.disclaimer}</span>
      <a href="https://magma.esdm.go.id" target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-semibold text-tautan underline underline-offset-4">Lihat di MAGMA <ExternalLink className="h-3.5 w-3.5" /></a>
    </div>
  );
}

export function DerivedNote({ label }: { label?: string | null }) {
  return <span className="label-turunan" title="Artinya: bagian ini dibaca atau dihitung otomatis oleh Lensa dari teks PVMBG, jadi bisa keliru. Kalimat PVMBG-nya sendiri selalu ditampilkan tanpa diubah.">{label || "Informasi turunan Lensa, bukan informasi resmi PVMBG"}</span>;
}
