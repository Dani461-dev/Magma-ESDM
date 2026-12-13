import { useQuery } from "@tanstack/react-query";
import { ShieldCheck, Clock, CheckCircle2, Server } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { api } from "../../lib/api";
import { formatWib } from "../../lib/format";
import { Card, CardBody, SectionTitle, Loading, ErrorBox, PageHeader } from "../../components/ui";

export function AdminOverview() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, refetchInterval: 30_000 });
  const kes = useQuery({ queryKey: ["kesesuaian"], queryFn: api.kesesuaian });
  const kata = useQuery({ queryKey: ["kata-terlarang"], queryFn: api.kataTerlarang });
  const h = health.data;
  const sched = h?.scheduler;
  const runs = sched?.runs || {};
  const runData = [
    { name: "Status", value: runs.status || 0, color: "#1F5A44" },
    { name: "Kesesuaian", value: runs.kesesuaian || 0, color: "#EA580C" },
    { name: "Snapshot", value: runs.snapshot || 0, color: "#059669" },
    { name: "Kesalahan", value: runs.kesalahan || 0, color: "#5E6B63" },
  ];
  const kdata = (kes.data as any)?.data;
  const ktdata = (kata.data as any)?.data;

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Status sistem" title="Ringkasan Sistem" description="Halaman baca-saja untuk transparansi: koneksi ke MAGMA, jadwal pengecekan otomatis, kesesuaian status, dan pemeriksaan kata. Tidak ada tombol yang mengubah data." />
      {health.isLoading ? <Loading /> : health.isError ? <ErrorBox error={health.error} /> : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard icon={<Server className="h-5 w-5" />} label="Mode / API" value={h?.ok ? "Online" : "Masalah"} tone={h?.ok ? "text-normal" : "text-awas"} bg={h?.ok ? "bg-normal-bg" : "bg-awas-bg"} sub={h?.baseUrl ? "vsi.esdm.go.id" : "Tidak tersedia"} />
            <StatCard icon={<Clock className="h-5 w-5" />} label="Scheduler" value={sched?.enabled ? (sched?.berjalan ? "Berjalan" : "Aktif") : "Nonaktif"} tone={sched?.enabled ? "text-normal" : "text-muted"} bg={sched?.enabled ? "bg-normal-bg" : "bg-surface-dim"} sub={sched?.enabled ? `status ${sched.status_detik}s` : "SCHEDULER_ENABLED=0"} />
            <StatCard icon={<CheckCircle2 className="h-5 w-5" />} label="Kesesuaian" value={kdata ? `${kdata.cocok ?? kdata.matched ?? "Tidak tersedia"}/${kdata.total ?? "Tidak tersedia"}` : "Belum ada"} tone="text-primary" bg="bg-primary-soft" sub={kdata?.waktu ? formatWib(kdata.waktu) : "memuat…"} />
            <StatCard icon={<ShieldCheck className="h-5 w-5" />} label="Kata Terlarang" value={ktdata ? (ktdata.bersih ? "Bersih" : `${ktdata.total} temuan`) : "Tidak tersedia"} tone={ktdata?.bersih ? "text-normal" : "text-awas"} bg={ktdata?.bersih ? "bg-normal-bg" : "bg-awas-bg"} sub={ktdata ? `${ktdata.jumlah_teks} teks diperiksa` : ""} />
          </div>

          <div className="grid gap-5 xl:grid-cols-3">
            <Card className="xl:col-span-2"><CardBody>
              <SectionTitle title="Scheduler Runs" sub="Jumlah eksekusi tugas server-side (status/kesesuaian/snapshot/kesalahan)" />
              <div className="h-[260px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={runData} margin={{left:0,right:8,top:10,bottom:0}}>
                    <XAxis dataKey="name" tick={{fontSize:12, fill:"#6B7770"}} axisLine={false} tickLine={false} />
                    <YAxis tick={{fontSize:12, fill:"#6B7770"}} axisLine={false} tickLine={false} allowDecimals={false} width={28} />
                    <Tooltip contentStyle={{borderRadius:12,border:"1px solid #D5DDD3",fontSize:12}} />
                    <Bar dataKey="value" radius={[8,8,0,0]} name="Jumlah">
                      {runData.map((d,i)=><Cell key={i} fill={d.color} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardBody></Card>

            <Card><CardBody>
              <SectionTitle title="Kesehatan Gateway" sub="Konfigurasi (tanpa rahasia)" />
              <div className="space-y-3 text-sm">
                <Row k="Base URL" v={h?.baseUrl || "Tidak tersedia"} />
                <Row k="Throttle/menit" v={String(h?.throttlePerMinute ?? "Tidak tersedia")} />
                <Row k="Batas harian" v={String(h?.dailyLimit ?? "Tidak tersedia")} />
                <Row k="Kredensial" v={h?.auth?.hasCredentials ? "Ada (server-side)" : "Tidak ada"} />
                <Row k="Token aktif" v={h?.auth?.hasToken ? "Ya" : "Tidak"} />
                <Row k="Login terakhir" v={h?.auth?.lastLoginAt ? formatWib(new Date(h.auth.lastLoginAt*1000).toISOString()) : "Tidak tersedia"} />
                <Row k="Scheduler" v={sched?.enabled ? `Aktif (${sched.status_detik}/${sched.kesesuaian_detik}/${sched.snapshot_detik}s)` : "Nonaktif"} />
              </div>
              <div className="mt-4 rounded-xl border border-[#D5DDD3] bg-[#F2F5EE] p-3 text-[11px] leading-5 text-muted">
                <span className="font-semibold text-primary">Catatan:</span> kredensial/token tidak ditampilkan. Read-only.
              </div>
            </CardBody></Card>
          </div>
        </>
      )}
    </div>
  );
}

function StatCard({ icon, label, value, tone, bg, sub }: any) {
  return (
    <div className="rounded-2xl border border-line bg-white p-5 shadow-[0_1px_2px_rgba(14,59,46,.04)]">
      <div className={`grid h-10 w-10 place-items-center rounded-xl ${bg} ${tone}`}>{icon}</div>
      <div className={`mt-4 text-2xl font-extrabold tracking-tight ${tone}`}>{value}</div>
      <div className="mt-1 text-sm font-medium text-ink">{label}</div>
      <div className="mt-1 text-xs text-muted">{sub}</div>
    </div>
  );
}
function Row({k,v}:{k:string;v:string}){return <div className="flex items-center justify-between gap-4 border-b border-[#EEF2EA] py-2 last:border-0"><span className="text-muted">{k}</span><span className="font-medium text-ink text-right">{v}</span></div>;}
