import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import { Card, CardBody, SectionTitle, Loading, ErrorBox, PageHeader } from "../../components/ui";

export function AdminSnapshot() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });
  const h = health.data;
  const sched = h?.scheduler;
  const runs = sched?.runs || {};
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Status sistem" title="Salinan Data" description="Lensa menyimpan salinan data terakhir dari MAGMA. Kalau MAGMA tidak bisa dihubungi, Lensa menampilkan salinan ini dengan tanggalnya dan tidak menyebutnya data terkini." />
      {health.isLoading ? <Loading /> : health.isError ? <ErrorBox error={health.error} /> : (
        <div className="grid gap-5 xl:grid-cols-2">
          <Card><CardBody>
            <SectionTitle title="Scheduler & Snapshot" sub="Konfigurasi tugas server-side" />
            <div className="space-y-3 text-sm">
              <Row k="Scheduler aktif" v={sched?.enabled ? "Ya" : "Tidak"} />
              <Row k="Berjalan" v={sched?.berjalan ? "Ya" : "Tidak"} />
              <Row k="Interval status" v={`${sched?.status_detik ?? "Tidak tersedia"} detik`} />
              <Row k="Interval kesesuaian" v={`${sched?.kesesuaian_detik ?? "Tidak tersedia"} detik`} />
              <Row k="Interval snapshot" v={`${sched?.snapshot_detik ?? "Tidak tersedia"} detik`} />
              <Row k="Run status" v={String(runs.status ?? 0)} />
              <Row k="Run kesesuaian" v={String(runs.kesesuaian ?? 0)} />
              <Row k="Run snapshot" v={String(runs.snapshot ?? 0)} />
              <Row k="Kesalahan" v={String(runs.kesalahan ?? 0)} />
            </div>
          </CardBody></Card>
          <Card><CardBody>
            <SectionTitle title="Kebijakan Cache" sub="Fail-closed & sumber resmi" />
            <div className="space-y-3 text-sm">
              <Row k="Mode default" v="Cache → beku bila > batas umur" />
              <Row k="Freeze max age" v="15 menit (FREEZE_MAX_AGE_MIN)" />
              <Row k="WMS cache TTL" v="86400 detik (default)" />
              <Row k="Throttle" v={`${h?.throttlePerMinute ?? "Tidak tersedia"} / menit`} />
              <Row k="Batas harian" v={String(h?.dailyLimit ?? "Tidak tersedia")} />
              <Row k="Sumber" v={h?.source || "MAGMA Indonesia, PVMBG"} />
            </div>
            <div className="mt-4 rounded-xl border border-[#D5DDD3] bg-[#F2F5EE] p-3 text-[11px] leading-5 text-muted">
              Snapshot diekspor tanpa kredensial/token. Aplikasi menampilkan mode beku saat data tak terverifikasi.
            </div>
          </CardBody></Card>
        </div>
      )}
    </div>
  );
}
function Row({k,v}:{k:string;v:string}){return <div className="flex items-center justify-between gap-4 border-b border-[#EEF2EA] py-2 last:border-0"><span className="text-muted">{k}</span><span className="font-medium text-ink text-right">{v}</span></div>;}
