import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, XCircle, RefreshCw } from "lucide-react";
import { api } from "../../lib/api";
import { formatWib } from "../../lib/format";
import { Card, CardBody, SectionTitle, Loading, ErrorBox, PageHeader } from "../../components/ui";

export function AdminKesesuaian() {
  const q = useQuery({ queryKey: ["kesesuaian"], queryFn: api.kesesuaian });
  const d = (q.data as any)?.data || {};
  const rows = d.baris || d.hasil || d.items || d.rows || [];
  const cocok = d.cocok ?? d.matched ?? rows.filter((r:any)=>r.cocok || r.match).length;
  const total = d.total ?? rows.length;

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Status sistem" title="Uji Kesesuaian Status" description="Membandingkan status yang tampil di Lensa dengan status langsung dari MAGMA, gunung per gunung. Targetnya semua cocok." actions={<button className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-4 py-2.5 text-sm font-semibold hover:bg-[#F2F5EE]" onClick={()=>q.refetch()}><RefreshCw className="h-4 w-4" />Muat ulang</button>} />
      {q.isLoading ? <Loading /> : q.isError ? <ErrorBox error={q.error} /> : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Card><CardBody className="flex items-center gap-4">
              <div className={`grid h-14 w-14 place-items-center rounded-2xl ${cocok===total && total>0 ? "bg-normal-bg text-normal":"bg-awas-bg text-awas"}`}>
                {cocok===total && total>0 ? <CheckCircle2 className="h-7 w-7" /> : <XCircle className="h-7 w-7" />}
              </div>
              <div><div className="text-3xl font-extrabold text-ink">{cocok}/{total}</div><div className="text-sm text-muted">status cocok</div></div>
            </CardBody></Card>
            <Card><CardBody><div className="text-sm text-muted">Waktu uji</div><div className="mt-2 text-lg font-bold text-ink">{formatWib(d.diperiksa || d.waktu || d.checked_at) || "Belum ada"}</div></CardBody></Card>
            <Card><CardBody><div className="text-sm text-muted">Sumber</div><div className="mt-2 text-lg font-bold text-ink">MAGMA PVMBG</div><div className="text-xs text-muted">Hanya membaca, tidak mengubah data</div></CardBody></Card>
          </div>
          <Card><CardBody>
            <SectionTitle title="Detail per gunung" sub="Status langsung dari MAGMA dibandingkan dengan yang tampil di Lensa" />
            {rows.length > 0 ? (
              <div className="overflow-auto">
                <table className="w-full text-sm">
                  <thead><tr className="border-b border-line text-left text-[11px] font-bold tracking-normal text-muted"><th className="py-3 pr-3">Kode</th><th className="py-3 pr-3">Nama</th><th className="py-3 pr-3">Status di MAGMA</th><th className="py-3 pr-3">Tampil di Lensa</th><th className="py-3">Hasil</th></tr></thead>
                  <tbody>
                    {rows.map((r:any,i:number)=> {
                      const ok = r.cocok ?? r.match ?? r.status_sumber === r.status_tampil;
                      return <tr key={r.code||r.kode||i} className="border-b border-[#EEF2EA]">
                        <td className="py-3 pr-3 font-mono text-xs">{r.code || r.kode || "Belum ada"}</td>
                        <td className="py-3 pr-3 font-medium text-ink">{r.nama || r.name || "Belum ada"}</td>
                        <td className="py-3 pr-3 text-muted">{r.sumber_api ?? r.status_sumber ?? "Tidak tersedia"}</td>
                        <td className="py-3 pr-3 text-muted">{r.tampil ?? r.status_tampil ?? "Disembunyikan"}</td>
                        <td className="py-3">{ok ? <span className="inline-flex items-center gap-1 rounded-full bg-normal-bg px-2.5 py-1 text-[11px] font-semibold text-normal"><CheckCircle2 className="h-3.5 w-3.5" />Cocok</span> : <span className="inline-flex items-center gap-1 rounded-full bg-awas-bg px-2.5 py-1 text-[11px] font-semibold text-awas"><XCircle className="h-3.5 w-3.5" />Beda</span>}</td>
                      </tr>;
                    })}
                  </tbody>
                </table>
              </div>
            ) : <div className="rounded-xl border border-dashed border-line bg-surface-dim p-6 text-sm text-muted">Belum ada rincian per gunung. Tekan "Muat ulang" untuk menguji lagi.</div>}
          </CardBody></Card>
        </>
      )}
    </div>
  );
}
