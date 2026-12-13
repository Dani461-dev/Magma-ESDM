import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { BadgeCheck, MapPin, Printer } from "lucide-react";
import { API_BASE } from "../lib/api";
import { formatDate, formatWib } from "../lib/format";
import { DataMeta } from "../components/Compliance";
import { BagikanWhatsApp, PENUTUP_PESAN } from "../components/BagikanWhatsApp";
import { PageHeader, Card, CardBody, Loading, ErrorBox } from "../components/ui";

const alamatApp = typeof window !== "undefined" ? window.location.origin + window.location.pathname : "";

/** Laporan yang sudah disetujui BPBD: kutipan PVMBG apa adanya + Catatan BPBD, dipisah jelas. */
export function LaporanBpbd() {
  const { id } = useParams();
  const laporan = useQuery({
    queryKey: ["laporan-bpbd", id],
    queryFn: async () => {
      const res = await fetch(`${API_BASE}/api/laporan-bpbd/${encodeURIComponent(id || "")}`);
      const body = await res.json().catch(() => null);
      if (!res.ok) throw new Error((body && body.detail) || `Laporan belum bisa dimuat (HTTP ${res.status})`);
      return body;
    },
    retry: false,
  });
  const d: any = laporan.data?.data;

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Laporan disetujui BPBD"
        title={d?.judul || "Laporan BPBD"}
        description="Kutipan PVMBG ditampilkan apa adanya. Catatan di bawahnya ditulis petugas BPBD, bukan PVMBG dan bukan Lensa."
        actions={<button className="btn-kedua print:hidden" onClick={() => window.print()}><Printer className="h-4 w-4" />Cetak</button>}
      />
      {laporan.isLoading ? <Loading /> : laporan.isError ? <ErrorBox error={laporan.error} /> : d ? (
        <>
          {laporan.data?.meta ? <DataMeta meta={laporan.data.meta} /> : null}
          <Card><CardBody className="space-y-3">
            <div className="text-[12px] font-bold tracking-wide text-muted">REKOMENDASI PVMBG {d.jenis === "status" ? "(STATUS)" : ""} · BERLAKU SEJAK {formatDate(d.tanggal_sumber).toUpperCase()}</div>
            <blockquote className="whitespace-pre-line border-l-4 border-primary pl-4 text-[16px] leading-7 text-tinta">{d.kutipan_pvmbg}</blockquote>
            <div className="text-[13px] text-muted">Sumber: MAGMA Indonesia, PVMBG{d.kode_gunung ? <> · <Link className="underline" to={`/app/jejak?code=${d.kode_gunung}`}>Lihat semua perubahan Gunung {d.nama_gunung}</Link></> : null}</div>
            {d.ringkasan?.length ? (
              <div className="rounded-xl border border-line bg-[#F5F8FB] p-3 text-[14px] text-tinta-2">
                <div className="font-semibold text-tinta">Yang berubah dari sebelumnya</div>
                <ul className="mt-1 list-disc space-y-0.5 pl-5">{d.ringkasan.map((r: string, i: number) => <li key={i}>{r}</li>)}</ul>
                <div className="mt-1 text-[12px] text-muted">Informasi turunan Lensa, bukan informasi resmi PVMBG.</div>
              </div>
            ) : null}
          </CardBody></Card>

          <Card><CardBody className="space-y-2">
            <div className="flex items-center gap-2 text-[12px] font-bold tracking-wide text-primary"><BadgeCheck className="h-4 w-4" />CATATAN {String(d.instansi || "BPBD").toUpperCase()}</div>
            <p className="whitespace-pre-line text-[16px] leading-7 text-tinta">{d.catatan_bpbd}</p>
            <div className="text-[13px] text-muted">Disetujui {formatWib(d.disetujui)}. Untuk pertanyaan, hubungi {d.instansi}.</div>
          </CardBody></Card>

          <Card><CardBody>
            <div className="text-[13px] font-semibold text-tinta">Dikirim ke pengikut desa</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {(d.desa || []).map((x: any) => <span key={x.kode} className="inline-flex items-center gap-1 rounded-full border border-line px-3 py-1 text-[13px]"><MapPin className="h-3.5 w-3.5 text-muted" />{x.nama}</span>)}
            </div>
          </CardBody></Card>

          <BagikanWhatsApp
            pesan={[`${d.judul}. Catatan ${d.instansi}: ${d.catatan_bpbd}`, `${alamatApp}#/app/laporan-bpbd/${d.id}`, PENUTUP_PESAN].join("\n\n")}
            catatan="Untuk kepala desa, rumah sakit, atau grup resmi: Anda sendiri yang memilih penerimanya. Lensa tidak menyimpan nomor."
          />
          <p className="text-[13px] text-tinta-2 print:hidden">Ingin diberi tahu langsung saat ada laporan untuk desa Anda? <Link to="/app/lembar-desa" className="font-semibold text-primary underline">Buka Lembar Desa</Link> lalu tekan "Ikuti tempat ini".</p>
        </>
      ) : null}
    </div>
  );
}
