import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Search, MapPin, Info } from "lucide-react";
import { api } from "../lib/api";
import { formatWib } from "../lib/format";
import { DataMeta } from "../components/Compliance";
import { ZonaTitik } from "../components/ZonaTitik";
import { ErrorBox, Loading, PageHeader, Card, CardBody, SectionTitle, Empty, Badge } from "../components/ui";

function prakiraanLayer(): string {
  const [y, m] = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Jakarta", year: "numeric", month: "numeric" }).format(new Date()).split("-");
  return `pmbgi:prakiraan_${y}_${Number(m)}`;
}

const PRESETS = [
  { label: "Garut (contoh data)", lat: -7.45, lon: 107.75, radius: 30 },
  { label: "Bandung", lat: -6.91, lon: 107.61, radius: 20 },
  { label: "Cianjur", lat: -6.82, lon: 107.14, radius: 20 },
];

export function Kajian() {
  const [lat, setLat] = useState("-7.45");
  const [lon, setLon] = useState("107.75");
  const [radius, setRadius] = useState("30");
  const [q, setQ] = useState({ lat: -7.45, lon: 107.75, radius: 30 });

  const data = useQuery({ queryKey: ["kajian", q], queryFn: () => api.kajianSekitar(q.lat, q.lon, q.radius) });
  const payload: any = (data.data as any)?.data ?? {};
  const items: any[] = Array.isArray(payload.kajian) ? payload.kajian : (Array.isArray(payload) ? payload : []);
  const total = payload.jumlah_kajian_tersimpan;
  const cats = Array.isArray(payload.ringkasan_kategori) ? payload.ringkasan_kategori : [];

  return (
    <div className="space-y-5">
      <PageHeader eyebrow="Gerakan tanah / Garut" title="Ada kajian apa di sekitar desa ini?" description="Klik satu titik di peta atau isi koordinat. Lensa mengutip kelas zona resmi PVMBG di titik itu dan menampilkan kajian PVMBG di sekitarnya. Jarak dan kategori adalah informasi turunan Lensa." />

      <section className="space-y-4">
        <h2 className="font-display text-[30px] font-bold leading-[38px] tracking-[-0.01em]">Zona resmi di titik ini</h2>
        <ZonaTitik
          center={[-7.25, 107.85]}
          zoom={10}
          layers={[{ id: "pmbgi:zkgt_indonesia", label: "Zona kerentanan gerakan tanah (ZKGT)" }, { id: prakiraanLayer(), label: "Prakiraan gerakan tanah bulan ini" }]}
          fetcher={(la, lo) => api.zonaResmi(la, lo)}
          resultHint="Kelas ZKGT dan prakiraan adalah produk resmi PVMBG, dikutip apa adanya. Lensa tidak menyimpulkan aman atau tidak aman."
          onPoint={(la, lo) => { setLat(String(la)); setLon(String(lo)); setQ({ lat: la, lon: lo, radius: parseFloat(radius) || 10 }); }}
        />
      </section>

      <h2 className="pt-4 font-display text-[30px] font-bold leading-[38px] tracking-[-0.01em]">Kajian PVMBG di sekitar titik</h2>

      <Card><CardBody className="space-y-4">
        <div className="flex flex-wrap items-end gap-3">
          <label className="block"><div className="mb-1 text-xs font-semibold text-muted">Lintang</div><input className="w-36 rounded-xl border border-line px-3 py-2.5 text-sm" value={lat} onChange={e=>setLat(e.target.value)} /></label>
          <label className="block"><div className="mb-1 text-xs font-semibold text-muted">Bujur</div><input className="w-36 rounded-xl border border-line px-3 py-2.5 text-sm" value={lon} onChange={e=>setLon(e.target.value)} /></label>
          <label className="block"><div className="mb-1 text-xs font-semibold text-muted">Radius (km)</div><input className="w-28 rounded-xl border border-line px-3 py-2.5 text-sm" value={radius} onChange={e=>setRadius(e.target.value)} /></label>
          <button className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-white hover:bg-primary-dark" onClick={()=>setQ({lat:parseFloat(lat)||0, lon:parseFloat(lon)||0, radius:parseFloat(radius)||10})}><Search className="h-4 w-4" />Cari kajian</button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-muted">Preset:</span>
          {PRESETS.map(p => (
            <button key={p.label} className="rounded-full border border-[#C3CEC0] bg-[#F2F5EE] px-3 py-1 text-[11px] font-semibold text-[#1F5A44] hover:bg-primary-soft" onClick={()=>{ setLat(String(p.lat)); setLon(String(p.lon)); setRadius(String(p.radius)); setQ(p); }}>
              <MapPin className="mr-1 inline h-3 w-3" />{p.label}
            </button>
          ))}
        </div>
      </CardBody></Card>

      {data.isLoading ? <Loading /> : data.isError ? <ErrorBox error={data.error} /> : (
        <Card><CardBody>
          <SectionTitle title="Hasil kajian sekitar" sub={`Titik ${q.lat}, ${q.lon} · radius ${q.radius} km`} right={total != null ? <Badge tone="neutral">{total} kajian tersimpan</Badge> : null} />

          {payload.pesan ? (
            <div className="mb-4 flex items-start gap-2 rounded-xl border border-garis bg-krem px-4 py-3 text-sm text-hutan">
              <Info className="mt-0.5 h-4 w-4 shrink-0" /> <span>{payload.pesan}</span>
            </div>
          ) : null}
          {payload.pesan_impor ? (
            <div className="mb-4 rounded-xl border border-[#D5DDD3] bg-[#F2F5EE] px-4 py-3 text-sm text-[#1F5A44]">{payload.pesan_impor}</div>
          ) : null}

          {cats.length > 0 && (
            <div className="mb-4 flex flex-wrap gap-2">
              {cats.map((c: any, i: number) => (
                <span key={i} className="rounded-full border border-line bg-surface-dim px-3 py-1 text-[11px] font-semibold text-muted">{c.kategori || c.label || JSON.stringify(c)}: {c.jumlah ?? c.count ?? ""}</span>
              ))}
              <span className="text-[11px] text-muted self-center">(kategori = turunan Lensa)</span>
            </div>
          )}

          {items.length > 0 ? (
            <div className="overflow-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b border-line text-left text-[11px] font-bold tracking-normal text-muted">
                  <th className="py-3 pr-3">Lokasi/Kajian</th><th className="py-3 pr-3">Jarak</th><th className="py-3 pr-3">Kategori</th><th className="py-3 pr-3">Tanggal</th><th className="py-3">Sumber</th>
                </tr></thead>
                <tbody>
                  {items.map((k: any, i: number) => (
                    <tr key={k.id || i} className="border-b border-[#EEF2EA] hover:bg-[#F7F9F4] align-top">
                      <td className="py-3 pr-3">
                        <div className="font-semibold text-ink">{k.judul || k.lokasi || k.nama || `Kajian #${k.id || i+1}`}</div>
                        <div className="mt-0.5 text-xs text-muted">{[k.kecamatan, k.kabupaten, k.provinsi].filter(Boolean).join(", ")}</div>
                        {k.deskripsi ? <div className="mt-1 text-xs leading-5 text-muted">{String(k.deskripsi).slice(0,140)}{String(k.deskripsi).length>140?"…":""}</div> : null}
                      </td>
                      <td className="py-3 pr-3 font-mono text-xs text-muted whitespace-nowrap">{k.jarak_km != null ? `${Number(k.jarak_km).toFixed(2)} km` : "Tidak tersedia"}</td>
                      <td className="py-3 pr-3 text-xs text-muted">{k.kategori || "Tidak tersedia"}</td>
                      <td className="py-3 pr-3 text-xs text-muted whitespace-nowrap">{formatWib(k.tanggal || k.local_datetime || k.iso_datetime) || "Tidak tersedia"}</td>
                      <td className="py-3 text-xs">{k.url ? <a className="font-semibold text-primary hover:underline" href={k.url} target="_blank" rel="noreferrer">Buka</a> : <span className="text-muted">Tidak tersedia</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <Empty>{payload.pesan ? "Tidak ada kajian di radius ini. Coba perbesar radius atau pakai preset Garut." : "Belum ada data kajian. Jalankan sync/import kajian di backend."}</Empty>}

          {(data.data as any)?.meta ? <div className="mt-4"><DataMeta meta={(data.data as any).meta} /></div> : null}
        </CardBody></Card>
      )}
    </div>
  );
}
