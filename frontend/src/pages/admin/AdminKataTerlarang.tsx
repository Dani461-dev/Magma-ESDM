import { useQuery } from "@tanstack/react-query";
import { ShieldCheck, AlertTriangle } from "lucide-react";
import { api } from "../../lib/api";
import { formatWib } from "../../lib/format";
import { Card, CardBody, SectionTitle, Loading, ErrorBox, PageHeader } from "../../components/ui";

export function AdminKataTerlarang() {
  const q = useQuery({ queryKey: ["kata-terlarang"], queryFn: api.kataTerlarang });
  const d = (q.data as any)?.data || {};
  const hasil = d.hasil || [];

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Status sistem" title="Uji Kata Terlarang" description="Memeriksa teks buatan Lensa agar tidak memuat kata seperti &quot;aman&quot; atau &quot;prediksi&quot;. Kutipan asli PVMBG tidak ikut diperiksa karena ditampilkan apa adanya." />
      {q.isLoading ? <Loading /> : q.isError ? <ErrorBox error={q.error} /> : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Card><CardBody className="flex items-center gap-4">
              <div className={`grid h-14 w-14 place-items-center rounded-2xl ${d.bersih ? "bg-normal-bg text-normal":"bg-awas-bg text-awas"}`}>
                {d.bersih ? <ShieldCheck className="h-7 w-7" /> : <AlertTriangle className="h-7 w-7" />}
              </div>
              <div><div className="text-2xl font-extrabold text-ink">{d.bersih ? "Bersih" : "Ada temuan"}</div><div className="text-sm text-muted">{d.total ?? 0} temuan</div></div>
            </CardBody></Card>
            <Card><CardBody><div className="text-sm text-muted">Teks diperiksa</div><div className="mt-2 text-3xl font-extrabold text-ink">{d.jumlah_teks ?? "Tidak tersedia"}</div></CardBody></Card>
            <Card><CardBody><div className="text-sm text-muted">Waktu periksa</div><div className="mt-2 text-lg font-bold text-ink">{formatWib((q.data as any)?.meta?.diambil || (q.data as any)?.meta?.fetchedAt) || "Belum ada"}</div></CardBody></Card>
          </div>
          <Card><CardBody>
            <SectionTitle title="Hasil pindaian" sub="Daftar temuan per sumber teks buatan Lensa" />
            {hasil.length > 0 ? (
              <div className="space-y-3">
                {hasil.map((h:any, i:number)=> (
                  <div key={i} className="rounded-xl border border-amber-200 bg-amber-50 p-4">
                    <div className="font-semibold text-ink">{h.label || h.sumber || `Temuan ${i+1}`}</div>
                    <div className="mt-1 text-sm text-amber-900">{(h.temuan || []).map((t:any)=>t.kata || t).join(", ")}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-5 text-sm text-emerald-900">
                <div className="flex items-center gap-2 font-semibold"><ShieldCheck className="h-4 w-4" />Tidak ada kata terlarang terdeteksi pada teks buatan Lensa.</div>
                <p className="mt-1 text-emerald-800">Kutipan/rekomendasi resmi MAGMA PVMBG tidak dipindai (ditampilkan verbatim).</p>
              </div>
            )}
          </CardBody></Card>
        </>
      )}
    </div>
  );
}
